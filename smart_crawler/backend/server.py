import sys
import asyncio

# Windows event loop fix for Playwright subprocess support
if sys.platform.startswith('win'):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uuid
from backend.browser_controller import run_task

app = FastAPI()

# Allow CORS for frontend development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, set this to your frontend's URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory session store: session_id -> {"websocket": ws, "task": task}
sessions = {}

@app.post("/api/start-task")
async def start_task(request: Request):
    data = await request.json()
    prompt = data.get("prompt")
    session_id = str(uuid.uuid4())

    # We'll attach the websocket later, when the client connects
    sessions[session_id] = {"websocket": None, "task": None}

    async def send_log(line):
        ws = sessions[session_id]["websocket"]
        if ws:
            await ws.send_json({"type": "log", "line": line})

    async def send_browser(img_bytes):
        ws = sessions[session_id]["websocket"]
        if ws:
            import base64
            b64 = base64.b64encode(img_bytes).decode("utf-8")
            await ws.send_json({"type": "frame", "b64": b64})

    async def run_agent():
        await run_task(prompt, send_log, send_browser)
        ws = sessions[session_id]["websocket"]
        if ws:
            await ws.send_json({"type": "status", "done": True})

    # Start the agent in the background
    task = asyncio.create_task(run_agent())
    sessions[session_id]["task"] = task

    return JSONResponse({"session_id": session_id})

@app.websocket("/ws/{session_id}")
async def session_ws(websocket: WebSocket, session_id: str):
    await websocket.accept()
    if session_id not in sessions:
        await websocket.close()
        return
    sessions[session_id]["websocket"] = websocket
    try:
        while True:
            await asyncio.sleep(1)
    except WebSocketDisconnect:
        pass
    finally:
        # Clean up session
        task = sessions[session_id].get("task")
        if task:
            task.cancel()
        del sessions[session_id]