# app/websocket_manager.py
from typing import Dict, List
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        self.active_users: Dict[str, WebSocket] = {}

    async def connect(self, username: str, websocket: WebSocket):
        await websocket.accept()
        self.active_users[username] = websocket

    def disconnect(self, username: str):
        if username in self.active_users:
            del self.active_users[username]

    async def send_to_user(self, username: str, message: dict):
        websocket = self.active_users.get(username)
        if websocket:
            await websocket.send_json(message)

    async def broadcast(self, message: dict):
        for websocket in self.active_users.values():
            await websocket.send_json(message)


manager = ConnectionManager()
