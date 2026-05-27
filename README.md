# NCRTC Bus Management System (Capstone MVP)

FastAPI + PostgreSQL/PostGIS + React (Vite) monorepo: **AVLS**, **Scheduling**, **IMS**, **CMS**.

> **Demo honesty:** GPS data is **seeded** and optionally animated with a **tick script**. Production would use device ingest -> queue -> processor.

## Quick start

```bash
cd ncrtc-bus-system
cp .env.example .env   # if .env missing
docker compose up --build
```

| Service   | URL |
|-----------|-----|
| Frontend  | http://localhost:5173 |
| API       | http://localhost:8000 |
| API docs  | http://localhost:8000/docs |

### Live map animation (optional)

```bash
docker compose --profile live up
```

## Demo credentials (password for all: `password`)

| Username        | Role              |
|-----------------|-------------------|
| `admin`         | admin             |
| `control`       | control_operator  |
| `manager_noida` | depot_manager     |
| `driver1`       | driver            |
| `driver2`       | driver            |

## Demo flow

See [DEMO.md](./DEMO.md) for the full click-by-click script.

## Implemented modules

| Module | Features |
|--------|----------|
| **AVLS** | Live map, depot filter, 30-min trail, trip history |
| **Scheduling** | Roster grid (drivers x 7 days), assign, publish, routes (admin) |
| **IMS** | Incident list, status workflow, panic (auto-links today's vehicle) |
| **CMS** | Create notices, audience targeting, read receipts |

## Project layout

```
backend/          FastAPI, SQLAlchemy, Alembic, seed
frontend/         React + Vite + react-leaflet
scripts/tick.py   Simulated GPS drip feed
docker-compose.yml
```

## Tests

```bash
docker compose exec api pytest -q
```

## Local dev (without Docker)

```bash
cd backend && pip install -r requirements.txt
alembic upgrade head && python -m app.seed
uvicorn app.main:app --reload

cd frontend && npm install
VITE_API_URL=http://localhost:8000 npm run dev
```

## Troubleshooting

See [TROUBLESHOOTING.md](./TROUBLESHOOTING.md).

## Stretch (optional)

- WebSocket live updates
- Geofence breach alerts
- SLA timers on incidents
- Trip replay scrubber
