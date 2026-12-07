"""이용자 웹 (web/ 정적 파일)과 웹이 그릴 지도."""
from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from ..map_service import read_map, sample_data, ROOT
from .parking import get_db

router = APIRouter(tags=['이용자 웹'])


@router.get('/', include_in_schema=False)
def index():
    return FileResponse(ROOT / 'web/index.html')


@router.get('/web/map')
def web_map(request: Request, floor: str = Query(..., min_length=1), db: Session = Depends(get_db)):
    """`/map` 에 QR 위치, 구역, 바닥 그림(지도 파일의 demo_layout, 층이 같을 때만)을 더한 것."""
    data = read_map(db, floor)
    try:
        sample = sample_data(request.app.state.settings.map_file)
    except (OSError, ValueError):
        sample = {}
    layout = sample.get('demo_layout') if sample.get('floor') == floor else None
    return {**{k: data[k] for k in ('floor', 'nodes', 'edges', 'slots', 'zones', 'qr_locations')}, 'layout': layout}
