## Troubleshooting

### `npm install` at repo root fails (ENOENT)

`package.json` is in **`frontend/`**, not the project root:

```bash
cd frontend
npm install
```

### Frontend Docker build: `ERR_SSL_CIPHER_OPERATION_FAILED`

This is an npm/OpenSSL glitch **inside the Docker build**, often on Mac + Docker Desktop. The compose file installs deps **when the container starts**, not at image build time.

1. Rebuild and start:
   ```bash
   docker compose build --no-cache frontend
   docker compose up
   ```
2. Watch frontend logs — first start takes ~30s while `npm install` runs:
   ```bash
   docker compose logs -f frontend
   ```
3. If SSL still fails **inside the running container**, install on the host and use the fallback below.

### Fallback: run frontend on the host (no Docker for UI)

```bash
# terminal 1 — DB + API only
docker compose up db api

# terminal 2 — frontend locally
cd frontend
npm install
VITE_API_URL=http://localhost:8000 npm run dev
```

Open http://localhost:5173

### API build slow / huge context

Ensure `backend/.dockerignore` excludes `.venv` folders. If you created a venv locally, delete it or keep it ignored:

```bash
rm -rf backend/.venv backend/.venv312
```

### Reset everything

```bash
docker compose down -v
docker compose up --build
```

 `-v` wipes the DB volume — seed runs again on next start.

### Verify each layer

| Step | Command | Expected |
|------|---------|----------|
| DB | `docker compose ps db` | healthy |
| API | `curl http://localhost:8000/health` | `{"status":"ok"}` |
| API docs | open http://localhost:8000/docs | Swagger UI |
| Login | POST `/auth/login` with `admin` / `password` | JWT token |
| Frontend | http://localhost:5173 | login page |
