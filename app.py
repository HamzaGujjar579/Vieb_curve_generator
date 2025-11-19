from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit
import google.generativeai as genai
import json
import os
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'hamza***1'
socketio = SocketIO(app, cors_allowed_origins="*")

GEMINI_API_KEY = "AIzaSyAlD-LxOmmIYZahOnGYSV4HkZGrRGhyht4"
genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel('gemini-2.5-flash')

canvas_sessions = {}

def get_session_id():
    if 'session_id' not in session:
        session['session_id'] = f"session_{datetime.now().timestamp()}"
    return session['session_id']

def get_canvas_objects(session_id):
    if session_id not in canvas_sessions:
        canvas_sessions[session_id] = {
            'objects': [],
            'messages': [],
            'context': []
        }
    return canvas_sessions[session_id]

def get_system_prompt(session_id):
    session_data = get_canvas_objects(session_id)
    objects = session_data['objects']
    
    objects_info = []
    for i, obj in enumerate(objects):
        curve_type = obj.get('curveType', 'unknown')
        desc = obj.get('description', 'no description')
        points = obj.get('points', [])
        
        if curve_type == 'bezier' and points:
            points_str = ", ".join([f"P{j}({int(p['x'])},{int(p['y'])})" for j, p in enumerate(points)])
            objects_info.append(
                f"Curve {i}: {curve_type} - {desc}\n"
                f"  Color: {obj.get('color', '#000000')}, LineWidth: {obj.get('lineWidth', 3)}\n"
                f"  Control Points: {points_str}\n"
                f"  Total points: {len(points)}"
            )
        elif curve_type == 'user_drawn' and points:
            if len(points) > 10:
                sample_points = [points[0], points[len(points)//4], points[len(points)//2], 
                               points[3*len(points)//4], points[-1]]
                points_str = ", ".join([f"({int(p['x'])},{int(p['y'])})" for p in sample_points])
                min_x = int(min(p['x'] for p in points))
                max_x = int(max(p['x'] for p in points))
                min_y = int(min(p['y'] for p in points))
                max_y = int(max(p['y'] for p in points))
                
                objects_info.append(
                    f"Curve {i}: USER DRAWN - {desc}\n"
                    f"  Color: {obj.get('color', '#000000')}, LineWidth: {obj.get('lineWidth', 3)}\n"
                    f"  Key Points: {points_str}\n"
                    f"  Total points drawn: {len(points)}\n"
                    f"  Bounding box: X({min_x}-{max_x}), Y({min_y}-{max_y})"
                )
            else:
                points_str = ", ".join([f"({int(p['x'])},{int(p['y'])})" for p in points])
                objects_info.append(
                    f"Curve {i}: USER DRAWN - {desc}\n"
                    f"  All Points: {points_str}"
                )
        else:
            sample_points = points[:5] if len(points) > 5 else points
            if sample_points:
                points_str = ", ".join([f"({int(p['x'])},{int(p['y'])})" for p in sample_points])
                objects_info.append(
                    f"Curve {i}: {curve_type} - {desc}\n"
                    f"  Color: {obj.get('color', '#000000')}, LineWidth: {obj.get('lineWidth', 3)}\n"
                    f"  Sample Points: {points_str}... ({len(points)} total points)"
                )
    
    current_state = "\n".join(objects_info) if objects_info else "Canvas is empty"
    context = "\n".join(session_data['context'][-6:]) if session_data['context'] else "No previous context"
    
    return f"""You are an expert AI agent specialized in understanding curve descriptions and drawing mathematical/artistic curves.

**CURRENT CANVAS STATE (800x600 pixels):**
{current_state}

**RECENT CONVERSATION CONTEXT:**
{context}

**YOUR CORE ABILITIES:**

1. **INTELLIGENT CURVE INTERPRETATION** - You understand natural language descriptions
2. **USER DRAWN CURVE ANALYSIS** - You can analyze curves drawn by users and provide exact coordinates
3. **PRECISE CURVE MODIFICATION** - You can modify curves with exact pixel coordinates
4. **COORDINATE INFORMATION** - You can provide detailed coordinate information for any curve

**RESPONSE FORMAT - ALWAYS return valid JSON:**
{{
    "action": "DRAW_CURVE" | "MODIFY_CURVE" | "ANALYZE_USER_CURVE" | "GET_COORDINATES" | "DELETE" | "CLEAR" | "CLARIFY" | "NONE",
    "parameters": {{
        "curveType": "bezier|sine|spiral|user_drawn|etc",
        "description": "brief description",
        "controlPoints": [{{"x": 100, "y": 300}}, ...],
        "color": "#hexcolor",
        "lineWidth": 3,
        "targetIndex": 0,
        "bendFactor": 1.5,
        "amplitude": 70,
        "frequency": 3
    }},
    "response": "Natural friendly response WITH EXACT COORDINATES when analyzing user curves",
    "needsClarification": false
}}

**CRITICAL: When user asks about coordinates of their drawn curve:**
- Extract the exact points from CURRENT CANVAS STATE
- Provide start point, end point, and key intermediate points
- Mention bounding box dimensions
- Use action: "ANALYZE_USER_CURVE"

**CRITICAL: When user asks to modify a curve (make it more bent, bigger, smaller, etc):**
- Identify which curve to modify (use targetIndex, -1 for last curve)
- Use action: "MODIFY_CURVE"
- For ALL curve types including user_drawn: use bendFactor parameter
  * bendFactor > 1.0 = SMOOTHER, MORE ROUNDED, LESS SHARP corners
    - For slightly sharp corners: bendFactor = 1.5 to 2.0
    - For very sharp corners (L-shapes, right angles): bendFactor = 3.0 to 5.0
    - For extremely sharp corners: bendFactor = 6.0 to 8.0
  * bendFactor < 1.0 = STRAIGHTER, SHARPER, LESS CURVED (e.g., 0.8, 0.6, 0.4)
  * bendFactor = 1.0 = no change
- For parametric curves: can also modify amplitude, frequency, or other parameters
- Always provide targetIndex parameter
- When user says "less sharp" or "rounder corner" → increase bendFactor
- When user says "straighter" or "sharper" → decrease bendFactor
- If user says "more bend" again on same curve → increase bendFactor further (add 1-2 to previous value)

**EXAMPLES:**

User: "what are the coordinates of the curve I drew?"
{{
    "action": "ANALYZE_USER_CURVE",
    "parameters": {{"targetIndex": 0}},
    "response": "Your drawn curve has Start: (105, 287), Middle samples: (245, 156), (398, 201), (612, 189), End: (692, 304). Total 87 points. Bounding box: X(105-692), Y(156-304). The curve appears to be an arc shape.",
    "needsClarification": false
}}

User: "draw a wavy line"
{{
    "action": "DRAW_CURVE",
    "parameters": {{
        "curveType": "sine",
        "amplitude": 70,
        "frequency": 2,
        "color": "#4CAF50",
        "lineWidth": 3
    }},
    "response": "I've drawn a smooth wavy curve with 2 complete waves!",
    "needsClarification": false
}}

User: "make curve 0 more bent" or "increase the bend of the first curve"
{{
    "action": "MODIFY_CURVE",
    "parameters": {{
        "targetIndex": 0,
        "bendFactor": 1.5
    }},
    "response": "I've increased the bend of the first curve by making the control points more curved!",
    "needsClarification": false
}}

User: "make the wave bigger"
{{
    "action": "MODIFY_CURVE",
    "parameters": {{
        "targetIndex": -1,
        "amplitude": 100
    }},
    "response": "I've increased the amplitude to make the wave bigger!",
    "needsClarification": false
}}

User: "curve 2 corner is very sharp, i need circle like corner"
{{
    "action": "MODIFY_CURVE",
    "parameters": {{
        "targetIndex": 2,
        "bendFactor": 2.0
    }},
    "response": "I've smoothed Curve 2's corner to make it more circular and less sharp!",
    "needsClarification": false
}}

User: "make curve 3 straighter"
{{
    "action": "MODIFY_CURVE",
    "parameters": {{
        "targetIndex": 3,
        "bendFactor": 0.6
    }},
    "response": "I've made Curve 3 straighter by reducing its curvature!",
    "needsClarification": false
}}

User: "make that more straighter"
{{
    "action": "MODIFY_CURVE",
    "parameters": {{
        "targetIndex": 3,
        "bendFactor": 0.4
    }},
    "response": "I've further straightened the curve, making it even less curved!",
    "needsClarification": false
}}
"""

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/chat', methods=['POST'])
def chat():
    try:
        data = request.json
        message = data.get('message', '')
        session_id = get_session_id()
        session_data = get_canvas_objects(session_id)
        
        # Add to context
        session_data['context'].append(f"User: {message}")
        session_data['messages'].append({"role": "user", "content": message})
        
        # Get AI response
        system_prompt = get_system_prompt(session_id)
        full_prompt = f"{system_prompt}\n\nUser: {message}\n\nRespond with JSON format:"
        
        response = model.generate_content(full_prompt)
        agent_response = response.text
        
        # Parse JSON response
        try:
            start = agent_response.find('{')
            end = agent_response.rfind('}') + 1
            if start != -1 and end != 0:
                json_str = agent_response[start:end]
                action_data = json.loads(json_str)
            else:
                action_data = {
                    "action": "NONE",
                    "parameters": {},
                    "response": agent_response
                }
        except:
            action_data = {
                "action": "NONE",
                "parameters": {},
                "response": agent_response
            }
        
        # Add to context
        reply = action_data.get('response', agent_response)
        session_data['context'].append(f"Agent: {reply}")
        session_data['messages'].append({"role": "assistant", "content": reply})
        
        return jsonify({
            "success": True,
            "action_data": action_data,
            "messages": session_data['messages']
        })
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500

@socketio.on('connect')
def handle_connect():
    session_id = get_session_id()
    session_data = get_canvas_objects(session_id)
    emit('canvas_state', {'objects': session_data['objects']})

@socketio.on('save_drawn_curve')
def handle_drawn_curve(data):
    try:
        session_id = get_session_id()
        session_data = get_canvas_objects(session_id)
        
        curve = data.get('curve')
        if curve and len(curve.get('points', [])) > 0:
            session_data['objects'].append(curve)
            
            # Broadcast to all clients in this session
            emit('canvas_state', {'objects': session_data['objects']}, broadcast=True)
            emit('curve_saved', {
                'success': True,
                'message': f"Curve saved with {len(curve['points'])} points!",
                'totalCurves': len(session_data['objects'])
            })
    except Exception as e:
        emit('curve_saved', {'success': False, 'error': str(e)})

@socketio.on('execute_action')
def handle_action(data):
    try:
        session_id = get_session_id()
        session_data = get_canvas_objects(session_id)
        action_data = data.get('action_data')
        
        action = action_data.get('action')
        params = action_data.get('parameters', {})
        
        if action == 'DRAW_CURVE':
            from curve_generator import generate_curve_points
            curve_type = params.get('curveType', 'bezier')
            points = generate_curve_points(curve_type, params)
            
            curve_obj = {
                "type": "curve",
                "curveType": curve_type,
                "description": params.get("description", "curve"),
                "points": points,
                "color": params.get("color", "#2196F3"),
                "lineWidth": params.get("lineWidth", 3),
                "filled": params.get("filled", False),
                "smooth": params.get("smooth", True),
                "originalParams": params,
                "id": f"{len(session_data['objects'])}_{int(datetime.now().timestamp() * 1000)}",
                "animating": True
            }
            session_data['objects'].append(curve_obj)
            
        elif action == 'CLEAR':
            session_data['objects'] = []
        
        elif action == 'MODIFY_CURVE':
            target_index = params.get('targetIndex', -1)
            
            if target_index == -1:
                target_index = len(session_data['objects']) - 1
            
            if 0 <= target_index < len(session_data['objects']):
                from curve_generator import modify_curve_points
                
                original_curve = session_data['objects'][target_index]
                
                # Get modified points
                new_points = modify_curve_points(original_curve, params)
                
                # Update the curve in place
                session_data['objects'][target_index]['points'] = new_points
                
                # Update parameters if provided
                if 'color' in params:
                    session_data['objects'][target_index]['color'] = params['color']
                if 'lineWidth' in params:
                    session_data['objects'][target_index]['lineWidth'] = params['lineWidth']
                
                # Update original params for future modifications
                if 'originalParams' in session_data['objects'][target_index]:
                    session_data['objects'][target_index]['originalParams'].update(params)
                
                # Mark as animating to show the change
                session_data['objects'][target_index]['animating'] = True
                session_data['objects'][target_index]['id'] = f"{target_index}_{int(datetime.now().timestamp() * 1000)}"
        
        elif action == 'DELETE':
            target = params.get('target', 'last')
            if target == 'all':
                session_data['objects'] = []
            elif target == 'last' and session_data['objects']:
                session_data['objects'].pop()
        
        emit('canvas_state', {'objects': session_data['objects']}, broadcast=True)
        emit('action_complete', {'success': True})
        
    except Exception as e:
        emit('action_complete', {'success': False, 'error': str(e)})

@app.route('/api/clear', methods=['POST'])
def clear_canvas():
    session_id = get_session_id()
    session_data = get_canvas_objects(session_id)
    session_data['objects'] = []
    return jsonify({"success": True})

if __name__ == '__main__':
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    socketio.run(app, debug=True, host='0.0.0.0', port=5000)