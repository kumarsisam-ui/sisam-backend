from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from . import models, schemas


# ---------- helpers ----------

def _get_user_id(user_or_id) -> int:
    """
    Accept either a User instance or an int user_id and always
    return an integer ID. This makes the crud helpers safer even
    if routers accidentally pass a User object.
    """
    if isinstance(user_or_id, models.User):
        return user_or_id.id
    return int(user_or_id)


# ---------- USER ----------

def get_user_by_username(db: Session, username: str):
    return db.query(models.User).filter(models.User.username == username).first()


# ---------- FOLLOW ----------

def follow_user(db: Session, follower_id: int, following_id: int):
    follower_id = _get_user_id(follower_id)
    following_id = _get_user_id(following_id)

    if follower_id == following_id:
        return None

    follow = models.Follow(
        follower_id=follower_id,
        followed_id=following_id,
    )
    db.add(follow)

    # Notification: someone started following you
    notif = models.Notification(
        user_id=following_id,
        actor_id=follower_id,
        type="follow",
        message="started following you.",
        post_id=None,
    )
    db.add(notif)

    db.commit()
    db.refresh(follow)
    return follow


def unfollow_user(db: Session, follower_id: int, following_id: int):
    follower_id = _get_user_id(follower_id)
    following_id = _get_user_id(following_id)

    follow = db.query(models.Follow).filter(
        models.Follow.follower_id == follower_id,
        models.Follow.followed_id == following_id,
    ).first()

    if follow:
        db.delete(follow)
        db.commit()
        return True
    return False


# ---------- POSTS ----------

def create_post(db: Session, user_id: int, media_url: str, caption: str = ""):
    user_id = _get_user_id(user_id)

    post = models.Post(
        user_id=user_id,
        caption=caption,
        media_url=media_url,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


def get_feed_posts(db: Session, user_id: int):
    user_id = _get_user_id(user_id)

    followings = db.query(models.Follow.followed_id).filter_by(follower_id=user_id)
    return (
        db.query(models.Post)
        .filter(models.Post.user_id.in_(followings))
        .order_by(models.Post.created_at.desc())
        .all()
    )


# ---------- COMMENTS ----------

def add_comment(db: Session, user_id: int, post_id: int, text: str):
    user_id = _get_user_id(user_id)

    comment = models.Comment(
        user_id=user_id,
        post_id=post_id,
        text=text,
    )
    db.add(comment)

    # Notification
    post = db.query(models.Post).filter_by(id=post_id).first()
    if post and post.user_id != user_id:
        notif = models.Notification(
            user_id=post.user_id,
            actor_id=user_id,
            type="comment",
            message="commented on your post.",
            post_id=post_id,
        )
        db.add(notif)

    db.commit()
    db.refresh(comment)
    return comment


# ---------- LIKES ----------

def toggle_like(db: Session, user_id: int, post_id: int):
    user_id = _get_user_id(user_id)

    like = db.query(models.Like).filter_by(user_id=user_id, post_id=post_id).first()
    if like:
        db.delete(like)
        db.commit()
        return "unliked"
    else:
        like = models.Like(user_id=user_id, post_id=post_id)
        db.add(like)

        # Notification
        post = db.query(models.Post).filter_by(id=post_id).first()
        if post and post.user_id != user_id:
            notif = models.Notification(
                user_id=post.user_id,
                actor_id=user_id,
                type="like",
                message="liked your post.",
                post_id=post_id,
            )
            db.add(notif)

        db.commit()
        return "liked"


# ---------- NOTIFICATIONS ----------

def get_notifications(db: Session, user_id: int):
    user_id = _get_user_id(user_id)

    return (
        db.query(models.Notification)
        .filter_by(user_id=user_id)
        .order_by(models.Notification.created_at.desc())
        .all()
    )


def mark_notification_read(db: Session, notif_id: int, user_id: int):
    user_id = _get_user_id(user_id)

    notif = db.query(models.Notification).filter_by(
        id=notif_id,
        user_id=user_id,
    ).first()
    if notif:
        notif.is_read = True
        db.commit()
    return notif


# ---------- STORIES ----------

def create_story(db: Session, user_id: int, media_url: str, caption: str = ""):
    user_id = _get_user_id(user_id)

    story = models.Story(
        user_id=user_id,
        media_url=media_url,
        caption=caption,
    )
    db.add(story)
    db.commit()
    db.refresh(story)
    return story


def get_stories(db: Session):
    """Return stories from the last 24 hours, newest first."""
    cutoff = datetime.utcnow() - timedelta(hours=24)

    return (
        db.query(models.Story)
        .filter(models.Story.created_at >= cutoff)
        .order_by(models.Story.created_at.desc())
        .all()
    )


# ---------- MESSAGES ----------

def send_message_to(db: Session, sender_id: int, receiver_id: int, text: str):
    sender_id = _get_user_id(sender_id)
    receiver_id = _get_user_id(receiver_id)

    msg = models.Message(
        sender_id=sender_id,
        receiver_id=receiver_id,
        text=text,
    )
    db.add(msg)

    # 🔔 Create a notification for the receiver
    if receiver_id != sender_id:
        notif = models.Notification(
            user_id=receiver_id,          # who receives the notification
            actor_id=sender_id,           # who sent the message
            type="message",
            message="sent you a message.",
            post_id=None,
        )
        db.add(notif)

    db.commit()
    db.refresh(msg)
    return msg


def get_messages_with(db: Session, user_id: int, other_user_id: int):
    user_id = _get_user_id(user_id)
    other_user_id = _get_user_id(other_user_id)

    return (
        db.query(models.Message)
        .filter(
            (models.Message.sender_id == user_id)
            & (models.Message.receiver_id == other_user_id)
        )
        .union(
            db.query(models.Message).filter(
                (models.Message.sender_id == other_user_id)
                & (models.Message.receiver_id == user_id)
            )
        )
        .order_by(models.Message.created_at.asc())
        .all()
    )


def get_conversations(db: Session, user_id: int):
    user_id = _get_user_id(user_id)

    # Return list of users this person has chatted with.
    sent = db.query(models.Message.receiver_id).filter_by(sender_id=user_id)
    received = db.query(models.Message.sender_id).filter_by(receiver_id=user_id)

    ids = {x[0] for x in sent.union(received).all()}
    return db.query(models.User).filter(models.User.id.in_(ids)).all()
