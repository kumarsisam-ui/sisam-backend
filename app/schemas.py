from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


# ----------------------
# USER SCHEMAS
# ----------------------

class UserBase(BaseModel):
    username: str


class UserOut(BaseModel):
    id: int
    username: str
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class UserProfileOut(UserOut):
    followers_count: int
    following_count: int
    is_following: bool
    posts: Optional[list] = []


# ----------------------
# POST SCHEMAS
# ----------------------

class PostUser(BaseModel):
    username: str

    class Config:
        from_attributes = True


class PostOut(BaseModel):
    id: int
    caption: Optional[str] = ""
    media_url: str
    created_at: datetime
    user: PostUser
    like_count: int = 0
    has_liked: bool = False

    class Config:
        from_attributes = True


class PostLikeOut(BaseModel):
    post_id: int
    like_count: int
    has_liked: bool


# ----------------------
# COMMENT SCHEMAS
# ----------------------

class CommentUser(BaseModel):
    username: str

    class Config:
        from_attributes = True


class CommentOut(BaseModel):
    id: int
    text: str
    created_at: datetime
    user: CommentUser

    class Config:
        from_attributes = True


# ----------------------
# STORY SCHEMAS
# ----------------------

class StoryUser(BaseModel):
    username: str

    class Config:
        from_attributes = True


class StoryOut(BaseModel):
    id: int
    caption: Optional[str] = ""
    media_url: str
    created_at: datetime
    user: StoryUser

    class Config:
        from_attributes = True


# ----------------------
# MESSAGE SCHEMAS
# (for generic use – router/messages.py has its own local versions)
# ----------------------

class MessageUser(BaseModel):
    id: int
    username: str

    class Config:
        from_attributes = True


class MessageOut(BaseModel):
    id: int
    text: str
    created_at: datetime
    sender: MessageUser
    receiver: MessageUser

    class Config:
        from_attributes = True


class ConversationOut(BaseModel):
    user: MessageUser
    last_message: Optional[MessageOut] = None


# ----------------------
# NOTIFICATION SCHEMAS
# ----------------------

class NotificationActor(BaseModel):
    id: int
    username: str
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None

    class Config:
        from_attributes = True


class NotificationOut(BaseModel):
    id: int
    type: str
    message: str
    created_at: datetime
    is_read: bool
    post_id: Optional[int] = None
    actor: Optional[NotificationActor] = None

    class Config:
        from_attributes = True
