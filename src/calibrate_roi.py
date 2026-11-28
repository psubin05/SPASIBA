"""Interactive camera pixel ROI editor; no OCR/AI model is loaded."""
import argparse
import json
from pathlib import Path
import sys

import cv2
import numpy as np

from edge_cloud.map_loader import ParkingMap
from edge_cloud.config import Config
from edge_cloud.roi import validate_polygon, polygons_overlap


def load_source(args):
    if args.image:
        frame = cv2.imread(args.image)
        if frame is None:
            raise ValueError(f'cannot read image: {args.image}')
        return None, frame
    if args.pi_camera:
        from picamera2 import Picamera2
        camera = Picamera2()
        camera.configure(camera.create_video_configuration(main={'size':(args.width,args.height),'format':'RGB888'}))
        camera.start()
        return camera, None
    cap = cv2.VideoCapture(args.video if args.video else args.camera)
    if not args.video:
        cap.set(cv2.CAP_PROP_FRAME_WIDTH,args.width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT,args.height)
    if not cap.isOpened():
        raise ValueError('cannot open camera/video')
    return cap, None


def main():
    parser=argparse.ArgumentParser(description='Calibrate camera pixel ROIs from server map IDs')
    parser.add_argument('--map', default='map/b2_layout_1118.json')
    parser.add_argument('--camera-id', required=True)
    source=parser.add_mutually_exclusive_group()
    source.add_argument('--camera',type=int,default=0)
    source.add_argument('--pi-camera',action='store_true')
    source.add_argument('--image')
    source.add_argument('--video')
    parser.add_argument('--width',type=int,default=1280)
    parser.add_argument('--height',type=int,default=720)
    parser.add_argument('--output')
    parser.add_argument('--list-slots',action='store_true')
    args=parser.parse_args()
    parking=ParkingMap(args.map)
    slots=parking.slots_for(args.camera_id)
    if args.list_slots:
        print(f'Selected camera: {args.camera_id}\nAssigned parking slots:')
        print('\n'.join('- '+slot for slot in slots))
        return
    if not args.output:
        parser.error('--output is required for editing')
    path=Path(args.output)
    values=json.loads(path.read_text(encoding='utf-8')) if path.exists() else {}
    if values.get('camera_id',args.camera_id) != args.camera_id:
        raise ValueError('existing config belongs to another camera')
    values.update(camera_id=args.camera_id,map_path=args.map)
    values.setdefault('database',f'outputs/{args.camera_id}/events.sqlite3')
    values.setdefault('rois',{})
    values['single_slot']=None
    parking.validate_config(Config(**{k:v for k,v in values.items() if k in Config.__dataclass_fields__}))
    source_obj,still=load_source(args)
    frame=still
    if frame is None:
        frame=source_obj.capture_array('main') if args.pi_camera else source_obj.read()[1]
        if args.pi_camera:
            frame=cv2.cvtColor(frame,cv2.COLOR_RGB2BGR)
    if frame is None:
        raise ValueError('no source frame')
    h,w=frame.shape[:2]
    resolution={'width':w,'height':h}
    old=values.get('roi_resolution')
    if old and old != resolution and values['rois']:
        raise ValueError(f'existing ROI resolution {old} differs from source {resolution}; recalibrate into a new file')
    values['roi_resolution']=resolution
    index=0
    vertices=[]
    message='Click corners around the slot in order, then press Enter.'
    def click(event,x,y,flags,param):
        if event==cv2.EVENT_LBUTTONDOWN:
            vertices.append([x,y])
    cv2.namedWindow('SPASIBA ROI')
    cv2.setMouseCallback('SPASIBA ROI',click)
    print('Click vertex | Enter confirm | Backspace undo | c clear | a/d previous/next | k skip | s save | q quit')
    try:
        while True:
            if still is None:
                fresh=source_obj.capture_array('main') if args.pi_camera else source_obj.read()[1]
                if fresh is not None:
                    frame=cv2.cvtColor(fresh,cv2.COLOR_RGB2BGR) if args.pi_camera else fresh
            canvas=frame.copy()
            for slot,poly in values['rois'].items():
                cv2.polylines(canvas,[np.asarray(poly,dtype=np.int32)],True,(0,255,0),2)
                cv2.putText(canvas,slot,tuple(map(int,poly[0])),cv2.FONT_HERSHEY_SIMPLEX,.6,(0,255,0),2)
            if vertices:
                cv2.polylines(canvas,[np.asarray(vertices,dtype=np.int32)],False,(0,255,255),2)
            lines=[f'{args.camera_id} {slots[index]} ({index+1}/{len(slots)})',
                   'click:add Enter:confirm Backspace:undo c:clear',
                   'a/d:prev/next k:skip s:save q:quit']
            for n,line in enumerate(lines):
                cv2.putText(canvas,line,(12,25+26*n),cv2.FONT_HERSHEY_SIMPLEX,.58,(0,0,0),4)
                cv2.putText(canvas,line,(12,25+26*n),cv2.FONT_HERSHEY_SIMPLEX,.58,(255,255,255),1)
            cv2.rectangle(canvas,(0,h-38),(w,h),(0,0,0),-1)
            cv2.putText(canvas,message[:100],(12,h-12),cv2.FONT_HERSHEY_SIMPLEX,.65,(255,255,255),2)
            cv2.imshow('SPASIBA ROI',canvas)
            key=cv2.waitKey(30)&0xff
            if key in (13,10):
                try:
                    validate_polygon(vertices,resolution)
                    for other,poly in values['rois'].items():
                        if other!=slots[index] and polygons_overlap(vertices,poly):
                            print(f'WARNING: {slots[index]} overlaps {other}; overlapping detections will not publish')
                    values['rois'][slots[index]]=[p[:] for p in vertices]
                    message=f'{slots[index]} confirmed. Moving to next slot.'
                    vertices=[]
                    index=min(index+1,len(slots)-1)
                except ValueError as exc:
                    message=f'Invalid ROI: {exc}. Press c; click corners clockwise.'
                    print(f'ERROR: {exc}')
            elif key in (8,127) and vertices: vertices.pop()
            elif key==ord('c'): vertices=[]; values['rois'].pop(slots[index],None)
            elif key==ord('a'): index=max(0,index-1); vertices=[]
            elif key in (ord('d'),ord('k')): index=min(index+1,len(slots)-1); vertices=[]
            elif key==ord('s'):
                Config(**{k:v for k,v in values.items() if k in Config.__dataclass_fields__})
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_text(json.dumps(values,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
                message=f'Saved {len(values["rois"])}/{len(slots)} ROIs to {path}'
                print(f'Saved {path} ({len(values["rois"])}/{len(slots)} ROIs)')
            elif key in (ord('q'),27): break
    finally:
        cv2.destroyAllWindows()
        if source_obj:
            if args.pi_camera: source_obj.stop(); source_obj.close()
            else: source_obj.release()


if __name__=='__main__':
    main()
