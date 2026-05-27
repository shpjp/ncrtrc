"""Seed demo data. Safe to re-run only on empty DB (skips if users exist)."""

from datetime import date, datetime, time, timedelta, timezone

from app.auth.security import hash_password
from app.database import SessionLocal
from app.models.depot import Depot
from app.models.duty import Duty
from app.models.gps_ping import GpsPing
from app.models.incident import Incident, IncidentEvent
from app.models.notice import Notice, NoticeRead
from app.models.route import Route, RouteStop
from app.models.stop import Stop
from app.models.user import User
from app.models.vehicle import Vehicle

# Sample path: Noida Sec-37 area (lat, lng)
NOIDA_PATH = [
    (28.5355, 77.3910),
    (28.5368, 77.3935),
    (28.5382, 77.3960),
    (28.5395, 77.3988),
    (28.5410, 77.4015),
    (28.5425, 77.4040),
    (28.5440, 77.4065),
    (28.5455, 77.4090),
]

DEMO_PASSWORD = "password"


def seed() -> None:
    db = SessionLocal()
    try:
        if db.query(User).first():
            print("Seed skipped - data already present")
            return

        depots = [
            Depot(
                code="NOI37",
                name="Noida Sec-37 Depot",
                location_lat=28.5355,
                location_lng=77.3910,
                polygon_geojson=None,
            ),
            Depot(
                code="AVIH",
                name="Anand Vihar Depot",
                location_lat=28.6469,
                location_lng=77.3164,
                polygon_geojson=None,
            ),
        ]
        db.add_all(depots)
        db.flush()

        stops = [
            Stop(name="Noida Sec-37 RRTS", lat=28.5355, lng=77.3910),
            Stop(name="Atta Market", lat=28.5382, lng=77.3960),
            Stop(name="Sector 18", lat=28.5410, lng=77.4015),
            Stop(name="Botanical Garden", lat=28.5455, lng=77.4090),
            Stop(name="Anand Vihar ISBT", lat=28.6469, lng=77.3164),
        ]
        db.add_all(stops)
        db.flush()

        route = Route(code="R-NOI-01", name="Noida Sec-37 Feeder", depot_id=depots[0].id)
        db.add(route)
        db.flush()
        for i, stop in enumerate(stops[:4]):
            db.add(
                RouteStop(
                    route_id=route.id,
                    stop_id=stop.id,
                    sequence=i + 1,
                    planned_offset_min=i * 8,
                )
            )

        vehicles = []
        for i in range(1, 11):
            depot = depots[0] if i <= 6 else depots[1]
            v = Vehicle(reg_no=f"DL1PC{i:04d}", depot_id=depot.id, status="active")
            vehicles.append(v)
        db.add_all(vehicles)
        db.flush()

        users = [
            User(
                username="admin",
                password_hash=hash_password(DEMO_PASSWORD),
                full_name="System Admin",
                role="admin",
                depot_id=None,
            ),
            User(
                username="control",
                password_hash=hash_password(DEMO_PASSWORD),
                full_name="Control Room",
                role="control_operator",
                depot_id=None,
            ),
            User(
                username="manager_noida",
                password_hash=hash_password(DEMO_PASSWORD),
                full_name="Noida Depot Manager",
                role="depot_manager",
                depot_id=depots[0].id,
            ),
            User(
                username="driver1",
                password_hash=hash_password(DEMO_PASSWORD),
                full_name="Ravi Kumar",
                role="driver",
                depot_id=depots[0].id,
                phone="9876500001",
            ),
            User(
                username="driver2",
                password_hash=hash_password(DEMO_PASSWORD),
                full_name="Suresh Singh",
                role="driver",
                depot_id=depots[0].id,
                phone="9876500002",
            ),
        ]
        db.add_all(users)
        db.flush()

        today = date.today()
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)

        for d, status in [(yesterday, "published"), (today, "published"), (tomorrow, "draft")]:
            duty = Duty(
                date=d,
                vehicle_id=vehicles[0].id,
                driver_id=users[3].id,
                route_id=route.id,
                start_time=time(6, 30),
                status=status,
                ack_at=datetime.now(timezone.utc) if d == today and status == "published" else None,
            )
            db.add(duty)

        # GPS history for vehicle 1 yesterday
        base_ts = datetime.combine(yesterday, time(7, 0), tzinfo=timezone.utc)
        for i, (lat, lng) in enumerate(NOIDA_PATH * 4):
            db.add(
                GpsPing(
                    vehicle_id=vehicles[0].id,
                    ts=base_ts + timedelta(minutes=i * 3),
                    lat=lat,
                    lng=lng,
                    speed_kmh=25.0 + (i % 5),
                    ignition_on=True,
                )
            )

        # Latest pings for active vehicles (for live map)
        now = datetime.now(timezone.utc)
        for idx, v in enumerate(vehicles[:8]):
            lat, lng = NOIDA_PATH[idx % len(NOIDA_PATH)]
            db.add(
                GpsPing(
                    vehicle_id=v.id,
                    ts=now - timedelta(seconds=idx * 2),
                    lat=lat,
                    lng=lng,
                    speed_kmh=20.0,
                    ignition_on=True,
                )
            )

        inc_open = Incident(
            type="complaint",
            severity="P2",
            status="open",
            raised_by=users[3].id,
            depot_id=depots[0].id,
            vehicle_id=vehicles[1].id,
            description="AC not working",
            created_at=now - timedelta(hours=5),
        )
        db.add(inc_open)
        db.flush()
        db.add(
            IncidentEvent(
                incident_id=inc_open.id,
                actor_id=users[3].id,
                from_status=None,
                to_status="open",
                note="Raised by driver",
                ts=inc_open.created_at,
            )
        )

        notice = Notice(
            title="Safety briefing - demo",
            body="All drivers must complete pre-trip inspection before first departure.",
            audience_json={"type": "role", "role": "driver"},
            publish_at=now - timedelta(days=1),
            created_by=users[0].id,
        )
        db.add(notice)
        db.flush()
        db.add(
            NoticeRead(
                notice_id=notice.id,
                user_id=users[4].id,
                read_at=now - timedelta(hours=2),
            )
        )

        db.commit()
        print("Seed complete - demo users: admin, control, manager_noida, driver1, driver2 / password")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
