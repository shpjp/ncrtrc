from datetime import date, datetime, time

from pydantic import BaseModel, Field


class DepotOut(BaseModel):
    id: int
    code: str
    name: str
    location_lat: float
    location_lng: float

    model_config = {"from_attributes": True}


class VehicleOut(BaseModel):
    id: int
    reg_no: str
    depot_id: int
    status: str

    model_config = {"from_attributes": True}


class PositionOut(BaseModel):
    vehicle_id: int
    reg_no: str
    depot_id: int
    lat: float
    lng: float
    speed_kmh: float
    ts: datetime
    driver_name: str | None = None
    route_name: str | None = None


class TrailPoint(BaseModel):
    lat: float
    lng: float
    ts: datetime
    speed_kmh: float


class NoticeCreate(BaseModel):
    title: str
    body: str
    audience: dict = Field(default_factory=lambda: {"type": "all"})
    publish_at: datetime | None = None


class NoticeOut(BaseModel):
    id: int
    title: str
    body: str
    audience_json: dict
    publish_at: datetime

    model_config = {"from_attributes": True}


class IncidentCreate(BaseModel):
    type: str
    severity: str = "P2"
    description: str
    vehicle_id: int | None = None


class IncidentStatusUpdate(BaseModel):
    to_status: str
    note: str
    assigned_to: int | None = None


class IncidentOut(BaseModel):
    id: int
    type: str
    severity: str
    status: str
    description: str
    vehicle_id: int | None
    depot_id: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class DutyOut(BaseModel):
    id: int
    date: date
    vehicle_id: int
    driver_id: int
    route_id: int
    start_time: time
    status: str
    ack_at: datetime | None

    model_config = {"from_attributes": True}


class RouteStopIn(BaseModel):
    stop_id: int
    sequence: int
    planned_offset_min: int


class RouteCreate(BaseModel):
    code: str
    name: str
    depot_id: int
    stops: list[RouteStopIn]


class RosterCellOut(BaseModel):
    driver_id: int
    date: date
    duty_id: int | None
    vehicle_id: int | None
    vehicle_reg: str | None
    route_id: int | None
    route_name: str | None
    status: str | None
