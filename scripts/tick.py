"""Insert plausible GPS pings for active vehicles (run with docker compose --profile live)."""

import os
import sys
import time
from datetime import datetime, timezone

from sqlalchemy import create_engine, text

DATABASE_URL = os.environ.get(
    "DATABASE_URL", "postgresql+psycopg2://ncrtc:ncrtc_dev@db:5432/ncrtc"
)
INTERVAL = float(os.environ.get("TICK_INTERVAL_SEC", "7"))

# Step along path per vehicle (vehicle_id -> index)
cursor: dict[int, int] = {}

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


def main() -> None:
    engine = create_engine(DATABASE_URL)
    print(f"Tick script running every {INTERVAL}s", flush=True)
    while True:
        try:
            with engine.connect() as conn:
                rows = conn.execute(
                    text(
                        "SELECT id FROM vehicle WHERE status = 'active' ORDER BY id LIMIT 20"
                    )
                ).fetchall()
                now = datetime.now(timezone.utc)
                for (vehicle_id,) in rows:
                    idx = cursor.get(vehicle_id, 0)
                    lat, lng = NOIDA_PATH[idx % len(NOIDA_PATH)]
                    cursor[vehicle_id] = idx + 1
                    conn.execute(
                        text(
                            """
                            INSERT INTO gps_ping (vehicle_id, ts, lat, lng, speed_kmh, ignition_on)
                            VALUES (:vid, :ts, :lat, :lng, :speed, true)
                            """
                        ),
                        {
                            "vid": vehicle_id,
                            "ts": now,
                            "lat": lat,
                            "lng": lng,
                            "speed": 22.0 + (idx % 8),
                        },
                    )
                conn.commit()
        except Exception as exc:
            print(f"tick error: {exc}", file=sys.stderr)
        time.sleep(INTERVAL)


if __name__ == "__main__":
    main()
