"""Lesson 8: serve the support agent and static browser client."""

from contextlib import asynccontextmanager
import logging
from pathlib import Path
from typing import Annotated

import uvicorn
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from production_support import RuntimeConfig, ServiceHealth, api_key_allowed
from support_app import Chat

logger = logging.getLogger(__name__)
chats: dict[str, Chat] = {}
CONFIG = RuntimeConfig.from_environment()
SESSION_DIR = CONFIG.session_dir
PERSIST_SESSIONS = CONFIG.persist_sessions
HEALTH = ServiceHealth()


@asynccontextmanager
async def lifespan(_: FastAPI):
    try:
        yield
    finally:
        HEALTH.shutting_down = True


app = FastAPI(lifespan=lifespan)


class ChatRequest(BaseModel):
    chat: Annotated[str, Field(pattern=r"^[a-z0-9-]{1,64}$")]
    message: Annotated[str, Field(min_length=1, max_length=4_000)]


def get_or_create_chat(chat_id: str) -> Chat:
    session = chats.get(chat_id)
    if session is not None:
        return session

    session = (
        Chat(session_id=chat_id, storage_dir=SESSION_DIR)
        if PERSIST_SESSIONS
        else Chat()
    )
    chats[chat_id] = session
    return session


@app.get("/health")
def health() -> JSONResponse:
    status, body = HEALTH.liveness()
    return JSONResponse(body, status_code=status)


@app.get("/ready")
def ready() -> JSONResponse:
    status, body = HEALTH.readiness()
    return JSONResponse(body, status_code=status)


@app.post("/api/chat", response_model=None)
def chat(
    request: ChatRequest,
    authorization: Annotated[str | None, Header()] = None,
) -> dict | JSONResponse:
    if not api_key_allowed(CONFIG.support_api_key, authorization):
        raise HTTPException(status_code=401, detail="A valid bearer credential is required.")

    session = get_or_create_chat(request.chat)
    try:
        return session.send(request.message)
    except Exception:
        chats.pop(request.chat, None)
        logger.exception("chat turn failed")
        return JSONResponse(
            {"error": "The agent hit an error. Please try that turn again."},
            status_code=500,
        )


app.mount("/", StaticFiles(directory=Path(__file__).parent / "web", html=True))


if __name__ == "__main__":
    if PERSIST_SESSIONS:
        print(f"Conversation snapshots are stored under {SESSION_DIR.resolve()}")
    uvicorn.run(app, host=CONFIG.host, port=CONFIG.port)
