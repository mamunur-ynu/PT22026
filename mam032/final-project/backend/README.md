# FixMyCampus Backend

FastAPI service for campus repair reports (tickets). It stores users, tickets, ticket events and notifications in PostgreSQL, and calls the ML service to categorise and search reports.

## Stack

FastAPI, SQLAlchemy, PostgreSQL, Pydantic, httpx, JWT login with role-based access (student, staff, admin).

## Folder layout

| Path | Purpose |
| --- | --- |
| app/main.py | App setup, CORS and the /health check |
| app/config.py | Settings read from environment variables |
| app/database.py | Database engine and session |
| app/models.py | Tables: users, tickets, ticket_events, notifications |
| app/schemas.py | Request and response models |
| app/security.py | Password hashing, JWT and role checks |
| app/routers/ | auth, tickets, notifications, admin and ml routes |
| Dockerfile | Container image for the API |
| requirements.txt | Python dependencies |
| .env.example | Example environment settings |

## API routes

| Group | Routes |
| --- | --- |
| Auth (/auth) | POST /register, POST /login, GET /me |
| Tickets (/tickets) | POST /, GET /, GET /search, GET /search-duplicates, GET /{ticket_id}, PATCH /{ticket_id}/status |
| Notifications (/notifications) | GET /, GET /unread-count, POST /{notification_id}/read, POST /read-all |
| Admin (/admin) | GET /stats, GET /users |
| ML (/ml) | POST /find-duplicates |
| Health | GET /health |

Interactive API docs are available at /docs while the service is running.

## Running

From the repository root, start every service with:

docker compose up --build

Copy .env.example to .env next to docker-compose.yml to set private values.

## Settings

DATABASE_URL, ML_SERVICE_URL, CORS_ORIGINS, SECRET_KEY, TOKEN_EXPIRE_MINUTES, ADMIN_EMAIL, ADMIN_NAME and ADMIN_PASSWORD. See .env.example for details.
