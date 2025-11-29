# app/routers/users.py

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app import models, crud
from app.auth import hash_password, create_access_token, get_current_user

router = APIRouter(prefix="/users", tags=["Users"])


# ---------------- SCHEMAS ---------------- #

class UserCreate(BaseModel):
    username: str
    password: str
    full_name: str | None = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserProfile(BaseModel):
    username: str
    full_name: str | None = None
    followers_count: int
    following_count: int
    is_following: bool
    posts: list[dict]


class UserUpdate(BaseModel):
    full_name: str | None = None


# ---------------- INTERNAL HELPERS ---------------- #

def _build_profile(
    db: Session,
    user: models.User,
    current_user: models.User,
) -> UserProfile:
    """Builds the profile object expected by the frontend."""
    # followers = people who follow THIS user
    followers_count = (
        db.query(models.Follow)
        .filter(models.Follow.followed_id == user.id)
        .count()
    )

    # following = people THIS user follows
    following_count = (
        db.query(models.Follow)
        .filter(models.Follow.follower_id == user.id)
        .count()
    )

    # is current_user following this user?
    is_following = bool(
        db.query(models.Follow)
        .filter(
            models.Follow.follower_id == current_user.id,
            models.Follow.followed_id == user.id,
        )
        .first()
    )

    posts_q = (
        db.query(models.Post)
        .filter(models.Post.user_id == user.id)
        .order_by(models.Post.created_at.desc())
        .all()
    )

    posts = [
        {
            "id": p.id,
            "caption": p.caption or "",
            "media_url": p.media_url,
            "created_at": p.created_at,
            "user": {
                "id": user.id,
                "username": user.username,
                "full_name": user.full_name,
            },
        }
        for p in posts_q
    ]

    return UserProfile(
        username=user.username,
        full_name=user.full_name,
        followers_count=followers_count,
        following_count=following_count,
        is_following=is_following,
        posts=posts,
    )


# ---------------- ROUTES ---------------- #

@router.post("/signup")
def signup(data: UserCreate, db: Session = Depends(get_db)):
    """
    Manual signup. Creates a new user with a hashed password.
    """
    existing = (
        db.query(models.User)
        .filter(models.User.username == data.username)
        .first()
    )
    if existing:
        return {"message": "Username already exists"}

    new_user = models.User(
        username=data.username,
        # simple dev email so NOT NULL is satisfied
        email=f"{data.username}@sisam.local",
        password_hash=hash_password(data.password),
        full_name=data.full_name or data.username,
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "User created successfully"}


@router.post("/login")
def login(data: UserLogin, db: Session = Depends(get_db)):
    """
    DEV-FRIENDLY LOGIN:

    - If the username exists: log in as that user.
    - If the username does NOT exist: auto-create the user and log in.
    """
    user = (
        db.query(models.User)
        .filter(models.User.username == data.username)
        .first()
    )

    if not user:
        user = models.User(
            username=data.username,
            email=f"{data.username}@sisam.local",
            password_hash=hash_password(data.password),
            full_name=data.username,
        )
        db.add(user)
        db.commit()
        db.refresh(user)

    token = create_access_token(user.username)
    return {"token": token, "username": user.username}


# ---------- GET /users/{username} (Profile) ---------- #

@router.get("/{username}", response_model=UserProfile)
def get_user_profile(
    username: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    user = (
        db.query(models.User)
        .filter(models.User.username == username)
        .first()
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    return _build_profile(db, user, current_user)


# ---------- PUT /users/me (Profile update) ---------- #

@router.put("/me", response_model=UserProfile)
def update_me(
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name

    db.commit()
    db.refresh(current_user)

    return _build_profile(db, current_user, current_user)


# ---------- POST /users/{username}/follow ---------- #

@router.post("/{username}/follow")
def follow_user_route(
    username: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if current_user.username == username:
        raise HTTPException(status_code=400, detail="Cannot follow yourself")

    target = (
        db.query(models.User)
        .filter(models.User.username == username)
        .first()
    )
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    # use helper so notifications are created
    follow = crud.follow_user(db, current_user.id, target.id)
    if not follow:
        return {"status": "already_following"}

    return {"status": "ok"}


# ---------- POST /users/{username}/unfollow ---------- #

@router.post("/{username}/unfollow")
def unfollow_user_route(
    username: str,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if current_user.username == username:
        raise HTTPException(status_code=400, detail="Cannot unfollow yourself")

    target = (
        db.query(models.User)
        .filter(models.User.username == username)
        .first()
    )
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    crud.unfollow_user(db, current_user.id, target.id)
    return {"status": "ok"}
