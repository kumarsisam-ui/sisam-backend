# app/routers/notifications.py

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import List

from app import models, schemas
from app.database import get_db
from app.auth import get_current_user

router = APIRouter(prefix="/notifications", tags=["notifications"])


def notif_to_schema(n: models.Notification) -> schemas.NotificationOut:
  return schemas.NotificationOut(
      id=n.id,
      type=n.type,
      message=n.message,
      is_read=n.is_read,
      created_at=n.created_at,
      post_id=n.post_id,
      actor=n.actor,
  )


@router.get("/", response_model=List[schemas.NotificationOut])
def list_notifications(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    notifs = (
        db.query(models.Notification)
        .filter(models.Notification.user_id == current_user.id)
        .order_by(models.Notification.created_at.desc())
        .all()
    )

    # pre-load actor relationship
    for n in notifs:
        _ = n.actor

    return [notif_to_schema(n) for n in notifs]


@router.post("/mark_read")
def mark_all_read(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    (
        db.query(models.Notification)
        .filter(
            models.Notification.user_id == current_user.id,
            models.Notification.is_read == False,
        )
        .update({models.Notification.is_read: True}, synchronize_session=False)
    )
    db.commit()
    return {"status": "ok"}
