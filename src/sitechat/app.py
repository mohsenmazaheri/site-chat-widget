"""HTTP API: streams answers as server-sent events and serves the widget."""

import json
import logging
import secrets
import time
from collections import OrderedDict, deque
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import Settings
from .llm import ClaudeAnswerer, DemoAnswerer
from .store import Index
from .text import query_terms

log = logging.getLogger(__name__)
STATIC = Path(__file__).parent / "static"


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    session_id: str | None = Field(default=None, max_length=64)


class Sessions:
    """In-memory chat history. Bounded in sessions, turns and age; nothing is written to disk."""

    def __init__(self, max_sessions: int = 5000, max_messages: int = 12, ttl: float = 1800):
        self.max_sessions, self.max_messages, self.ttl = max_sessions, max_messages, ttl
        self._data: OrderedDict[str, tuple[float, list[dict]]] = OrderedDict()

    def get(self, session_id: str | None) -> tuple[str, list[dict]]:
        entry = self._data.get(session_id) if session_id else None
        if entry and time.monotonic() - entry[0] < self.ttl:
            return session_id, list(entry[1])
        return secrets.token_urlsafe(24), []  # ids are always issued by the server

    def save(self, session_id: str, history: list[dict]) -> None:
        self._data[session_id] = (time.monotonic(), history[-self.max_messages :])
        self._data.move_to_end(session_id)
        while len(self._data) > self.max_sessions:
            self._data.popitem(last=False)


class RateLimiter:
    """Sliding one-minute window per client address (single process)."""

    def __init__(self, per_minute: int):
        self.per_minute = per_minute
        self._calls: dict[str, deque[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        if len(self._calls) > 10_000:
            self._calls = {k: v for k, v in self._calls.items() if v and now - v[-1] < 60}
        calls = self._calls.setdefault(key, deque())
        while calls and now - calls[0] >= 60:
            calls.popleft()
        if len(calls) >= self.per_minute:
            return False
        calls.append(now)
        return True


class DailyBudget:
    """Counts answers per UTC day over all visitors, so many addresses cannot run up a bill."""

    def __init__(self, limit: int):
        self.limit, self.day, self.used = limit, "", 0

    def take(self) -> bool:
        today = time.strftime("%Y-%m-%d", time.gmtime())
        if today != self.day:
            self.day, self.used = today, 0
        if self.used >= self.limit:
            return False
        self.used += 1
        return True


def _retrieval_query(message: str, history: list[dict]) -> str:
    """Short follow-ups ("and its price?") borrow the words of the previous question."""
    previous = next((m["content"] for m in reversed(history) if m["role"] == "user"), "")
    return f"{message} {previous}" if previous and len(query_terms(message)) <= 3 else message


def create_app(settings: Settings, answerer=None, demo_dir: Path | None = None) -> FastAPI:
    app = FastAPI(title="site-chat-widget")
    index = Index(settings.db_path)
    sessions = Sessions()
    limiter = RateLimiter(settings.rate_limit_per_minute)
    budget = DailyBudget(settings.daily_limit)
    if answerer is None:
        answerer = (
            ClaudeAnswerer(settings.shop_name, settings.model)
            if settings.use_llm
            else DemoAnswerer()
        )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.allowed_origins),
        allow_methods=["POST"],
        allow_headers=["Content-Type"],
    )

    @app.get("/health")
    def health() -> dict:
        mode = "demo" if isinstance(answerer, DemoAnswerer) else "llm"
        indexed = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(Path(index.path).stat().st_mtime))
        return {"status": "ok", "chunks": index.count(), "indexed_at": indexed, "mode": mode}

    @app.get("/widget.js")
    def widget() -> FileResponse:
        return FileResponse(
            STATIC / "widget.js",
            media_type="text/javascript",
            headers={"Cache-Control": "public, max-age=300"},
        )

    @app.post("/api/chat")
    async def chat(body: ChatRequest, request: Request) -> StreamingResponse:
        if not limiter.allow(request.client.host if request.client else "unknown"):
            raise HTTPException(429, "Too many messages. Please wait a minute.")
        question = body.message.strip()
        if not question:
            raise HTTPException(422, "Message is empty.")
        if not budget.take():
            log.error("daily limit of %d answers reached", budget.limit)
            raise HTTPException(503, "The assistant is not available right now.")
        session_id, history = sessions.get(body.session_id)
        hits = index.search(_retrieval_query(question, history))
        started = time.perf_counter()

        async def events():
            def sse(event: dict) -> str:
                return f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

            yield sse({"type": "session", "session_id": session_id})
            answer, failed = "", False
            try:
                async for event in answerer.stream(question, history, hits):
                    if event["type"] == "text":
                        answer += event["text"]
                    failed = failed or event["type"] == "error"
                    yield sse(event)
            except Exception:
                # Headers are already sent, so report the failure inside the stream.
                log.exception("answer failed")
                failed = True
                yield sse({"type": "error", "message": "unavailable"})
            if answer.strip() and not failed:
                sessions.save(
                    session_id,
                    [
                        *history,
                        {"role": "user", "content": question},
                        {"role": "assistant", "content": answer.strip()},
                    ],
                )
            # No question text here: it can contain personal data.
            log.info("chat hits=%d top=%s failed=%s seconds=%.1f", len(hits),
                     hits[0].url if hits else "-", failed, time.perf_counter() - started)
            yield sse({"type": "done"})

        return StreamingResponse(
            events(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    if demo_dir and demo_dir.is_dir():
        app.mount("/demo", StaticFiles(directory=demo_dir, html=True), name="demo")
    return app
