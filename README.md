# Scalable REST API with JWT, RBAC, and Tasks CRUD — Django Edition

This repository is a miniature production-minded full-stack demo: Django serves both the REST API (`/api/v1/*`) and a simple browser UI (templates + vanilla JS calling the JSON endpoints). PostgreSQL persists users and tasks, Redis optionally caches listing responses for 60 seconds, and Swagger exposes interactive documentation without leaving the codebase.

### Tech stack

- **Languages**: Python 3.11+, JavaScript (browser only)
- **Web framework**: Django 5.x with **Django REST Framework**
- **Auth**: **SimpleJWT** (HTTP-only Bearer token, HS256 signing, 7-day access lifetime)
- **Password hashing**: bcrypt via Django’s **`BCryptSHA256PasswordHasher`**
- **Database**: PostgreSQL (SQLite fallback used when `DATABASE_URL` is unset)
- **Cache**: `django-redis` when `REDIS_URL` is set; falls back to in-memory caching otherwise
- **HTTP server (Docker)**: Gunicorn
- **API docs**: `drf-spectacular` (Swagger UI)
- **Static assets**: Whitenoise
- **CORS**: `django-cors-headers` (wildcard in dev/demo mode)

---

### Prerequisites

- Python **3.11+** recommended (the project installs cleanly on Django 5 / Python 3.14 CI images as well)
- **PostgreSQL 15** (recommended) or SQLite for local tinkering
- **Redis** (optional, enables list caching extras)
- Pip / virtualenv tooling

Copy environment variables:

```bash
cp .env.example .env
```

Recommended `.env` keys:

| Variable | Purpose |
| --- | --- |
| `DATABASE_URL` | `postgresql://USER:PASSWORD@HOST:5432/backend_role` (omit both this and `POSTGRES_HOST` for SQLite fallback) |
| `POSTGRES_HOST` … `POSTGRES_DB` | Optional discrete vars; used to build a URL when `DATABASE_URL` is empty |
| `DATABASE_SSL_REQUIRE` | Set to `1` for managed Postgres that requires TLS |
| `DJANGO_SECRET_KEY` | Django’s secret key |
| `JWT_SECRET` | HS256 signing key for JWTs (defaults to `DJANGO_SECRET_KEY` when blank) |
| `REDIS_URL` | Enable Redis-backed cache (`redis://localhost:6379`) |
| `DEBUG` | `1` for local debugging, `0` in hardened deployments |
| `PORT` | Dev/prod listener (Docker uses `3000`) |

Install dependencies:

```bash
pip install -r requirements.txt
```

Ensure the database exists (one-time, adjust user/host as needed):

```bash
# macOS / Linux (psql on PATH)
psql -U postgres -c "CREATE DATABASE backend_role;"

# or: createdb -U postgres backend_role
```

Apply schema with migrations (authoritative source of truth — `schema.sql` is reference-only):

```bash
python manage.py migrate
python manage.py createsuperuser    # optional, for Django admin (/admin/)
```

Promote someone to RBAC admin from the Django shell (`python manage.py shell`):

```python
from apps.accounts.models import User
User.objects.filter(email="you@example.com").update(role=User.Role.ADMIN)
```

Run the dev server (uses `manage.py`, honors `DATABASE_URL`/`.env`, serves templates + REST):

```bash
python manage.py runserver 0.0.0.0:${PORT:-8000}
```

Static files collected automatically in Docker via `collectstatic`; locally run `collectstatic` if you deploy behind pure Gunicorn + Whitenoise.

---

### Docker

```bash
docker compose up --build
```

- API + UI: `http://localhost:3000`
- Postgres: exposed on host `5432`
- Redis: exposed on host `6379`

The container entrypoint applies migrations before spawning Gunicorn.

---

### API surface (`/api/v1`)

Swagger UI lives at **`/api-docs/`**. Raw OpenAPI schema exports from **`/api-docs/schema/`**. The committed `postman_collection.json` mirrors the endpoints for Postman runners.

| Method | Path | Auth | Description |
| --- | --- | --- | --- |
| `GET` | `/api/v1/health` | No | `{ "status": "ok" }` |
| `POST` | `/api/v1/auth/register` | No | Creates `user` role account |
| `POST` | `/api/v1/auth/login` | No | Returns JWT + sanitized user envelope |
| `GET` | `/api/v1/auth/me` | JWT | Mirrors stored profile fields |
| `GET` | `/api/v1/tasks` | JWT | Owners see themselves; admins see every task (+ nested owner block) |
| `POST` | `/api/v1/tasks` | JWT | Creates pending task scoped to JWT subject |
| `GET` / `PUT` / `DELETE` | `/api/v1/tasks/<int:id>` | JWT | Ownership enforced; admins bypass ownership checks |

Error bodies follow `{ "error": "<message>", "details": "<optional flattened fields>" }` and never expose stack traces in production configs.

Redis caching clears automatically on create/update/delete to keep coherence with mutations.

---

### Frontend

Django renders `templates/*.html`; client-side helpers live under `static/js`. Flow:

1. `/register` → POST `/api/v1/auth/register` → redirects to `/login`
2. `/login` stores JWT (`localStorage['jwt']`) → `/dashboard`
3. `/dashboard` loads `/api/v1/auth/me`, lists `/api/v1/tasks`, supports create/update/delete with toast-style messaging

Logout clears storage and redirects to `/login`.

---

### ERD (logical)

Users own many tasks (`ON DELETE CASCADE`).

```mermaid
erDiagram
  USER ||--o{ TASK : owns
  USER {
    bigint id PK
    varchar email UK
    varchar name
    varchar password_hash "bcrypt hashed"
    varchar role "user/admin"
    timestamptz created_at
  }
  TASK {
    bigint id PK
    varchar title
    text description
    varchar status "pending/done"
    bigint user_id FK
    timestamptz created_at
    timestamptz updated_at
  }
```

---

### Scalability sketch

Traffic growth starts with **horizontal scaling**: run multiple identically configured Gunicorn workers or containers behind a layer-7 **load balancer** so stateless Django processes share one PostgreSQL primary. JWT-based auth avoids sticky sessions, while **Redis** (already wired here for response caching) expands toward rate limiting counters, JWKS rotation metadata, Celery queues, or even session hints if future browser flows need cookies. Reads that begin to saturate Postgres can offload reporting-style queries onto **streaming replicas**. The split between `accounts` vs `tasks` apps keeps domain boundaries tidy so you can carve them into discrete deployables (classic **strangler-pattern microservices**) when operational complexity warrants it. Eventually, heavyweight background work (email digests, exports, SLA monitors) shifts into **brokered workloads** powered by RabbitMQ or Redis Streams so synchronous API pods stay skinny.
