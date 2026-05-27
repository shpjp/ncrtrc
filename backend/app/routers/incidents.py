from datetime import date, datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth.deps import depot_filter_depot_id, get_current_user, require_roles
from app.database import get_db
from app.models.duty import Duty
from app.models.incident import Incident, IncidentEvent
from app.models.user import User
from app.schemas.common import IncidentCreate, IncidentOut, IncidentStatusUpdate

VALID_TRANSITIONS = {
    "open": {"acknowledged"},
    "acknowledged": {"in_progress"},
    "in_progress": {"resolved"},
    "resolved": {"closed"},
}

router = APIRouter(prefix="/incidents", tags=["incidents"])
PANIC_COOLDOWN_SECONDS = 30


@router.get("", response_model=list[IncidentOut])
def list_incidents(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    status: str | None = None,
    severity: str | None = None,
    mine_only: bool = False,
) -> list[Incident]:
    q = db.query(Incident)
    depot_id = depot_filter_depot_id(user)
    if depot_id is not None:
        q = q.filter(Incident.depot_id == depot_id)
    if status:
        q = q.filter(Incident.status == status)
    if severity:
        q = q.filter(Incident.severity == severity)
    if mine_only:
        q = q.filter((Incident.raised_by == user.id) | (Incident.assigned_to == user.id))
    return q.order_by(Incident.created_at.desc()).all()


@router.post("", response_model=IncidentOut)
def create_incident(
    body: IncidentCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> Incident:
    incident = Incident(
        type=body.type,
        severity=body.severity,
        status="open",
        raised_by=user.id,
        vehicle_id=body.vehicle_id,
        depot_id=user.depot_id,
        description=body.description,
        created_at=datetime.now(timezone.utc),
    )
    db.add(incident)
    db.flush()
    db.add(
        IncidentEvent(
            incident_id=incident.id,
            actor_id=user.id,
            from_status=None,
            to_status="open",
            note="Incident raised",
            ts=datetime.now(timezone.utc),
        )
    )
    db.commit()
    db.refresh(incident)
    return incident


@router.post("/panic", response_model=IncidentOut)
def panic(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles("driver", "conductor"))],
    vehicle_id: int | None = None,
) -> Incident:
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=PANIC_COOLDOWN_SECONDS)
    recent_panic = (
        db.query(Incident)
        .filter(
            Incident.raised_by == user.id,
            Incident.created_at >= cutoff,
            Incident.description == "PANIC button pressed by driver",
        )
        .first()
    )
    if recent_panic:
        raise HTTPException(
            status_code=429,
            detail=f"Panic already raised. Please wait {PANIC_COOLDOWN_SECONDS} seconds before retrying.",
        )

    if vehicle_id is None:
        duty = (
            db.query(Duty)
            .filter(Duty.driver_id == user.id, Duty.date == date.today(), Duty.status == "published")
            .first()
        )
        if duty:
            vehicle_id = duty.vehicle_id
    return create_incident(
        IncidentCreate(
            type="breakdown",
            severity="P1",
            description="PANIC button pressed by driver",
            vehicle_id=vehicle_id,
        ),
        db,
        user,
    )


@router.get("/{incident_id}")
def get_incident(
    incident_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> dict:
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Not found")
    depot_id = depot_filter_depot_id(user)
    if depot_id is not None and incident.depot_id != depot_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    events = (
        db.query(IncidentEvent)
        .filter(IncidentEvent.incident_id == incident_id)
        .order_by(IncidentEvent.ts)
        .all()
    )
    return {
        "incident": IncidentOut.model_validate(incident),
        "events": [
            {
                "ts": e.ts,
                "actor_id": e.actor_id,
                "from_status": e.from_status,
                "to_status": e.to_status,
                "note": e.note,
            }
            for e in events
        ],
    }


@router.patch("/{incident_id}/status", response_model=IncidentOut)
def update_status(
    incident_id: int,
    body: IncidentStatusUpdate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles("depot_manager", "control_operator", "admin"))],
) -> Incident:
    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404, detail="Not found")
    allowed = VALID_TRANSITIONS.get(incident.status, set())
    if body.to_status not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Cannot transition from {incident.status} to {body.to_status}",
        )
    prev = incident.status
    incident.status = body.to_status
    if body.assigned_to is not None:
        incident.assigned_to = body.assigned_to
    if body.to_status == "resolved":
        incident.resolved_at = datetime.now(timezone.utc)
    db.add(
        IncidentEvent(
            incident_id=incident.id,
            actor_id=user.id,
            from_status=prev,
            to_status=body.to_status,
            note=body.note,
            ts=datetime.now(timezone.utc),
        )
    )
    db.commit()
    db.refresh(incident)
    return incident
