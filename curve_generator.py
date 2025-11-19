import math

def generate_curve_points(curve_type, params):
    """Generate points for different curve types"""
    points = []
    
    if curve_type == 'bezier':
        # Use control points directly
        control_points = params.get('controlPoints', [])
        if control_points:
            points = control_points
        else:
            # Default bezier curve
            points = [
                {"x": 100, "y": 400},
                {"x": 250, "y": 100},
                {"x": 550, "y": 100},
                {"x": 700, "y": 400}
            ]
    
    elif curve_type == 'sine':
        amplitude = params.get('amplitude', 50)
        frequency = params.get('frequency', 2)
        start_x = params.get('startX', 50)
        end_x = params.get('endX', 750)
        center_y = params.get('centerY', 300)
        
        for x in range(start_x, end_x, 5):
            y = center_y + amplitude * math.sin((x - start_x) * frequency * 2 * math.pi / (end_x - start_x))
            points.append({"x": x, "y": y})
    
    elif curve_type == 'spiral':
        center_x = params.get('centerX', 400)
        center_y = params.get('centerY', 300)
        max_radius = params.get('maxRadius', 150)
        rotations = params.get('rotations', 3)
        
        steps = 200
        for i in range(steps):
            angle = (i / steps) * rotations * 2 * math.pi
            radius = (i / steps) * max_radius
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            points.append({"x": x, "y": y})
    
    elif curve_type == 'circle':
        center_x = params.get('centerX', 400)
        center_y = params.get('centerY', 300)
        radius = params.get('radius', 100)
        
        steps = 100
        for i in range(steps + 1):
            angle = (i / steps) * 2 * math.pi
            x = center_x + radius * math.cos(angle)
            y = center_y + radius * math.sin(angle)
            points.append({"x": x, "y": y})
    
    elif curve_type == 'parabola':
        start_x = params.get('startX', 100)
        end_x = params.get('endX', 700)
        vertex_y = params.get('vertexY', 100)
        curvature = params.get('curvature', 0.002)
        
        for x in range(start_x, end_x, 5):
            y = vertex_y + curvature * (x - (start_x + end_x) / 2) ** 2
            points.append({"x": x, "y": y})
    
    elif curve_type == 'wave':
        amplitude = params.get('amplitude', 60)
        frequency = params.get('frequency', 3)
        start_x = params.get('startX', 50)
        end_x = params.get('endX', 750)
        center_y = params.get('centerY', 300)
        
        for x in range(start_x, end_x, 3):
            y = center_y + amplitude * math.sin((x - start_x) * frequency * 2 * math.pi / (end_x - start_x))
            points.append({"x": x, "y": y})
    
    elif curve_type == 's_curve':
        start_x = params.get('startX', 100)
        end_x = params.get('endX', 700)
        start_y = params.get('startY', 500)
        end_y = params.get('endY', 100)
        
        control_points = [
            {"x": start_x, "y": start_y},
            {"x": start_x + (end_x - start_x) * 0.3, "y": start_y},
            {"x": start_x + (end_x - start_x) * 0.7, "y": end_y},
            {"x": end_x, "y": end_y}
        ]
        
        # Generate points along the bezier curve
        steps = 100
        for i in range(steps + 1):
            t = i / steps
            # Cubic bezier formula
            x = (1-t)**3 * control_points[0]['x'] + \
                3*(1-t)**2*t * control_points[1]['x'] + \
                3*(1-t)*t**2 * control_points[2]['x'] + \
                t**3 * control_points[3]['x']
            y = (1-t)**3 * control_points[0]['y'] + \
                3*(1-t)**2*t * control_points[1]['y'] + \
                3*(1-t)*t**2 * control_points[2]['y'] + \
                t**3 * control_points[3]['y']
            points.append({"x": x, "y": y})
    
    return points


def modify_curve_points(original_curve, modification_params):
    """Modify an existing curve based on parameters"""
    curve_type = original_curve.get('curveType', 'bezier')
    original_params = original_curve.get('originalParams', {})
    points = original_curve.get('points', [])
    
    # Merge original params with modifications
    new_params = {**original_params, **modification_params}
    
    # For bezier curves, modify control points
    if curve_type == 'bezier':
        control_points = modification_params.get('controlPoints')
        if control_points:
            return control_points
        
        # Apply bend/curvature modifications
        if 'bendFactor' in modification_params or 'curvature' in modification_params:
            bend = modification_params.get('bendFactor', modification_params.get('curvature', 1.2))
            if len(points) >= 4:
                new_points = [points[0].copy()]  
                
                for i in range(1, len(points) - 1):
                    p = points[i].copy()
                    center_x = (points[0]['x'] + points[-1]['x']) / 2
                    center_y = (points[0]['y'] + points[-1]['y']) / 2
                    p['x'] = center_x + (p['x'] - center_x) * bend
                    p['y'] = center_y + (p['y'] - center_y) * bend
                    new_points.append(p)
                
                new_points.append(points[-1].copy())  
                return new_points
    
    elif curve_type in ['sine', 'spiral', 'wave', 'parabola', 's_curve', 'circle']:
        return generate_curve_points(curve_type, new_params)
    
    elif curve_type == 'user_drawn':
        # Apply bend/smoothing to user curves
        if 'bendFactor' in modification_params or 'smooth' in modification_params:
            bend = modification_params.get('bendFactor', 1.0)
            
            if len(points) < 3:
                return points
            
            
            if bend > 1:
                num_passes = max(3, int((bend - 1) * 5))
                current_points = [p.copy() for p in points]
                
                for pass_num in range(num_passes):
                    new_points = [current_points[0]]  
                    
                    for i in range(1, len(current_points) - 1):
                        window_size = min(3, len(current_points) // 10 + 1)
                        
                        neighbors = []
                        for offset in range(-window_size, window_size + 1):
                            idx = max(0, min(len(current_points) - 1, i + offset))
                            neighbors.append(current_points[idx])
                        
                        total_weight = 0
                        avg_x = 0
                        avg_y = 0
                        for j, neighbor in enumerate(neighbors):
                            weight = 1.0 if j == window_size else 0.5
                            avg_x += neighbor['x'] * weight
                            avg_y += neighbor['y'] * weight
                            total_weight += weight
                        
                        avg_x /= total_weight
                        avg_y /= total_weight
                        
                        curr_p = current_points[i]
                        
                        smoothness = min(0.4 + (pass_num * 0.1), 0.7)
                        new_x = curr_p['x'] + (avg_x - curr_p['x']) * smoothness
                        new_y = curr_p['y'] + (avg_y - curr_p['y']) * smoothness
                        
                        new_points.append({"x": new_x, "y": new_y})
                    
                    new_points.append(current_points[-1])  
                    current_points = new_points
                
                return current_points
            else:
                new_points = [points[0]]  
                
                for i in range(1, len(points) - 1):
                    curr_p = points[i]
                    
                    t = i / (len(points) - 1)
                    line_x = points[0]['x'] + t * (points[-1]['x'] - points[0]['x'])
                    line_y = points[0]['y'] + t * (points[-1]['y'] - points[0]['y'])
                    
                    straightness = (1 - bend) * 0.6
                    new_x = curr_p['x'] + (line_x - curr_p['x']) * straightness
                    new_y = curr_p['y'] + (line_y - curr_p['y']) * straightness
                    
                    new_points.append({"x": new_x, "y": new_y})
                
                new_points.append(points[-1])  
                return new_points
        
        if 'scale' in modification_params:
            scale = modification_params['scale']
            center_x = sum(p['x'] for p in points) / len(points)
            center_y = sum(p['y'] for p in points) / len(points)
            return [
                {
                    "x": center_x + (p['x'] - center_x) * scale,
                    "y": center_y + (p['y'] - center_y) * scale
                }
                for p in points
            ]
    
    return points