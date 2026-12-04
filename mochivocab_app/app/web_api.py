"""API for local and hosted Bánh Gấu."""

import os
import sqlite3
from contextlib import asynccontextmanager, closing
from dataclasses import asdict
from datetime import datetime
from pathlib import Path as FilePath
from threading import RLock
from typing import Annotated, Literal
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException, Path, Query, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field, field_validator
from psycopg import OperationalError
from psycopg_pool import PoolTimeout
from starlette.concurrency import run_in_threadpool
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.staticfiles import StaticFiles

from app import database, dictionary, notebook, settings, srs, stats, tts
from app.cloud import CloudConfig, LearnerDatabase, TokenVerifier, account_id
from app.models import QuestionType
from app.review_engine import ReviewEngine
from app.web_review import ReviewAction, WebReview
from app.web_storage import configure_web_storage, seed_sample_words


Stage = Annotated[int, Field(ge=1, le=5)]
Word = Annotated[str, Field(min_length=1, max_length=160)]
Sort = Literal["due", "stage", "word", "accuracy", "recent"]
SUGGESTIONS = ("abandon", "accurate", "brilliant", "challenge", "determine", "efficient", "fascinate", "genuine")
PUBLIC_API = {"/api/health", "/api/config"}
CLOUD = CloudConfig.from_environment()
CLOUD_CLOCK = ZoneInfo("Asia/Ho_Chi_Minh") if CLOUD else None


def schedule_time(value: datetime | str | None):
    if CLOUD_CLOCK is None or value is None:
        return value
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value.replace(tzinfo=CLOUD_CLOCK) if value.tzinfo is None else value


class WordInput(BaseModel):
    word: Word
    entry_id: int | None = Field(default=None, gt=0)


class StartReview(BaseModel):
    stage: Stage | None = None


class PreferenceFields(BaseModel):
    downgrade_policy: Literal["step_down", "reset"]
    auto_play_audio: bool
    theme: Literal["light", "dark"]


class ReviewInterval(BaseModel):
    value: int = Field(ge=1, strict=True)
    unit: Literal["minute", "hour", "day"]


class WebSettings(PreferenceFields):
    stage_intervals: list[ReviewInterval] = Field(min_length=5, max_length=5)

    @field_validator("stage_intervals")
    @classmethod
    def validate_stage_limits(cls, intervals: list[ReviewInterval]) -> list[ReviewInterval]:
        for index, interval in enumerate(intervals):
            if interval.value > settings.max_interval_value(index, interval.unit):
                raise ValueError(f"Interval is above the limit for stage {index + 1}")
        return intervals


class LegacyWebSettings(PreferenceFields):
    model_config = ConfigDict(extra="forbid")

    stage_1_interval_min: int = Field(ge=1, le=1440, strict=True)
    stage_2_interval_days: int = Field(ge=1, le=30, strict=True)
    stage_3_interval_days: int = Field(ge=1, le=60, strict=True)
    stage_4_interval_days: int = Field(ge=1, le=120, strict=True)
    stage_5_interval_days: int = Field(ge=1, le=365, strict=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    store = LearnerDatabase(CLOUD.database_url) if CLOUD else None
    try:
        if store:
            store.open()
            database.USER_CONNECTION_FACTORY = store.connect
            app.state.verifier = TokenVerifier(CLOUD.supabase_url)
        app.state.store = store
        configure_web_storage()
        app.state.sessions = {}
        app.state.lock = RLock()
        yield
    finally:
        settings.WEB_SQLITE_SETTINGS = False
        if store:
            database.USER_CONNECTION_FACTORY = None
            store.pool.close()


app = FastAPI(title="Bánh Gấu Web", lifespan=lifespan, docs_url=None if CLOUD else "/docs",
              redoc_url=None if CLOUD else "/redoc", openapi_url=None if CLOUD else "/openapi.json")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost", "[::1]"] + ([CLOUD.hostname] if CLOUD else []))


@app.middleware("http")
async def protect_api(request: Request, call_next):
    path = request.url.path
    if not path.startswith("/api/"):
        return await call_next(request)
    if request.headers.get("sec-fetch-site") == "cross-site":
        return JSONResponse({"detail": "API chỉ dùng trong Bánh Gấu Web."}, status_code=403)
    context = None
    try:
        if CLOUD and path not in PUBLIC_API:
            owner = await run_in_threadpool(app.state.verifier.verify, request.headers.get("Authorization", ""))
            context = account_id.set(owner)
        response = await call_next(request)
    except HTTPException as error:
        response = JSONResponse({"detail": error.detail}, status_code=error.status_code)
    except (OperationalError, PoolTimeout):
        response = JSONResponse({"detail": "Cơ sở dữ liệu đang bận. Hãy thử lại."}, status_code=503)
    finally:
        if context is not None:
            account_id.reset(context)
    if CLOUD or "cache-control" not in response.headers:
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/api/health")
def health():
    if app.state.store and not app.state.store.check():
        raise HTTPException(503, "Cơ sở dữ liệu chưa sẵn sàng.")
    return {"ready": True}


@app.get("/api/config")
def client_config():
    if CLOUD:
        return {"cloud": True, "supabase_url": CLOUD.supabase_url, "publishable_key": CLOUD.publishable_key}
    return {"cloud": False}


@app.get("/api/dashboard")
def dashboard():
    return {
        "stats": stats.get_overall_stats(),
        "next_at": schedule_time(notebook.get_next_review_at()),
        "wait_message": notebook.review_wait_message(),
    }


@app.get("/api/stats")
def statistics():
    return {
        "overall": stats.get_overall_stats(), "activity": stats.get_recent_daily_activity(),
        "question_types": stats.get_question_type_stats(), "hardest_words": stats.get_hardest_words(),
    }


@app.get("/api/dictionary")
def search_dictionary(q: Annotated[str, Query(max_length=160)] = ""):
    if q.strip():
        entries = dictionary.search_word(q, limit=30)
    else:
        entries = [entry for word in SUGGESTIONS if (entry := dictionary.get_exact(word))]
    saved = {entry.word.casefold() for entry in notebook.get_all_words()}
    return [{**asdict(entry), "saved": entry.word.casefold() in saved} for entry in entries]


@app.get("/api/notebook")
def list_notebook(
    stage: Stage | None = None, due: bool = False, sort: Sort = "due",
    q: Annotated[str, Query(max_length=160)] = "",
):
    due_ids = {entry.id for entry in notebook.get_due_user_vocabularies(stage=stage)}
    entries = notebook.get_user_vocabularies(stage=stage, search_query=q, order_by=sort)
    return {
        "words": [{**asdict(entry), "due": entry.id in due_ids, "next_review_at": schedule_time(entry.next_review_at)} for entry in entries
                  if not due or entry.id in due_ids],
        "next_at": schedule_time(notebook.get_next_review_at(stage)),
        "wait_message": notebook.review_wait_message(stage),
        "due_count": len(due_ids),
    }


@app.post("/api/notebook", status_code=201)
def save_word(payload: WordInput):
    entry = dictionary.get_entry(payload.entry_id) if payload.entry_id is not None else dictionary.get_exact(payload.word)
    if entry is None or entry.word.casefold() != payload.word.strip().casefold():
        raise HTTPException(404, "Từ này không có trong từ điển.")
    if not notebook.add_word(entry):
        if any(item.word.casefold() == entry.word.casefold() for item in notebook.get_all_words()):
            raise HTTPException(409, "Từ này đã có trong sổ tay.")
        raise HTTPException(503, "Chưa lưu được từ. Hãy thử lại.")
    return {"word": entry.word}


@app.delete("/api/notebook/{word_id}", status_code=204)
def delete_word(word_id: Annotated[int, Path(gt=0)]):
    if not notebook.remove_word(word_id):
        raise HTTPException(404, "Từ này không có trong sổ tay.")
    return Response(status_code=204)


def settings_response(preferences: dict):
    return {
        **{key: preferences[key] for key in LegacyWebSettings.model_fields},
        "stage_intervals": settings.stage_intervals(preferences),
    }


@app.get("/api/settings")
def get_settings():
    return settings_response(settings.load_settings())


@app.put("/api/settings")
def update_settings(payload: WebSettings | LegacyWebSettings):
    try:
        with app.state.lock, closing(database.get_user_connection()) as conn, conn:
            settings.lock_schedule(conn)
            preferences = settings.load_settings(conn)
            previous = settings.stage_intervals(preferences)
            changes = payload.model_dump()
            if isinstance(payload, WebSettings):
                intervals = changes.pop("stage_intervals")
            else:
                # Older clients may save unrelated preferences with the legacy durations.
                legacy_intervals = settings.stage_intervals(changes)
                intervals = [
                    legacy_intervals[index] if changes[key] != preferences[key] else previous[index]
                    for index, key in enumerate(settings.LEGACY_STAGE_KEYS)
                ]

            affected = {}
            for stage, (before, after) in enumerate(zip(previous, intervals), start=1):
                duration = srs.as_timedelta(after)
                if duration != srs.as_timedelta(before):
                    affected[stage] = duration
            preferences.update(changes, stage_intervals=intervals)
            settings.save_settings(preferences, conn)
            notebook.reschedule_pending_reviews(conn, affected, datetime.now())
    except (OSError, sqlite3.OperationalError) as exc:
        raise HTTPException(503, "Chưa lưu được cài đặt. Hãy thử lại.") from exc
    return settings_response(preferences)


@app.post("/api/settings/samples")
def load_samples():
    with app.state.lock:
        return {"added": seed_sample_words()}


def find_session(session_id: str) -> WebReview:
    session = app.state.sessions.get((account_id.get(), session_id))
    if session is None:
        raise HTTPException(404, "Phiên ôn đã hết. Hãy bắt đầu lại ở trang Ôn tập.")
    return session


@app.post("/api/reviews", status_code=201)
def start_review(payload: StartReview):
    with app.state.lock:
        session = WebReview(payload.stage)
        sessions = app.state.sessions
        owner = account_id.get()
        own_sessions = [key for key in sessions if key[0] == owner]
        if len(own_sessions) >= (4 if CLOUD else 32):
            sessions.pop(own_sessions[0])
        if len(sessions) >= 256:
            sessions.pop(next(iter(sessions)))
        sessions[(owner, session.id)] = session
        return session.snapshot()


@app.get("/api/reviews/{session_id}")
def get_review(session_id: str):
    with app.state.lock:
        return find_session(session_id).snapshot()


@app.post("/api/reviews/{session_id}")
def advance_review(session_id: str, event: ReviewAction):
    with app.state.lock:
        try:
            return find_session(session_id).apply(event)
        except sqlite3.OperationalError as exc:
            raise HTTPException(503, "Chưa lưu được kết quả. Hãy thử lại.") from exc


def audio_response(word: str):
    try:
        audio = tts.ensure_audio_file(word)
    except Exception as exc:
        raise HTTPException(503, "Chưa tải được phát âm. Hãy thử lại.") from exc
    media_type = "audio/mpeg" if audio.suffix == ".mp3" else "audio/wav"
    return FileResponse(audio, media_type=media_type, headers={"Cache-Control": "private, max-age=86400"})


@app.get("/api/audio")
def get_audio(word: Annotated[str, Query(min_length=1, max_length=160)]):
    entry = dictionary.get_exact(word)
    if entry:
        return audio_response(entry.word)
    if any(item.word.casefold() == word.strip().casefold() for item in notebook.get_all_words()):
        return audio_response(word)
    raise HTTPException(404, "Chưa có phát âm cho từ này.")


def listening_word(session_id: str, question_id: str) -> str:
    with app.state.lock:
        session = find_session(session_id)
        question = session.question
        if (question_id != session.question_id or session.phase != "question" or not question
                or question.question_type != QuestionType.LISTENING or len(question.options) < 2):
            raise HTTPException(404, "Âm thanh của câu này không còn khả dụng.")
        return question.audio_word


@app.get("/api/reviews/{session_id}/audio/{question_id}")
def get_listening_audio(session_id: str, question_id: str):
    return audio_response(listening_word(session_id, question_id))


@app.get("/api/reviews/{session_id}/speech/{question_id}")
def get_listening_speech(session_id: str, question_id: str):
    return {"word": listening_word(session_id, question_id)}


@app.get("/api/illustration")
def get_illustration(word: Annotated[str, Query(min_length=1, max_length=160)]):
    image = ReviewEngine.get_word_image_path(word)
    if image is None:
        raise HTTPException(404, "Từ này chưa có hình minh họa.")
    return FileResponse(image, headers={"Cache-Control": "private, max-age=86400"})


if dist_path := os.getenv("BANHGAU_WEB_DIST"):
    dist = FilePath(dist_path).resolve()
    app.mount("/assets", StaticFiles(directory=dist / "assets"), name="web_assets")

    @app.get("/{page:path}", include_in_schema=False)
    def web_shell(page: str):
        if page == "api" or page.startswith("api/"):
            raise HTTPException(404)
        return FileResponse(dist / "index.html", headers={"Cache-Control": "no-cache"})
