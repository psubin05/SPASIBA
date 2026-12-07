"""지도 표 6개 (수빈 담당). 우리 쪽은 읽기만 한다.

원본: 수빈의 db/map_schema.sql (subin_server d36f941, 사본은 server/db/map_schema.sql).
통합 지도에는 카메라가 없는 칸이 있어 parking_slot.camera_id를 nullable로 맞췄다.
SQL 스키마와 열 이름은 tests/test_models.py::test_map_columns_match_subin_sql로 대조한다.
운영 PostgreSQL에서는 수빈의 SQL을 먼저 실행하면 create_all이 이 표들은 건너뛴다.
"""
from __future__ import annotations

from sqlalchemy import CheckConstraint, Double, ForeignKey, PrimaryKeyConstraint, Text
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base, JsonType


class Zone(Base):
    __tablename__ = "zone"
    zone_id: Mapped[str] = mapped_column(Text, primary_key=True)
    floor: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)


class Camera(Base):
    __tablename__ = "camera"
    camera_id: Mapped[str] = mapped_column(Text, primary_key=True)
    zone_id: Mapped[str] = mapped_column(Text, ForeignKey("zone.zone_id"), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)


class MapNode(Base):
    __tablename__ = "map_node"
    __table_args__ = (
        CheckConstraint("type IN ('entrance','kiosk','junction','slot_front','elevator')"),
    )
    node_id: Mapped[str] = mapped_column(Text, primary_key=True)
    floor: Mapped[str] = mapped_column(Text, nullable=False)
    x: Mapped[float] = mapped_column(Double, nullable=False)
    y: Mapped[float] = mapped_column(Double, nullable=False)
    type: Mapped[str] = mapped_column(Text, nullable=False)


class ParkingSlot(Base):
    __tablename__ = "parking_slot"
    slot_id: Mapped[str] = mapped_column(Text, primary_key=True)
    zone_id: Mapped[str] = mapped_column(Text, ForeignKey("zone.zone_id"), nullable=False)
    camera_id: Mapped[str | None] = mapped_column(Text, ForeignKey("camera.camera_id"), nullable=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    roi = mapped_column(JsonType)
    node_id: Mapped[str] = mapped_column(Text, ForeignKey("map_node.node_id"), nullable=False)
    polygon = mapped_column(JsonType)  # 웹 지도 경계 (/map 응답용), 카메라 roi와 다른 좌표계


class MapEdge(Base):
    __tablename__ = "map_edge"
    __table_args__ = (
        PrimaryKeyConstraint("from_node", "to_node"),
        CheckConstraint("length_m > 0"),
        CheckConstraint("from_node <> to_node"),
    )
    from_node: Mapped[str] = mapped_column(Text, ForeignKey("map_node.node_id"), nullable=False)
    to_node: Mapped[str] = mapped_column(Text, ForeignKey("map_node.node_id"), nullable=False)
    length_m: Mapped[float] = mapped_column(Double, nullable=False)


class QrLocation(Base):
    __tablename__ = "qr_location"
    location_id: Mapped[str] = mapped_column(Text, primary_key=True)
    node_id: Mapped[str] = mapped_column(Text, ForeignKey("map_node.node_id"), nullable=False)
    floor: Mapped[str] = mapped_column(Text, nullable=False)
    name: Mapped[str] = mapped_column(Text, nullable=False)
