# app/routers/posts.py
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Form
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List
import os

from app.database import get_db
from app.auth import get_current_user
from app import models, schemas, crud

router = APIRouter(prefix="/posts", tags=["posts"])


# ---------- Request bodies ----------

class CommentCreate(BaseModel):
  text: str


class PostUpdate(BaseModel):
  caption: str


# ---------- Helpers ----------

def save_post_file(user_username: str, media: UploadFile) -> str:
    os.makedirs(os.path.join("uploads", "posts"), exist_ok=True)
    filename = f"{user_username}_{media.filename}"
    path = os.path.join("uploads", "posts", filename)
    with open(path, "wb") as f:
        f.write(media.file.read())
    return path


def serialize_post(db: Session, post: models.Post, current_user: models.User) -> schemas.PostOut:
    """
    Build PostOut with like_count and has_liked, using the Like table.
    """
    like_count = (
        db.query(models.Like)
        .filter(models.Like.post_id == post.id)
        .count()
    )

    has_liked = bool(
        db.query(models.Like)
        .filter(
            models.Like.post_id == post.id,
            models.Like.user_id == current_user.id,
        )
        .first()
    )

    return schemas.PostOut(
        id=post.id,
        caption=post.caption or "",
        media_url=post.media_url,
        created_at=post.created_at,
        user=post.user,
        like_count=like_count,
        has_liked=has_liked,
    )


# ---------- Routes ----------

@router.get("/feed", response_model=List[schemas.PostOut])
def get_feed(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    posts = (
        db.query(models.Post)
        .order_by(models.Post.created_at.desc())
        .all()
    )
    return [serialize_post(db, p, current_user) for p in posts]


@router.post("/", response_model=schemas.PostOut)
def create_post(
    caption: str = Form(""),
    media: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    path = save_post_file(current_user.username, media)

    post = models.Post(
        caption=caption,
        media_url=path,
        user_id=current_user.id,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return serialize_post(db, post, current_user)


@router.put("/{post_id}", response_model=schemas.PostOut)
def update_post(
    post_id: int,
    payload: PostUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    post.caption = payload.caption
    db.commit()
    db.refresh(post)
    return serialize_post(db, post, current_user)


@router.delete("/{post_id}", status_code=204)
def delete_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    db.delete(post)
    db.commit()
    return


# ---------- Likes ----------

@router.post("/{post_id}/like", response_model=schemas.PostLikeOut)
def like_post(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    status = crud.toggle_like(db, current_user.id, post_id)

    like_count = (
        db.query(models.Like)
        .filter(models.Like.post_id == post_id)
        .count()
    )

    return schemas.PostLikeOut(
        post_id=post_id,
        like_count=like_count,
        has_liked=(status == "liked"),
    )


# ---------- Comments ----------

@router.get("/{post_id}/comments", response_model=List[schemas.CommentOut])
def get_comments(
    post_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    comments = (
        db.query(models.Comment)
        .filter(models.Comment.post_id == post_id)
        .order_by(models.Comment.created_at.asc())
        .all()
    )
    return comments


@router.post("/{post_id}/comments", response_model=schemas.CommentOut)
def add_comment_route(
    post_id: int,
    payload: CommentCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    post = db.query(models.Post).filter(models.Post.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Comment text is empty")

    # Use crud.add_comment so it also creates a notification
    comment = crud.add_comment(db, current_user.id, post_id, text)
    return comment
