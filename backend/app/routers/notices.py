from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.deps import get_current_user, require_roles
from app.database import get_db
from app.models.notice import Notice, NoticeRead
from app.models.user import User
from app.schemas.common import NoticeCreate, NoticeOut

router = APIRouter(prefix="/notices", tags=["notices"])


def _audience_matches(notice: Notice, user: User) -> bool:
    aud = notice.audience_json or {}
    t = aud.get("type", "all")
    if t == "all":
        return True
    if t == "depot" and user.depot_id == aud.get("depot_id"):
        return True
    if t == "role" and user.role == aud.get("role"):
        return True
    return False


@router.get("", response_model=list[NoticeOut])
def list_notices(
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
    unread_only: bool = False,
) -> list[Notice]:
    now = datetime.now(timezone.utc)
    notices = db.query(Notice).filter(Notice.publish_at <= now).order_by(Notice.publish_at.desc()).all()
    if user.role != "admin":
        notices = [n for n in notices if _audience_matches(n, user)]
    if unread_only:
        read_ids = {
            r.notice_id
            for r in db.query(NoticeRead).filter(NoticeRead.user_id == user.id).all()
        }
        notices = [n for n in notices if n.id not in read_ids]
    return notices


@router.post("", response_model=NoticeOut)
def create_notice(
    body: NoticeCreate,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles("admin"))],
) -> Notice:
    notice = Notice(
        title=body.title,
        body=body.body,
        audience_json=body.audience,
        publish_at=body.publish_at or datetime.now(timezone.utc),
        created_by=user.id,
    )
    db.add(notice)
    db.commit()
    db.refresh(notice)
    return notice


@router.post("/{notice_id}/read")
def mark_read(
    notice_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(get_current_user)],
) -> dict[str, str]:
    notice = db.get(Notice, notice_id)
    if not notice:
        raise HTTPException(status_code=404, detail="Notice not found")
    existing = (
        db.query(NoticeRead)
        .filter(NoticeRead.notice_id == notice_id, NoticeRead.user_id == user.id)
        .first()
    )
    if not existing:
        db.add(NoticeRead(notice_id=notice_id, user_id=user.id, read_at=datetime.now(timezone.utc)))
        db.commit()
    return {"status": "read"}


@router.get("/{notice_id}/receipts")
def read_receipts(
    notice_id: int,
    db: Annotated[Session, Depends(get_db)],
    user: Annotated[User, Depends(require_roles("admin"))],
) -> list[dict]:
    reads = (
        db.query(NoticeRead, User)
        .join(User, User.id == NoticeRead.user_id)
        .filter(NoticeRead.notice_id == notice_id)
        .all()
    )
    return [
        {
            "user_id": r.user_id,
            "username": u.username,
            "full_name": u.full_name,
            "read_at": r.read_at.isoformat(),
        }
        for r, u in reads
    ]
