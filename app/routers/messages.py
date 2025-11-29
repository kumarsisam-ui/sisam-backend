# app/routers/messages.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

from app.database import get_db
from app import models, crud
from app.auth import get_current_user


router = APIRouter(prefix="/messages", tags=["messages"])


# ---------- Schemas (local to this router) ----------

class MessageCreate(BaseModel):
    text: str


class SimpleUser(BaseModel):
    id: int
    username: str
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class MessageOut(BaseModel):
    id: int
    text: str
    created_at: datetime
    sender: SimpleUser
    receiver: SimpleUser

    class Config:
        from_attributes = False  # we build dicts manually


class ConversationOut(BaseModel):
    user: SimpleUser
    last_message: Optional[MessageOut] = None

    class Config:
        from_attributes = False  # also built manually


# ---------- Helpers ----------

def serialize_user(user: models.User) -> SimpleUser:
    return SimpleUser(
        id=user.id,
        username=user.username,
        full_name=user.full_name,
        avatar_url=user.avatar_url,
    )


def serialize_message(msg: models.Message) -> MessageOut:
    return MessageOut(
        id=msg.id,
        text=msg.text,
        created_at=msg.created_at,
        sender=serialize_user(msg.sender),
        receiver=serialize_user(msg.receiver),
    )


# ---------- Endpoints ----------

@router.get("/with/{username}", response_model=List[MessageOut])
def get_messages_with_user(
    username: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """All messages between the logged-in user and `username`."""
    other = db.query(models.User).filter(models.User.username == username).first()
    if not other:
        raise HTTPException(status_code=404, detail="User not found")

    msgs = crud.get_messages_with(db, current_user.id, other.id)
    return [serialize_message(m) for m in msgs]


@router.post("/with/{username}", response_model=MessageOut)
def send_message(
    username: str,
    payload: MessageCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """Send a message to `username`."""
    if not payload.text.strip():
        raise HTTPException(status_code=400, detail="Message text is empty")

    other = db.query(models.User).filter(models.User.username == username).first()
    if not other:
        raise HTTPException(status_code=404, detail="User not found")

    msg = crud.send_message_to(db, current_user.id, other.id, payload.text.strip())
    return serialize_message(msg)


@router.get("/conversations", response_model=List[ConversationOut])
def get_conversations_for_user(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    """
    List of people the current user has chatted with,
    plus their last message.
    """
    others = crud.get_conversations(db, current_user.id)
    conversations: List[ConversationOut] = []

    for other in others:
        msgs = crud.get_messages_with(db, current_user.id, other.id)
        last_msg = msgs[-1] if msgs else None
        conversations.append(
            ConversationOut(
                user=serialize_user(other),
                last_message=serialize_message(last_msg) if last_msg else None,
            )
        )

    return conversations
