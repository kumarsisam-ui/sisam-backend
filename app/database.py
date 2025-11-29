# app/database.py
"""
Database configuration for Sisam.

For now we connect directly to Neon using the URL below.
Later in Render we can override it with the DATABASE_URL env var.
"""

import os
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base

# ⚠️ PASTE YOUR NEON URL BETWEEN THE QUOTES:
NEON_URL = (
    "postgresql://neondb_owner:npg_7aOUKXlw4TIz@ep-little-star-ad38qiy4-pooler.c-2.us-east-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
)

# Render can still override with DATABASE_URL, but locally we will use NEON_URL
DATABASE_URL = os.getenv("DATABASE_URL", NEON_URL)

# SQLite needs special args; Postgres/Neon does not
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
else:
    connect_args = {}

engine = create_engine(
    DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Provide a database session to FastAPI routes."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
