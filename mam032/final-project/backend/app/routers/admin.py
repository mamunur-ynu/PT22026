from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Ticket, TicketStatus, User, UserRole
from ..schemas import StatsOut
from ..security import require_admin, require_staff

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/stats", response_model=StatsOut)
def stats(db: Session = Depends(get_db), _: User = Depends(require_staff)):
    total = db.query(func.count(Ticket.id)).scalar() or 0

    def count_status(value: str) -> int:
        return (
            db.query(func.count(Ticket.id)).filter(Ticket.status == value).scalar() or 0
        )

    urgent = (
        db.query(func.count(Ticket.id)).filter(Ticket.priority == "urgent").scalar() or 0
    )
    users = db.query(func.count(User.id)).scalar() or 0

    by_category = {
        row[0] or "Uncategorized": row[1]
        for row in db.query(Ticket.main_category, func.count(Ticket.id))
        .group_by(Ticket.main_category)
        .all()
    }
    by_priority = {
        row[0] or "medium": row[1]
        for row in db.query(Ticket.priority, func.count(Ticket.id))
        .group_by(Ticket.priority)
        .all()
    }

    resolved_rows = (
        db.query(Ticket.created_at, Ticket.resolved_at)
        .filter(Ticket.resolved_at.isnot(None))
        .all()
    )
    durations = [
        (resolved - created).total_seconds() / 3600
        for created, resolved in resolved_rows
        if created and resolved
    ]
    avg_hours = round(sum(durations) / len(durations), 1) if durations else None

    return StatsOut(
        total=total,
        open=count_status(TicketStatus.open.value),
        in_progress=count_status(TicketStatus.in_progress.value),
        resolved=count_status(TicketStatus.resolved.value),
        urgent=urgent,
        users=users,
        by_category=by_category,
        by_priority=by_priority,
        avg_resolution_hours=avg_hours,
    )


@router.get("/users")
def list_users(db: Session = Depends(get_db), _: User = Depends(require_admin)):
    rows = (
        db.query(User, func.count(Ticket.id))
        .outerjoin(Ticket, Ticket.user_id == User.id)
        .group_by(User.id)
        .order_by(User.created_at.desc())
        .all()
    )
    return [
        {
            "id": user.id,
            "full_name": user.full_name,
            "email": user.email,
            "role": user.role,
            "reports": count,
            "created_at": user.created_at,
        }
        for user, count in rows
    ]


VALID_ROLES = {role.value for role in UserRole}


class RoleIn(BaseModel):
    role: str


@router.patch("/users/{user_id}/role")
def set_user_role(
    user_id: int,
    payload: RoleIn,
    db: Session = Depends(get_db),
    current: User = Depends(require_admin),
):
    """Admin-only role change: registration always creates students, so this is
    the only in-app way to create a staff account."""
    role = (payload.role or "").strip().lower()
    if role not in VALID_ROLES:
        raise HTTPException(status_code=422, detail=f"role must be one of {sorted(VALID_ROLES)}")

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    if user.id == current.id:
        raise HTTPException(status_code=409, detail="You cannot change your own role")

    if user.role == UserRole.admin.value and role != UserRole.admin.value:
        remaining = (
            db.query(func.count(User.id))
            .filter(User.role == UserRole.admin.value, User.id != user.id)
            .scalar()
            or 0
        )
        if remaining == 0:
            raise HTTPException(status_code=409, detail="At least one admin must remain")

    user.role = role
    db.commit()
    db.refresh(user)

    reports = db.query(func.count(Ticket.id)).filter(Ticket.user_id == user.id).scalar() or 0
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "reports": reports,
        "created_at": user.created_at,
    }
