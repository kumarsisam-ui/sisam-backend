# app/routers/search.py

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.auth import get_current_user

router = APIRouter(tags=["search"])


@router.get("/search")
def search_all(
    q: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """
    Simple search that returns matching users.

    Frontend expects a list of items with at least:
      - username
      - full_name (optional)
    """
    like = f"%{q}%"
    users = (
        db.query(User)
        .filter(User.username.ilike(like))
        .order_by(User.username.asc())
        .limit(20)
        .all()
    )

    return [
        {
            "id": u.id,
            "username": u.username,
            "full_name": u.full_name,
        }
        for u in users
    ]
