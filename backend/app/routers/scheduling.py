from datetime import date, datetime, time, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth.deps import depot_filter_depot_id, get_current_user, require_roles
from app.database import get_db
from app.models.depot import Depot
from app.models.duty import Duty
from app.models.route import Route, RouteStop
from app.models.stop import Stop
from app.models.user import User
from app.models.vehicle import Vehicle
from app.schemas.common import DutyOut, RouteCreate, RouteStopIn, RosterCellOut

router = APIRouter(prefix="/scheduling", tags=["scheduling"])


@router.get("/depots")
def list_depots(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> list[dict]:
    depots = db.query(Depot).order_by(Depot.name).all()
    return [{"id": d.id, "code": d.code, "name": d.name} for d in depots]


@router.get("/drivers")
def list_drivers(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    depot_id: int | None = None,
) -> list[dict]:
    allowed = depot_filter_depot_id(user)
    if allowed is not None:
        depot_id = allowed
    q = db.query(User).filter(User.role.in_(["driver", "conductor"]))
    if depot_id is not None:
        q = q.filter(User.depot_id == depot_id)
    return [
        {"id": u.id, "username": u.username, "full_name": u.full_name, "depot_id": u.depot_id}
        for u in q.order_by(User.full_name).all()
    ]


@router.get("/vehicles")
def list_vehicles(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    depot_id: int | None = None,
) -> list[dict]:
    allowed = depot_filter_depot_id(user)
    if allowed is not None:
        depot_id = allowed
    q = db.query(Vehicle).filter(Vehicle.status == "active")
    if depot_id is not None:
        q = q.filter(Vehicle.depot_id == depot_id)
    return [{"id": v.id, "reg_no": v.reg_no, "depot_id": v.depot_id} for v in q.order_by(Vehicle.reg_no).all()]


@router.get("/stops")
def list_stops(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> list[dict]:
    stops = db.query(Stop).order_by(Stop.name).all()
    return [{"id": s.id, "name": s.name, "lat": s.lat, "lng": s.lng} for s in stops]


@router.get("/roster")
def get_roster(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    week_start: date | None = None,
    depot_id: int | None = None,
) -> dict:
    allowed = depot_filter_depot_id(user)
    if allowed is not None:
        depot_id = allowed
    if depot_id is None:
        first = db.query(Depot).order_by(Depot.id).first()
        depot_id = first.id if first else 1
    if week_start is None:
        week_start = date.today() - timedelta(days=1)
    week_end = week_start + timedelta(days=6)
    days = [week_start + timedelta(days=i) for i in range(7)]

    drivers = (
        db.query(User)
        .filter(User.role.in_(["driver", "conductor"]), User.depot_id == depot_id)
        .order_by(User.full_name)
        .all()
    )
    vehicles = (
        db.query(Vehicle)
        .filter(Vehicle.depot_id == depot_id, Vehicle.status == "active")
        .order_by(Vehicle.reg_no)
        .all()
    )
    routes = db.query(Route).filter(Route.depot_id == depot_id).order_by(Route.code).all()

    duties = (
        db.query(Duty, Vehicle, Route)
        .join(Vehicle, Vehicle.id == Duty.vehicle_id)
        .join(Route, Route.id == Duty.route_id)
        .filter(Vehicle.depot_id == depot_id, Duty.date >= week_start, Duty.date <= week_end)
        .all()
    )
    duty_map = {(d.driver_id, d.date.isoformat()): d for d, _, _ in duties}
    vehicle_map = {v.id: v.reg_no for v in vehicles}
    route_map = {r.id: r.name for r in routes}

    cells: list[RosterCellOut] = []
    for driver in drivers:
        for day in days:
            key = (driver.id, day.isoformat())
            duty = duty_map.get(key)
            if duty:
                cells.append(
                    RosterCellOut(
                        driver_id=driver.id,
                        date=day,
                        duty_id=duty.id,
                        vehicle_id=duty.vehicle_id,
                        vehicle_reg=vehicle_map.get(duty.vehicle_id, str(duty.vehicle_id)),
                        route_id=duty.route_id,
                        route_name=route_map.get(duty.route_id, str(duty.route_id)),
                        status=duty.status,
                    )
                )
            else:
                cells.append(
                    RosterCellOut(
                        driver_id=driver.id,
                        date=day,
                        duty_id=None,
                        vehicle_id=None,
                        vehicle_reg=None,
                        route_id=None,
                        route_name=None,
                        status=None,
                    )
                )

    return {
        "depot_id": depot_id,
        "week_start": week_start.isoformat(),
        "days": [d.isoformat() for d in days],
        "drivers": [
            {"id": d.id, "full_name": d.full_name, "username": d.username} for d in drivers
        ],
        "vehicles": [{"id": v.id, "reg_no": v.reg_no} for v in vehicles],
        "routes": [{"id": r.id, "code": r.code, "name": r.name} for r in routes],
        "cells": [c.model_dump() for c in cells],
    }



@router.get("/routes")
def list_routes(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    depot_id: int | None = None,
) -> list[dict]:
    allowed = depot_filter_depot_id(user)
    if allowed is not None:
        depot_id = allowed
    q = db.query(Route)
    if depot_id is not None:
        q = q.filter(Route.depot_id == depot_id)
    routes = q.all()
    out = []
    for r in routes:
        stops = (
            db.query(RouteStop, Stop)
            .join(Stop, Stop.id == RouteStop.stop_id)
            .filter(RouteStop.route_id == r.id)
            .order_by(RouteStop.sequence)
            .all()
        )
        out.append(
            {
                "id": r.id,
                "code": r.code,
                "name": r.name,
                "depot_id": r.depot_id,
                "stops": [
                    {
                        "stop_id": rs.stop_id,
                        "name": s.name,
                        "sequence": rs.sequence,
                        "planned_offset_min": rs.planned_offset_min,
                    }
                    for rs, s in stops
                ],
            }
        )
    return out


@router.post("/routes")
def create_route(
    body: RouteCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles("admin"))],
) -> dict:
    depot = db.get(Depot, body.depot_id)
    if not depot:
        raise HTTPException(status_code=400, detail="Invalid depot_id")

    route = Route(code=body.code, name=body.name, depot_id=body.depot_id)
    db.add(route)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Route code already exists")

    for s in body.stops:
        stop = db.get(Stop, s.stop_id)
        if not stop:
            db.rollback()
            raise HTTPException(status_code=400, detail=f"Invalid stop_id: {s.stop_id}")
        db.add(
            RouteStop(
                route_id=route.id,
                stop_id=s.stop_id,
                sequence=s.sequence,
                planned_offset_min=s.planned_offset_min,
            )
        )
    db.commit()
    db.refresh(route)
    return {"id": route.id, "code": route.code, "name": route.name}


@router.get("/duties")
def list_duties(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    depot_id: int | None = None,
    from_date: date | None = None,
    to_date: date | None = None,
) -> list[DutyOut]:
    allowed = depot_filter_depot_id(user)
    if allowed is not None:
        depot_id = allowed
    if from_date is None:
        from_date = date.today() - timedelta(days=1)
    if to_date is None:
        to_date = from_date + timedelta(days=6)

    q = db.query(Duty).join(Vehicle, Vehicle.id == Duty.vehicle_id)
    if depot_id is not None:
        q = q.filter(Vehicle.depot_id == depot_id)
    duties = q.filter(Duty.date >= from_date, Duty.date <= to_date).all()
    return duties


@router.post("/duties")
def assign_duty(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles("depot_manager", "admin"))],
    duty_date: date,
    vehicle_id: int,
    driver_id: int,
    route_id: int,
    start_time: time = time(6, 0),
) -> DutyOut:
    allowed = depot_filter_depot_id(user)
    vehicle = db.get(Vehicle, vehicle_id)
    if not vehicle:
        raise HTTPException(status_code=404, detail="Vehicle not found")
    if allowed is not None and vehicle.depot_id != allowed:
        raise HTTPException(status_code=403, detail="Wrong depot")

    existing = (
        db.query(Duty)
        .filter(Duty.driver_id == driver_id, Duty.date == duty_date)
        .first()
    )
    if existing:
        existing.vehicle_id = vehicle_id
        existing.route_id = route_id
        existing.start_time = start_time
        if existing.status != "published":
            existing.status = "draft"
        db.commit()
        db.refresh(existing)
        return existing

    duty = Duty(
        date=duty_date,
        vehicle_id=vehicle_id,
        driver_id=driver_id,
        route_id=route_id,
        start_time=start_time,
        status="draft",
    )
    db.add(duty)
    db.commit()
    db.refresh(duty)
    return duty


@router.post("/duties/publish")
def publish_duties(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles("depot_manager", "admin"))],
    depot_id: int = Query(...),
    duty_date: date = Query(...),
) -> dict:
    allowed = depot_filter_depot_id(user)
    if allowed is not None and depot_id != allowed:
        raise HTTPException(status_code=403, detail="Wrong depot")

    duties = (
        db.query(Duty)
        .join(Vehicle, Vehicle.id == Duty.vehicle_id)
        .filter(Vehicle.depot_id == depot_id, Duty.date == duty_date, Duty.status == "draft")
        .all()
    )
    for d in duties:
        d.status = "published"
    db.commit()
    return {"published": len(duties)}


@router.get("/duties/today", response_model=DutyOut | None)
def today_duty(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles("driver", "conductor"))],
) -> Duty | None:
    today = date.today()
    return (
        db.query(Duty)
        .filter(
            Duty.driver_id == user.id,
            Duty.date == today,
            Duty.status == "published",
        )
        .first()
    )


@router.post("/duties/{duty_id}/acknowledge", response_model=DutyOut)
def acknowledge_duty(
    duty_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles("driver", "conductor"))],
) -> Duty:
    duty = db.get(Duty, duty_id)
    if not duty or duty.driver_id != user.id:
        raise HTTPException(status_code=404, detail="Duty not found")
    duty.ack_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(duty)
    return duty
