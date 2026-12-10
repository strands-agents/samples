"""Lesson 10: run the browser application with durable conversations."""

import os


os.environ["PERSIST_SESSIONS"] = "1"

import uvicorn  # noqa: E402

from server import app  # noqa: E402


if __name__ == "__main__":
    print("Conversation snapshots are stored under .workshop-sessions/")
    print("Restart this process, then continue the same browser chat.")
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8000")))
