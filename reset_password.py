from app.database import SessionLocal
from app.models import User
from app.auth import hash_password

db = SessionLocal()

user = db.query(User).filter(User.username == "friend2").first()
if user:
    user.password_hash = hash_password("123456")
    db.commit()
    print("Password reset done.")
else:
    print("User not found.")
