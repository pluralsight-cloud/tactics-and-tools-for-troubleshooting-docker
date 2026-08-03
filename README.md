# Tools and Tactics for Troubleshooing Docker

A demo application for the "Tools and Tactics for Troubleshooting Docker" course on Pluralsight.

## Architecture

```
frontend (nginx, static page)
    | frontend-net
backend (Flask API)
    | backend-net
    +-- db (Postgres)
    +-- redis (cache + task queue)
    +-- worker (background task processor)
```

- **frontend** is only on `frontend-net` — it can reach `backend` by name,
  but nothing else
- **backend** bridges both networks — it's the only service that can reach
  everything
- **db**, **redis**, and **worker** are only on `backend-net`
- **worker** talks to both `db` and `redis` independently

## Build and Deploy Application

```bash
docker compose up --build
```

- Frontend: http://localhost:8080
- Backend API: http://localhost:5000 (e.g. http://localhost:5000/health)

## The Ops Console Frontend

### System Manifest

Four stamps show live status for **Console**, **API Gateway**, **Shipments
DB**, and **Job Queue**. Each turns teal ("Reachable") or red
("Unreachable") based on real requests the browser makes to the backend:

- API Gateway → `GET /health`
- Shipments DB → `GET /api/items`
- Job Queue → `GET /api/processed-tasks`

Click **Recheck manifest** to re-run all three checks on demand.

### Shipments

Backs onto Postgres via the backend's `/api/items` endpoint.

- **Log shipment** — type a name (or leave the placeholder) and click to
  `POST` a new row into the `items` table
- **Refresh list** — `GET`s the current contents of `items` and prints
  the raw JSON response below the buttons

### Quick Lookup Cache

Backs onto Redis via `/api/cache/<key>`.

- **Store** — takes the *lookup key* and *value* fields and `POST`s them
  to Redis with a 5-minute expiry
- **Fetch** — `GET`s whatever is currently stored under that key; if it's
  expired or was never set, the value comes back as `null`

### Background Jobs

Exercises the full async chain: frontend → backend → Redis (queue) →
`worker` container → Postgres.

- **Queue job** — `POST`s a job name to `/api/tasks`, which pushes it
  onto a Redis list; this returns immediately (HTTP 202) — it does *not*
  mean the job has been processed yet, only that it's been queued
- **View completed jobs** — `GET`s `/api/processed-tasks`, which reads
  from Postgres; the `worker` container is a separate process that pulls
  jobs off the Redis queue in the background and writes a row here once
  each one is done