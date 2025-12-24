from typing import Set

from fastapi import WebSocket

class WebSocketManager:
    def __init__(self):
        self.clients :Set[WebSocket] = set()
    async def connect(self,ws:WebSocket):
        await ws.accept()
        self.clients.add(ws)
    def disconnect(self,ws:WebSocket):
        self.clients.discard(ws)

    async def broadcast(self,message:str):
        dead = []
        for ws in self.clients:
            try:
                await ws.send_json(message)
            except:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)