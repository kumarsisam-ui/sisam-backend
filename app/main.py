# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database import Base, engine
from app.routers import users, posts, stories, notifications, messages, search

# Create tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Sisam API",
    version="1.0.0",
)

# CORS (adjust origins for your frontend URL if needed)
origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "https://sisam-web.vercel.app",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for uploaded media
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# Routers
app.include_router(users.router)
app.include_router(posts.router)
app.include_router(stories.router)
app.include_router(notifications.router)
app.include_router(messages.router)
app.include_router(search.router)
