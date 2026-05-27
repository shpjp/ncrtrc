# Architecture (MVP)

## System context

```mermaid
flowchart TB
  subgraph clients [Clients]
    Web[React Web App]
    Driver[PWA /driver route]
  end
  API[FastAPI monolith]
  DB[(PostgreSQL + PostGIS)]
  Tick[tick.py optional]

  Web --> API
  Driver --> API
  Tick --> DB
  API --> DB
```

## Modules (one backend, four routers)

| Module | Router prefix | Responsibility |
|--------|---------------|----------------|
| AVLS | `/avls` | Latest positions, 30-min trail, day history |
| Scheduling | `/scheduling` | Routes, duties, publish, driver ack |
| IMS | `/incidents` | CRUD, status workflow, panic |
| CMS | `/notices` | Publish, audience filter, read receipts |

Auth: `/auth/login` (OAuth2 form), `/auth/me`, JWT bearer on all other routes.

## Data model

Eleven tables per PRD section 6 - see `backend/app/models/`. Key indexes:

- `gps_ping (vehicle_id, ts)` - trails and live map
- `incident (status, depot_id)` - control room queue

## Production vs demo

| Demo | Production |
|------|------------|
| `seed.py` + `tick.py` | GPS device TCP ingest |
| Poll every 5s | WebSocket or SSE + stream processor |
| JSON depot polygon | PostGIS `ST_Contains` geofence jobs |

## Security

- bcrypt password hashes
- Role checks via `require_roles()` dependency
- Depot scoping via `depot_filter_depot_id()` for managers/drivers
