import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from ws_manager import WebSocketManager
from system_collector import SystemCollector


ws_manager = WebSocketManager()
collector = SystemCollector()


async def broadcast_loop():
    while True:
        data = collector.get_data()
        if data:
            await ws_manager.broadcast({
                "type": "system",
                "data": data
            })
        await asyncio.sleep(1)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # startup
    collector_task = asyncio.create_task(collector.start())
    broadcast_task = asyncio.create_task(broadcast_loop())

    yield  # ⭐ 必须有

    # shutdown（可选）
    collector_task.cancel()
    broadcast_task.cancel()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.websocket("/ws/system")
async def ws_system(ws: WebSocket):
  
    await ws_manager.connect(ws)
    try:
        while True:
            await ws.receive_text()  # 心跳占位
    except WebSocketDisconnect:
        ws_manager.disconnect(ws)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)