from enum import Enum


class Occupancy(str, Enum):
    EMPTY = "EMPTY"
    OCCUPIED = "OCCUPIED"
    UNKNOWN = "UNKNOWN"


def contains(polygon, point):
    x, y = point
    inside = False
    for a, b in zip(polygon, polygon[1:] + polygon[:1]):
        if abs((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0])) < 1e-8 and min(a[0],b[0]) <= x <= max(a[0],b[0]) and min(a[1],b[1]) <= y <= max(a[1],b[1]):
            return True  # Boundary is inclusive; adjacent ROIs become ambiguous.
        if (a[1] > y) != (b[1] > y):
            crossing = (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1]) + a[0]
            if x < crossing:
                inside = not inside
    return inside


class SlotResolver:
    """ROI bbox-centre candidates only; no motion/occupancy inference."""
    def __init__(self, config):
        self.config = config

    def candidates(self, bbox):
        if self.config.single_slot:
            return [self.config.single_slot]
        if not bbox or len(bbox) != 4:
            return []
        point = ((bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2)
        matches = [slot for slot, polygon in self.config.rois.items() if contains(polygon, point)]
        if len(matches) > 1:
            cores = getattr(self.config, 'core_rois', {}) or {}
            narrowed = [slot for slot in matches if slot in cores and contains(cores[slot], point)]
            if len(narrowed) == 1:
                return narrowed
        return matches

    def resolve(self, bbox):
        matches = self.candidates(bbox)
        return matches[0] if len(matches) == 1 else None
