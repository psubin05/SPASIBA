import logging
from .config import Config
from .crops import CropCache
from .events import consensus, make_event, normalize_plate
from .slots import Occupancy, SlotResolver
from .roi import scaled_rois
from .map_loader import ParkingMap
from .store import Store
from .transport import MQTTTransport

LOG = logging.getLogger(__name__)


class EdgeRuntime:
    def __init__(self, config, network=True):
        self.config = config
        if config.publish_on_consensus:
            LOG.warning('DEMO: OCR consensus publication enabled without stopped-vehicle detection')
        self.parking_map = ParkingMap(config.map_path) if config.map_path else None
        if self.parking_map:
            self.parking_map.validate_config(config)
        self.store = Store(config.database, config.max_pending)
        self.resolver = SlotResolver(config)
        self.frame_size = None
        self.track_slots = {}
        self.track_hits = {}
        self.last_status = {}
        self.last_events = {}
        self.crops = CropCache(config.crop_ttl) if config.crop_enabled else None
        self.transport = None
        if network:
            try:
                self.transport = MQTTTransport(config, self.store, self.crops)
                self.transport.start()
            except Exception:
                LOG.exception('MQTT unavailable; OCR continues with durable local outbox')

    def set_frame_size(self, width, height):
        size = (width, height)
        if size == self.frame_size:
            return
        rois = scaled_rois(self.config.rois, self.config.roi_resolution, size)
        core_rois = scaled_rois(self.config.core_rois, self.config.roi_resolution, size)
        from types import SimpleNamespace
        self.resolver = SlotResolver(SimpleNamespace(single_slot=self.config.single_slot, rois=rois, core_rois=core_rois))
        self.frame_size = size

    def observe(self, pairs):
        candidates = {}
        ambiguous = set()
        active = {getattr(track, 'track_id', id(track)) for _, track in pairs}
        for key in list(self.track_slots):
            if key not in active:
                self.track_slots.pop(key, None)
                self.track_hits.pop(key, None)
        for result, track in pairs:
            track_id = getattr(track, 'track_id', id(track))
            slots = self.resolver.candidates(result.get('bbox'))
            if len(slots) != 1:
                ambiguous.update(slots)
                result['mapping_status'] = 'AMBIGUOUS' if slots else 'OUTSIDE_ROI'
                self.track_slots.pop(track_id, None)
                self.track_hits.pop(track_id, None)
                if hasattr(track, 'track_id'):
                    track.readings.clear()
                continue
            slot = slots[0]
            result['slot_id'] = slot
            if self.track_slots.get(track_id) != slot:
                self.track_slots[track_id] = slot
                self.track_hits[track_id] = 1
                if hasattr(track, 'track_id'):
                    track.readings.clear()
                if hasattr(track, 'track_id') and result.get('format_valid'):
                    track.readings.append((result['plate_text'], result['ocr_confidence']))
            else:
                self.track_hits[track_id] += 1
            reading = consensus(track.readings, self.config.min_votes) if self.track_hits[track_id] >= 2 or not hasattr(track, 'track_id') else None
            result['mapping_status'] = 'MAPPED' if reading else ('CONFIRMING' if result.get('format_valid') else 'DETECTED')
            candidates.setdefault(slot, []).append((reading, result, track))
        emitted = []
        for slot, values in candidates.items():
            # Multiple visible tracks in a slot are ambiguous, even if text agrees.
            if len(values) != 1 or slot in ambiguous:
                for _, result, track in values:
                    result['mapping_status'] = 'AMBIGUOUS'
                    key = getattr(track, 'track_id', id(track))
                    self.track_slots.pop(key, None)
                    self.track_hits.pop(key, None)
                    if hasattr(track, 'track_id'):
                        track.readings.clear()
                continue
            state = self.store.occupancy(slot)
            if state == Occupancy.EMPTY or (state == Occupancy.UNKNOWN and not self.config.publish_on_consensus):
                continue
            reading, result, _ = values[0]
            if not reading or result.get('format_valid') is False:
                continue
            if result.get('plate_text') and normalize_plate(result['plate_text']) != reading[0]:
                continue  # Do not publish stale consensus over a contradictory current read.
            if self.parking_map:
                self.parking_map.validate_assignment(self.config.camera_id, slot)
            event = make_event(self.config, slot, reading)
            if self.store.enqueue(event):
                emitted.append(event)
                result['mapping_status'] = 'QUEUED'
                self.last_events[(slot, reading[0])] = event['event_id']
                LOG.info('event queued event_id=%s slot=%s votes=%s frames=%s',
                         event['event_id'], slot, event['votes'], event['frames'])
                if self.crops and result.get('crop') is not None:
                    try:
                        self.crops.put(event, result['crop'])
                    except Exception:
                        LOG.exception('optional crop encoding failed')
            else:
                event_id = self.last_events.get((slot, reading[0]))
                result['mapping_status'] = ('QUEUED' if event_id and self.store.pending_event(event_id) else 'PUBLISHED' if event_id and self.transport else 'DUPLICATE')
        return emitted

    @property
    def mqtt_status(self):
        if not self.transport:
            return 'DISABLED'
        return 'CONNECTED' if self.transport.connected.is_set() else 'OFFLINE'

    def close(self):
        if self.transport:
            self.transport.stop()
        self.store.close()


def add_arguments(parser):
    parser.add_argument('--mqtt', action='store_true', help='Enable optional Edge–Cloud integration')
    parser.add_argument('--edge-config', help='Edge JSON configuration path')
    parser.add_argument('--show-roi', action='store_true', help='Show calibrated parking ROIs')


def optional_runtime(args):
    if not args.edge_config:
        if args.mqtt:
            LOG.error("--mqtt requires --edge-config")
        return None
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s %(message)s')
    try:
        return EdgeRuntime(Config.load(args.edge_config), network=args.mqtt)
    except Exception:
        LOG.exception('Edge config invalid; integration disabled, OCR continues')
        return None
