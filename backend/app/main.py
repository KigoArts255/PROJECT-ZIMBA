"""FastAPI entry point. Run with: uvicorn app.main:create_app --factory"""
from __future__ import annotations

import hmac
import logging
from contextlib import asynccontextmanager
from typing import Annotated, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import __version__
from app.ai.base import AIProvider
from app.ai.orchestrator import ConversationNotFound, Orchestrator
from app.ai.providers import build_provider
from app.api.ratelimit import RateLimiter
from app.audio.hub import EventHub
from app.audio.voice import VoiceService, build_voice_service
from app.config import PROJECT_DIR, Settings, load_settings
from app.logging_setup import setup_logging, teardown_logging
from app.memory.store import Store
from app.security.audit import AuditLogger
from app.security.permissions import SecurityError
from app.tools.apps import AppRegistry
from app.tools.manager import ToolManager

FRONTEND_DIR = PROJECT_DIR / "frontend"
CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
    "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
)
logger = logging.getLogger("zimba.api")

MessageText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class ChatRequest(BaseModel):
    message: MessageText
    conversation_id: Optional[int] = Field(default=None, ge=1)


class SayRequest(BaseModel):
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=600)]
    listen_after: bool = True


class ListeningRequest(BaseModel):
    on: bool


class ConfirmRequest(BaseModel):
    token: str = Field(min_length=1, max_length=128)
    approve: bool
    conversation_id: Optional[int] = Field(default=None, ge=1)


def create_app(
    settings: Optional[Settings] = None,
    provider: Optional[AIProvider] = None,
    app_launcher=None,
    voice: Optional[VoiceService] = None,
) -> FastAPI:
    settings = settings or load_settings()
    setup_logging(settings.logs_dir, settings.log_level)
    for directory in settings.safe_dirs:
        directory.mkdir(parents=True, exist_ok=True)

    store = Store(settings.database_path)
    audit = AuditLogger(store)
    apps = AppRegistry(settings.data_dir, launcher=app_launcher)
    manager = ToolManager(settings, store, audit, apps)
    ai = provider or build_provider(settings)
    orchestrator = Orchestrator(settings, ai, manager, store)
    limiter = RateLimiter(settings.rate_limit_per_minute)
    hub = voice.hub if voice else EventHub()
    if voice is None and settings.voice_mode == "on":
        voice = build_voice_service(settings, hub)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        if voice:
            voice.start()
        yield
        if voice:
            voice.stop()
        teardown_logging()

    app = FastAPI(title="ZIMBA", version=__version__, lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    # Always serve the current frontend files. Browsers can otherwise retain an old
    # app.js/styles.css after the HTML has been updated, making the old interface
    # appear even though the source files on disk are correct.
    @app.middleware("http")
    async def prevent_stale_frontend_cache(request: Request, call_next):
        response = await call_next(request)
        if request.url.path == "/" or request.url.path.startswith("/static/"):
            response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=list(settings.allowed_hosts))
    app.state.settings = settings
    app.state.store = store
    app.state.manager = manager
    app.state.orchestrator = orchestrator
    app.state.voice = voice

    def require_token(x_zimba_token: Optional[str] = Header(default=None)) -> None:
        if not x_zimba_token or not hmac.compare_digest(x_zimba_token, settings.api_token):
            logging.getLogger("zimba.security").warning("Rejected request with missing or bad token")
            raise HTTPException(status_code=401, detail="Missing or invalid API token")

    def limit(request: Request) -> None:
        client = request.client.host if request.client else "unknown"
        if not limiter.allow(client):
            raise HTTPException(status_code=429, detail="Too many requests. Slow down and try again shortly.")

    auth = [Depends(require_token)]

    @app.exception_handler(Exception)
    async def unexpected(_request: Request, exc: Exception):
        logger.exception("Unhandled error", exc_info=exc)
        return JSONResponse(status_code=500, content={"detail": "Unexpected server error. See logs/errors.log."})

    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": __version__, "provider": ai.name}

    @app.post("/api/chat", dependencies=auth)
    def chat(body: ChatRequest, request: Request):
        limit(request)
        try:
            return orchestrator.handle(body.message, body.conversation_id).as_dict()
        except ConversationNotFound:
            raise HTTPException(status_code=404, detail="Conversation not found")

    @app.post("/api/confirm", dependencies=auth)
    def confirm(body: ConfirmRequest, request: Request):
        limit(request)
        try:
            return orchestrator.confirm(body.token, body.approve, body.conversation_id).as_dict()
        except SecurityError as exc:
            raise HTTPException(status_code=410, detail=str(exc))

    @app.get("/api/tools", dependencies=auth)
    def tools():
        return manager.specs()

    @app.get("/api/notifications", dependencies=auth)
    def notifications():
        return {"reminders": store.due_reminders()}

    @app.get("/api/memories", dependencies=auth)
    def memories():
        return {"memories": store.list_memories()}

    @app.delete("/api/memories/{memory_id}", dependencies=auth)
    def forget(memory_id: int, request: Request):
        limit(request)
        if not store.delete_memory(memory_id):
            raise HTTPException(status_code=404, detail="Memory not found")
        return {"deleted": memory_id}

    @app.get("/api/audit", dependencies=auth)
    def audit_log(limit_: int = Query(50, alias="limit")):
        return {"entries": store.list_audit(max(1, min(limit_, 200)))}

    # ---- voice: wake by double clap or "Zimba", offline ----------------------------------------
    @app.get("/api/voice/status", dependencies=auth)
    def voice_status():
        hub.touch()
        if not voice:
            return {"enabled": False, "clap": False, "speech": False, "listening": False, "awake": False,
                    "speaking": False, "wake_words": list(settings.wake_words), "errors": [], "since": 0}
        return voice.status()

    @app.get("/api/voice/events", dependencies=auth)
    def voice_events(after: int = Query(0, ge=0), wait: float = Query(15.0, ge=0, le=25)):
        hub.touch()
        events, last = hub.wait(after, wait)
        hub.touch()
        return {"events": events, "last": last}

    def need_voice() -> VoiceService:
        if not voice:
            raise HTTPException(status_code=409, detail="Voice is not enabled on this system.")
        return voice

    @app.post("/api/voice/wake", dependencies=auth)
    def voice_wake(request: Request):
        limit(request)
        need_voice().wake("button")
        return {"ok": True}

    @app.post("/api/voice/sleep", dependencies=auth)
    def voice_sleep(request: Request):
        limit(request)
        need_voice().sleep()
        return {"ok": True}

    @app.post("/api/voice/say", dependencies=auth)
    def voice_say(body: SayRequest, request: Request):
        limit(request)
        need_voice().say(body.text, body.listen_after)
        return {"ok": True}

    @app.post("/api/voice/stop", dependencies=auth)
    def voice_stop(request: Request):
        limit(request)
        need_voice().stop_speaking()
        return {"ok": True}

    @app.post("/api/voice/listening", dependencies=auth)
    def voice_listening(body: ListeningRequest, request: Request):
        limit(request)
        need_voice().set_listening(body.on)
        return {"ok": True, "listening": body.on}

    if FRONTEND_DIR.is_dir():
        app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

        @app.get("/", response_class=HTMLResponse)
        def index():
            page = (FRONTEND_DIR / "index.html").read_text(encoding="utf-8")
            return HTMLResponse(
                page.replace("__ZIMBA_TOKEN__", settings.api_token),
                headers={"Content-Security-Policy": CSP, "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
            )

    return app
