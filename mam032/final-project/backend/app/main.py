import asyncio
import time
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text

from .config import settings
from .database import Base, SessionLocal, engine
from .models import Ticket, User, UserRole
from .routers import admin, auth, ml, notifications, tickets
from .security import hash_password


def _create_tables() -> bool:
    """Retry until Postgres answers. Previously `create_all` ran at import time
    and crashed the container on a cold start."""
    for attempt in range(1, 31):
        try:
            Base.metadata.create_all(bind=engine)
            print("[db] tables ready", flush=True)
            return True
        except Exception as exc:  # noqa: BLE001
            print(f"[db] create_all attempt {attempt} failed: {exc}", flush=True)
            time.sleep(2)
    return False


def _migrate_existing_tickets() -> None:
    """Upgrade the pre-login tickets table without changing existing ownership."""
    with engine.begin() as connection:
        columns = {c["name"] for c in inspect(connection).get_columns("tickets")}
        additions = {
            "user_id": "INTEGER REFERENCES users(id)",
            "eta_days": "INTEGER NOT NULL DEFAULT 3",
            "updated_at": "TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP",
            "resolved_at": "TIMESTAMP WITH TIME ZONE",
        }
        for name, definition in additions.items():
            if name not in columns:
                connection.execute(text(f"ALTER TABLE tickets ADD COLUMN {name} {definition}"))
        connection.execute(text("CREATE INDEX IF NOT EXISTS ix_tickets_user_id ON tickets (user_id)"))


def _seed_admin() -> None:
    if not settings.ADMIN_PASSWORD:
        return
    with SessionLocal.begin() as db:
        email = settings.ADMIN_EMAIL.lower().strip()
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            if existing.role != UserRole.admin.value:
                raise RuntimeError("Configured administrator email belongs to a non-admin account")
            return
        db.add(User(
            full_name=settings.ADMIN_NAME,
            email=email,
            password_hash=hash_password(settings.ADMIN_PASSWORD),
            role=UserRole.admin.value,
        ))


async def _sync_index() -> None:
    """Push every stored ticket to the ML service.

    This is the fix for "semantic search returns nothing": the ML index lives in
    memory, so a rebuild or restart left it empty while the database still had
    tickets. Now the backend rebuilds the index on every startup.
    """
    for attempt in range(1, 61):
        db = SessionLocal()
        try:
            rows = db.query(Ticket).order_by(Ticket.id).all()
            payload = {
                "tickets": [
                    {
                        "ticket_id": row.id,
                        "text": f"{row.title} {row.description}".strip(),
                        "campus": row.campus,
                        "apartment": row.apartment,
                        "building_no": row.building_no,
                    }
                    for row in rows
                ]
            }
        finally:
            db.close()

        try:
            async with httpx.AsyncClient(timeout=300.0) as client:
                res = await client.post(f"{settings.ML_SERVICE_URL}/reindex", json=payload)
                if res.status_code == 404:
                    # The current ML branch only supports individual index writes.
                    for ticket in payload["tickets"]:
                        indexed = await client.post(
                            f"{settings.ML_SERVICE_URL}/add-to-index", json=ticket
                        )
                        indexed.raise_for_status()
                else:
                    res.raise_for_status()
            print(f"[index-sync] synced {len(payload['tickets'])} tickets", flush=True)
            return
        except Exception as exc:  # noqa: BLE001
            print(f"[index-sync] attempt {attempt} failed: {exc}", flush=True)
            await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if await asyncio.to_thread(_create_tables):
        await asyncio.to_thread(_migrate_existing_tickets)
        await asyncio.to_thread(_seed_admin)
    else:
        raise RuntimeError("Cannot initialize database. Check DATABASE_URL.")

    sync_task = asyncio.create_task(_sync_index())
    try:
        yield
    finally:
        sync_task.cancel()
        await asyncio.gather(sync_task, return_exceptions=True)


app = FastAPI(title="FixMyCampus Backend", version="2.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(tickets.router)
app.include_router(notifications.router)
app.include_router(admin.router)
app.include_router(ml.router)


@app.get("/")
def root():
    return {"message": "FixMyCampus API running"}


@app.get("/health")
async def health():
    ml_status = "unreachable"
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            res = await client.get(f"{settings.ML_SERVICE_URL}/health")
            res.raise_for_status()
            ml_status = res.json().get("status", "unknown")
    except Exception:  # noqa: BLE001
        pass
    return {"status": "ok", "ml_service": ml_status}
