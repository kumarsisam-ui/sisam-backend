# app/routers/stories.py
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, Form
from pydantic import BaseModel
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime, timedelta
import os

from app.database import get_db
from app.auth import get_current_user
from app import models, schemas

router = APIRouter(prefix="/stories", tags=["stories"])


class StoryUpdate(BaseModel):
    caption: str


def save_story_file(user_username: str, file: UploadFile) -> str:
    os.makedirs(os.path.join("uploads", "stories"), exist_ok=True)
    filename = f"{user_username}_{file.filename}"
    path = os.path.join("uploads", "stories", filename)
    with open(path, "wb") as f:
        f.write(file.file.read())
    return path


@router.get("/", response_model=List[schemas.StoryOut])
def list_stories(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    # Optional auto-expire: only return last 24h
    cutoff = datetime.utcnow() - timedelta(hours=24)
    stories = (
        db.query(models.Story)
        .filter(models.Story.created_at >= cutoff)
        .order_by(models.Story.created_at.desc())
        .all()
    )
    return stories


@router.post("/", response_model=schemas.StoryOut)
def create_story(
    caption: str = Form(""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    path = save_story_file(current_user.username, file)

    story = models.Story(
        caption=caption,
        media_url=path,
        user_id=current_user.id,
    )
    db.add(story)
    db.commit()
    db.refresh(story)
    return story


@router.put("/{story_id}", response_model=schemas.StoryOut)
def update_story(
    story_id: int,
    payload: StoryUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    story = db.query(models.Story).filter(models.Story.id == story_id).first()
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if story.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    story.caption = payload.caption
    db.commit()
    db.refresh(story)
    return story


@router.delete("/{story_id}", status_code=204)
def delete_story(
    story_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    story = db.query(models.Story).filter(models.Story.id == story_id).first()
    if not story:
        raise HTTPException(status_code=404, detail="Story not found")
    if story.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    db.delete(story)
    db.commit()
    return
