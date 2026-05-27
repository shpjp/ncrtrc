# Demo script

## Before presenting

```bash
docker compose down -v   # optional fresh DB
docker compose up --build
# optional: docker compose --profile live up
```

## Flow (~10 min)

1. **Startup** - Show terminal: migrations + `Seed complete`.
2. **Admin** (`admin` / `password`) - **Routes** - create route with 2+ stops; **Notices** - create notice, view read receipts.
3. **Manager** (`manager_noida`) - **Roster** - click cell, assign vehicle + route, **Publish duties** for tomorrow.
4. **Driver** (`driver1`) - Acknowledge duty, read notice, tap **PANIC**.
5. **Control** (`control`) - Live map (wait 5s) - Incidents - triage P1 - status workflow.
6. **History** - Pick a vehicle from map sidebar ID, yesterday's date.
7. **API** - http://localhost:8000/docs - JWT login + one endpoint.

## Talking points

- Seeded vehicles/users/routes; tick script fakes live AVLS.
- JWT + bcrypt; depot managers scoped to depot_id.
- Incident state machine with audit events in `incident_event`.
