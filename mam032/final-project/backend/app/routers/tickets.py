from datetime import datetime, timedelta, timezone

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query, status as http_status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..models import Notification, Ticket, TicketEvent, TicketStatus, User, UserRole
from ..schemas import (
    TicketCreate,
    TicketDetailOut,
    TicketOut,
    TicketSearchResponse,
    TicketStatusUpdate,
)
from ..security import can_manage, get_current_user

router = APIRouter(prefix="/tickets", tags=["tickets"])

# Expected resolution window by AI priority.
ETA_BY_PRIORITY = {"urgent": 1, "high": 2, "medium": 3, "low": 5}


def _ml_timeout(seconds: float) -> httpx.Timeout:
    return httpx.Timeout(seconds, connect=5.0)


def _ticket_text(title: str, description: str) -> str:
    return f"{title} {description}".strip()


def _ticket_dict(ticket: Ticket, similarity: float | None = None) -> dict:
    owner = ticket.owner
    return {
        "id": ticket.id,
        "title": ticket.title,
        "description": ticket.description,
        "campus": ticket.campus,
        "area_type": ticket.area_type,
        "apartment": ticket.apartment,
        "building_no": ticket.building_no,
        "room": ticket.room,
        "main_category": ticket.main_category,
        "sub_category": ticket.sub_category,
        "priority": ticket.priority,
        "summary": ticket.summary,
        "status": ticket.status,
        "eta_days": ticket.eta_days,
        "user_id": ticket.user_id,
        "reporter_name": owner.full_name if owner else None,
        "reporter_email": owner.email if owner else None,
        "similarity": similarity,
        "created_at": ticket.created_at,
        "updated_at": ticket.updated_at,
        "resolved_at": ticket.resolved_at,
    }


def _visible(db: Session, user: User):
    """Admins and staff see everything, students only see their own reports."""
    query = db.query(Ticket)
    if not can_manage(user):
        query = query.filter(Ticket.user_id == user.id)
    return query


def _add_event(db: Session, ticket_id: int, status_value: str, note: str, author: str):
    db.add(
        TicketEvent(
            ticket_id=ticket_id,
            status=status_value,
            note=note,
            author=author,
        )
    )


def _notify_managers(
    db: Session,
    ticket: Ticket,
    title: str,
    body: str,
    actor_id: int | None = None,
):
    """Notify every staff/admin account.

    Notifications used to be written only for the reporter, so the queue owner
    (staff or admin) never learned that a new report had arrived: the student got
    a receipt and the administrator's bell stayed empty.
    """
    managers = (
        db.query(User)
        .filter(User.role.in_([UserRole.staff.value, UserRole.admin.value]))
        .all()
    )
    for manager in managers:
        if actor_id is not None and manager.id == actor_id:
            continue
        db.add(
            Notification(
                user_id=manager.id,
                ticket_id=ticket.id,
                title=title,
                body=body,
            )
        )



# --------------------------------------------------------------------------- #
# create
# --------------------------------------------------------------------------- #
@router.post("", response_model=TicketOut, status_code=http_status.HTTP_201_CREATED)
async def create_ticket(
    ticket: TicketCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    main_cat, sub_cat, pred_priority, summary_text = "Uncategorized", "-", "medium", ""

    # Step 1: AI categorisation / priority / summary
    try:
        async with httpx.AsyncClient(timeout=_ml_timeout(90.0)) as client:
            ml_res = await client.post(
                f"{settings.ML_SERVICE_URL}/predict-category",
                json={"text": _ticket_text(ticket.title, ticket.description)},
            )
            ml_res.raise_for_status()
            ml_data = ml_res.json()
            main_cat = ml_data.get("main_category") or "Uncategorized"
            sub_cat = ml_data.get("sub_category") or "-"
            pred_priority = ml_data.get("suggested_priority") or "medium"
            summary_text = ml_data.get("summary") or ""
    except Exception as e:  # noqa: BLE001
        print("[ml] predict-category failed:", repr(e), flush=True)

    eta_days = ETA_BY_PRIORITY.get(pred_priority, 3)

    # Step 2: persist
    new_ticket = Ticket(
        title=ticket.title.strip(),
        description=ticket.description.strip(),
        campus=ticket.campus,
        area_type=ticket.area_type,
        apartment=ticket.apartment,
        building_no=ticket.building_no,
        room=ticket.room,
        main_category=main_cat,
        sub_category=sub_cat,
        priority=pred_priority,
        summary=summary_text,
        user_id=user.id,
        eta_days=eta_days,
    )
    db.add(new_ticket)
    db.commit()
    db.refresh(new_ticket)

    # Step 3: timeline entry + confirmation message for the reporter
    _add_event(
        db,
        new_ticket.id,
        TicketStatus.open.value,
        f"Report created by {user.full_name}",
        user.full_name,
    )
    due = datetime.now(timezone.utc) + timedelta(days=eta_days)
    db.add(
        Notification(
            user_id=user.id,
            ticket_id=new_ticket.id,
            title=f"Report #{new_ticket.id} received ✅",
            body=(
                f'We received "{new_ticket.title}". It was classified as '
                f"{main_cat} / {sub_cat} with {pred_priority} priority. "
                f"Most {main_cat.lower()} issues are fixed within {eta_days} "
                f"working day{'s' if eta_days > 1 else ''} — expected by "
                f"{due:%d %b %Y}. We will message you as soon as the status changes."
            ),
        )
    )
    _notify_managers(
        db,
        new_ticket,
        title=f"New report #{new_ticket.id}: {new_ticket.title}",
        body=(
            f"{user.full_name} reported it in {new_ticket.apartment or '-'} "
            f"building {new_ticket.building_no or '-'} room {new_ticket.room}. "
            f"Classified {main_cat} / {sub_cat}, {pred_priority} priority, "
            f"ETA {eta_days} working day{'s' if eta_days > 1 else ''}."
        ),
        actor_id=user.id,
    )
    db.commit()
    db.refresh(new_ticket)

    # Step 4: index for semantic search / duplicate detection
    try:
        async with httpx.AsyncClient(timeout=_ml_timeout(30.0)) as client:
            await client.post(
                f"{settings.ML_SERVICE_URL}/add-to-index",
                json={
                    "text": _ticket_text(ticket.title, ticket.description),
                    "campus": ticket.campus,
                    "apartment": ticket.apartment,
                    "building_no": ticket.building_no,
                    "ticket_id": new_ticket.id,
                },
            )
    except Exception as e:  # noqa: BLE001
        print("[ml] add-to-index failed:", repr(e), flush=True)

    return _ticket_dict(new_ticket)


# --------------------------------------------------------------------------- #
# list / search
# --------------------------------------------------------------------------- #
@router.get("", response_model=list[TicketOut])
async def list_tickets(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    status_filter: str | None = Query(default=None, alias="status"),
    priority: str | None = Query(default=None),
    category: str | None = Query(default=None),
    campus: str | None = Query(default=None),
    limit: int = Query(default=200, ge=1, le=1000),
):
    query = _visible(db, user)

    if status_filter:
        query = query.filter(Ticket.status == status_filter)
    if priority:
        query = query.filter(Ticket.priority == priority)
    if category:
        query = query.filter(Ticket.main_category == category)
    if campus:
        query = query.filter(Ticket.campus == campus)

    tickets = query.order_by(Ticket.created_at.desc()).limit(limit).all()
    return [_ticket_dict(t) for t in tickets]


@router.get("/search", response_model=TicketSearchResponse)
async def search_tickets(
    q: str = Query(..., min_length=1),
    mode: str = Query(default="semantic", pattern="^(semantic|keyword)$"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """`mode=semantic` asks the ML service for embedding based matches.
    `mode=keyword` does a plain ILIKE search in Postgres.
    Students always search inside their own reports only."""
    query_text = q.strip()
    if not query_text:
        return TicketSearchResponse(mode=mode, count=0, items=[])

    if mode == "keyword":
        return _keyword_search(db, user, query_text, limit)

    try:
        async with httpx.AsyncClient(timeout=_ml_timeout(60.0)) as client:
            ml_res = await client.post(
                f"{settings.ML_SERVICE_URL}/find-similar",
                json={"query": query_text, "top_k": limit},
            )
            ml_res.raise_for_status()
            results = ml_res.json().get("results", [])
    except Exception as e:  # noqa: BLE001
        print("[ml] find-similar failed, using keyword search:", repr(e), flush=True)
        return _keyword_search(db, user, query_text, limit)

    if not results:
        return _keyword_search(db, user, query_text, limit)

    ids = [item["ticket_id"] for item in results]
    scores = {item["ticket_id"]: item["similarity"] for item in results}

    tickets = _visible(db, user).filter(Ticket.id.in_(ids)).all()
    by_id = {t.id: t for t in tickets}

    items = []
    for ticket_id in ids:  # keep similarity order
        ticket = by_id.get(ticket_id)
        if ticket is None:  # deleted, or belongs to somebody else
            continue
        items.append(_ticket_dict(ticket, scores.get(ticket_id)))

    return TicketSearchResponse(mode="semantic", count=len(items), items=items)


def _keyword_search(db: Session, user: User, query: str, limit: int) -> TicketSearchResponse:
    like = f"%{query}%"
    rows = (
        _visible(db, user)
        .filter(
            or_(
                Ticket.title.ilike(like),
                Ticket.description.ilike(like),
                Ticket.summary.ilike(like),
                Ticket.main_category.ilike(like),
                Ticket.sub_category.ilike(like),
                Ticket.room.ilike(like),
            )
        )
        .order_by(Ticket.created_at.desc())
        .limit(limit)
        .all()
    )
    return TicketSearchResponse(
        mode="keyword", count=len(rows), items=[_ticket_dict(t) for t in rows]
    )


# --------------------------------------------------------------------------- #
# duplicate check before submitting
# --------------------------------------------------------------------------- #
@router.get("/search-duplicates")
async def search_duplicates(
    text: str = Query(..., min_length=3),
    campus: str | None = Query(default=None),
    apartment: str | None = Query(default=None),
    building_no: int | None = Query(default=None),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    try:
        async with httpx.AsyncClient(timeout=_ml_timeout(30.0)) as client:
            res = await client.post(
                f"{settings.ML_SERVICE_URL}/find-duplicates",
                json={
                    "text": text,
                    "campus": campus,
                    "apartment": apartment,
                    "building_no": building_no,
                },
            )
            res.raise_for_status()
            # The ML service returns {"duplicates": [...]}. The previous code
            # iterated over the dict itself, which raised a TypeError and was
            # silently swallowed into an empty result.
            duplicate_list = res.json().get("duplicates", [])
    except Exception as e:  # noqa: BLE001
        print("[ml] find-duplicates failed, fallback empty:", repr(e), flush=True)
        return {"duplicates": [], "count": 0, "anonymous": False}

    if not duplicate_list:
        return {"duplicates": [], "count": 0, "anonymous": False}

    # Students may not read other people's reports, so they only learn that
    # something similar already exists.
    if not can_manage(user):
        return {"duplicates": [], "count": len(duplicate_list), "anonymous": True}

    scores = {item["ticket_id"]: item["similarity"] for item in duplicate_list}
    tickets = db.query(Ticket).filter(Ticket.id.in_(list(scores.keys()))).all()

    duplicates = [_ticket_dict(ticket, scores.get(ticket.id)) for ticket in tickets]
    duplicates.sort(key=lambda item: item["similarity"] or 0, reverse=True)
    return {"duplicates": duplicates, "count": len(duplicates), "anonymous": False}


# --------------------------------------------------------------------------- #
# detail
# --------------------------------------------------------------------------- #
@router.get("/{ticket_id}", response_model=TicketDetailOut)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    ticket = _visible(db, user).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(status_code=404, detail="Report not found")

    events = (
        db.query(TicketEvent)
        .filter(TicketEvent.ticket_id == ticket.id)
        .order_by(TicketEvent.created_at.asc())
        .all()
    )
    data = _ticket_dict(ticket)
    data["events"] = [
        {
            "id": e.id,
            "status": e.status,
            "note": e.note,
            "author": e.author,
            "created_at": e.created_at,
        }
        for e in events
    ]
    return data


# --------------------------------------------------------------------------- #
# status update (admin / maintenance staff)
# --------------------------------------------------------------------------- #
@router.patch("/{ticket_id}/status", response_model=TicketOut)
def update_status(
    ticket_id: int,
    payload: TicketStatusUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not can_manage(user):
        raise HTTPException(status_code=403, detail="Only admins can update reports")

    ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
    if ticket is None:
        raise HTTPException(status_code=404, detail="Report not found")

    new_status = payload.status.value if hasattr(payload.status, "value") else payload.status
    ticket.status = payload.status
    if new_status == TicketStatus.resolved.value:
        ticket.resolved_at = datetime.now(timezone.utc)
    if payload.eta_days is not None:
        ticket.eta_days = payload.eta_days

    labels = {
        TicketStatus.open.value: "reopened",
        TicketStatus.in_progress.value: "in progress",
        TicketStatus.resolved.value: "resolved",
    }
    _add_event(
        db,
        ticket.id,
        new_status,
        payload.note.strip() or f"Status changed to {labels.get(new_status, new_status)}",
        user.full_name,
    )

    if ticket.user_id:
        body = f'Your report "{ticket.title}" is now {labels.get(new_status, new_status)}.'
        if payload.note.strip():
            body += f' Note from maintenance: "{payload.note.strip()}".'
        if new_status == TicketStatus.resolved.value:
            body += " Thanks for helping keep the campus in good shape!"
        db.add(
            Notification(
                user_id=ticket.user_id,
                ticket_id=ticket.id,
                title=f"Report #{ticket.id} update",
                body=body,
            )
        )

    _notify_managers(
        db,
        ticket,
        title=f"Report #{ticket.id} is {labels.get(new_status, new_status)}",
        body=(
            f"{user.full_name} changed it in {ticket.apartment or '-'} "
            f"building {ticket.building_no or '-'} room {ticket.room}."
            + (f' Note: "{payload.note.strip()}".' if payload.note.strip() else "")
        ),
        actor_id=user.id,
    )

    db.commit()
    db.refresh(ticket)
    return _ticket_dict(ticket)
