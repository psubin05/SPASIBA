"""Camera pixel ROI validation and resolution handling."""
import math


def _cross(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])


def _on_segment(a, b, p):
    return abs(_cross(a,b,p)) < 1e-8 and min(a[0],b[0]) <= p[0] <= max(a[0],b[0]) and min(a[1],b[1]) <= p[1] <= max(a[1],b[1])


def segments_intersect(a,b,c,d):
    u,v,w,z = _cross(a,b,c),_cross(a,b,d),_cross(c,d,a),_cross(c,d,b)
    return (u*v < 0 and w*z < 0) or any((_on_segment(a,b,c),_on_segment(a,b,d),_on_segment(c,d,a),_on_segment(c,d,b)))


def validate_polygon(points, resolution=None):
    if not isinstance(points, list) or len(points) < 3:
        raise ValueError('ROI requires at least three vertices')
    for p in points:
        if not isinstance(p, (list,tuple)) or len(p) != 2 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) for v in p):
            raise ValueError('ROI vertices must be finite pixel coordinate pairs')
        if resolution and not (0 <= p[0] < resolution['width'] and 0 <= p[1] < resolution['height']):
            raise ValueError('ROI vertex outside calibration resolution')
    if any(a == b for a,b in zip(points,points[1:]+points[:1])):
        raise ValueError('ROI has repeated adjacent vertices')
    area = sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(points,points[1:]+points[:1]))
    if abs(area) < 1e-8:
        raise ValueError('ROI has zero area')
    n = len(points)
    for i in range(n):
        for j in range(i+1,n):
            if j in (i,(i+1)%n) or (i == 0 and j == n-1):
                continue
            if segments_intersect(points[i],points[(i+1)%n],points[j],points[(j+1)%n]):
                raise ValueError('ROI polygon self-intersects')


def polygons_overlap(a,b):
    from .slots import contains
    if any(contains(b,p) for p in a) or any(contains(a,p) for p in b):
        return True
    return any(segments_intersect(a[i],a[(i+1)%len(a)],b[j],b[(j+1)%len(b)]) for i in range(len(a)) for j in range(len(b)))


def scaled_rois(rois, calibration, frame_size):
    if not rois:
        return rois
    if not calibration:
        raise ValueError('roi_resolution is required for configured ROIs')
    width,height = frame_size
    cw,ch = calibration['width'],calibration['height']
    if abs(width/cw-height/ch) > 1e-6:
        raise ValueError(f'ROI aspect ratio mismatch: calibrated {cw}x{ch}, actual {width}x{height}; recalibrate')
    sx,sy = width/cw,height/ch
    return {slot:[[x*sx,y*sy] for x,y in points] for slot,points in rois.items()}
