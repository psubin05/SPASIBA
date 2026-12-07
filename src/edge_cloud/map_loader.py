"""Server map identifiers only. Map polygons are never camera pixel ROIs."""
import json
from pathlib import Path


class ParkingMap:
    def __init__(self, path):
        self.path = Path(path)
        data = json.loads(self.path.read_text(encoding='utf-8'))
        self.cameras = {row['camera_id'] for row in data['cameras']}
        if len(self.cameras) != len(data['cameras']):
            raise ValueError('duplicate camera_id in map')
        self.owners = {}
        for row in data['slots']:
            slot, camera = row['slot_id'], row['camera_id']
            if slot in self.owners or (camera is not None and camera not in self.cameras):
                raise ValueError(f'invalid or duplicate map assignment: {slot} -> {camera}')
            self.owners[slot] = camera

    def camera_ids(self):
        return sorted(self.cameras)

    def slot_ids(self):
        return sorted(self.owners)

    def slots_for(self, camera):
        self.validate_camera(camera)
        return sorted(slot for slot, owner in self.owners.items() if owner == camera)

    def camera_for(self, slot):
        if slot not in self.owners:
            raise ValueError(f'unknown slot_id: {slot}')
        return self.owners[slot]

    def validate_camera(self, camera):
        if camera not in self.cameras:
            raise ValueError(f'unknown camera_id: {camera}')

    def validate_assignment(self, camera, slot):
        self.validate_camera(camera)
        owner = self.camera_for(slot)
        if owner != camera:
            raise ValueError(f'{slot} is assigned to {owner or "no camera"}, not {camera}.')

    def validate_config(self, config):
        self.validate_camera(config.camera_id)
        slots = ([config.single_slot] if config.single_slot else []) + list(config.rois) + list(config.core_rois)
        for slot in slots:
            self.validate_assignment(config.camera_id, slot)
        return self.slots_for(config.camera_id)
