from datetime import date, datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.auth.deps import depot_filter_depot_id, get_current_user
from app.database import get_db
from app.models.duty import Duty
from app.models.gps_ping import GpsPing
from app.models.route import Route
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.common import PositionOut, TrailPoint

router = APIRouter(prefix="/avls", tags=["avls"])


@router.get("/positions", response_model=list[PositionOut])
def latest_positions(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    depot_id: int | None = Query(None),
) -> list[PositionOut]:
    allowed_depot = depot_filter_depot_id(user)
    if allowed_depot is not None:
        depot_id = allowed_depot
    elif depot_id is None:
        depot_id = None

    subq = (
        select(GpsPing.vehicle_id, func.max(GpsPing.ts).label("max_ts"))
        .group_by(GpsPing.vehicle_id)
        .subquery()
    )
    q = (
        db.query(GpsPing, Vehicle)
        .join(subq, (GpsPing.vehicle_id == subq.c.vehicle_id) & (GpsPing.ts == subq.c.max_ts))
        .join(Vehicle, Vehicle.id == GpsPing.vehicle_id)
    )
    if depot_id is not None:
        q = q.filter(Vehicle.depot_id == depot_id)

    today = datetime.now(timezone.utc).date()
    results: list[PositionOut] = []
    for ping, vehicle in q.all():
        duty = (
            db.query(Duty, User, Route)
            .join(User, User.id == Duty.driver_id)
            .join(Route, Route.id == Duty.route_id)
            .filter(Duty.vehicle_id == vehicle.id, Duty.date == today, Duty.status == "published")
            .first()
        )
        driver_name = duty[1].full_name if duty else None
        route_name = duty[2].name if duty else None
        results.append(
            PositionOut(
                vehicle_id=vehicle.id,
                reg_no=vehicle.reg_no,
                depot_id=vehicle.depot_id,
                lat=ping.lat,
                lng=ping.lng,
                speed_kmh=ping.speed_kmh,
                ts=ping.ts,
                driver_name=driver_name,
                route_name=route_name,
            )
        )
    return results


@router.get("/vehicles/{vehicle_id}/trail", response_model=list[TrailPoint])
def vehicle_trail(
    vehicle_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    minutes: int = Query(30, ge=1, le=240),
) -> list[TrailPoint]:
    vehicle = db.get(Vehicle, vehicle_id)
    if not vehicle:
        return []
    allowed = depot_filter_depot_id(user)
    if allowed is not None and vehicle.depot_id != allowed:
        return []

    since = datetime.now(timezone.utc) - timedelta(minutes=minutes)
    pings = (
        db.query(GpsPing)
        .filter(GpsPing.vehicle_id == vehicle_id, GpsPing.ts >= since)
        .order_by(GpsPing.ts)
        .all()
    )
    return [TrailPoint(lat=p.lat, lng=p.lng, ts=p.ts, speed_kmh=p.speed_kmh) for p in pings]


@router.get("/history", response_model=list[TrailPoint])
def trip_history(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    vehicle_id: int = Query(...),
    day: date = Query(...),
) -> list[TrailPoint]:
    vehicle = db.get(Vehicle, vehicle_id)
    if not vehicle:
        return []
    allowed = depot_filter_depot_id(user)
    if allowed is not None and vehicle.depot_id != allowed:
        return []

    start = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
    end = start + timedelta(days=1)
    pings = (
        db.query(GpsPing)
        .filter(GpsPing.vehicle_id == vehicle_id, GpsPing.ts >= start, GpsPing.ts < end)
        .order_by(GpsPing.ts)
        .all()
    )
    return [TrailPoint(lat=p.lat, lng=p.lng, ts=p.ts, speed_kmh=p.speed_kmh) for p in pings]
