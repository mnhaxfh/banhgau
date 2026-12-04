"""Prepare the writable web profile while keeping the desktop data intact."""

import os
import shutil
import sqlite3
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from app import database, dictionary, settings, tts


SAMPLES = (
    ("abandon", 1, 0), ("accurate", 1, 1),
    ("efficient", 2, 0), ("make up", 2, 0), ("challenge", 2, 2),
    ("determine", 3, 0), ("adolescence", 3, 3),
    ("fascinate", 4, 0), ("genuine", 4, 7),
    ("harmony", 5, 0), ("innovative", 5, 21),
)
SAMPLE_DEFINITIONS = {
    "make up": dictionary.DictEntry("make up", "meɪk ʌp", "cụm động từ", "bịa ra, nghĩ ra (một câu chuyện)"),
}


def prepare_profile(source: Path, profile: Path, *, copy_progress: bool = True) -> None:
    if profile == source or source.is_relative_to(profile):
        raise ValueError("Web profile must be separate from desktop data")
    if profile.exists():
        if not profile.is_dir() or not (profile / "user_data.db").is_file():
            raise ValueError(f"Web profile is incomplete: {profile}")
        return

    profile.parent.mkdir(parents=True, exist_ok=True)
    desktop_db = source / "user_data.db"
    with TemporaryDirectory(prefix=".web-profile-", dir=profile.parent) as staging:
        staged = Path(staging) / "profile"
        staged.mkdir()
        with closing(sqlite3.connect(staged / "user_data.db")) as target:
            if copy_progress and desktop_db.is_file():
                uri = f"{desktop_db.as_uri()}?mode=ro"
                with closing(sqlite3.connect(uri, uri=True)) as original:
                    original.backup(target)
        old_settings = source / "settings.json"
        if copy_progress and old_settings.is_file():
            shutil.copyfile(old_settings, staged / "settings.json")
        try:
            staged.rename(profile)
        except OSError:
            if not (profile / "user_data.db").is_file():
                raise


def configure_web_storage() -> None:
    source = database.DATA_DIR.resolve()
    profile = Path(os.environ.get("BANHGAU_WEB_PROFILE", str(source / "web"))).resolve()
    if dictionary_path := os.getenv("BANHGAU_DICTIONARY_PATH"):
        database.DICTIONARY_DB_PATH = Path(dictionary_path).resolve()
    database.DICTIONARY_READ_ONLY = True
    with closing(database.get_dictionary_connection()) as conn:
        if conn.execute("SELECT rowid FROM dictionary LIMIT 1").fetchone() is None:
            raise RuntimeError("The configured dictionary is empty.")

    if database.uses_cloud_storage():
        tts.AUDIO_DIR = Path(os.getenv("BANHGAU_AUDIO_DIR", "/tmp/banhgau-audio"))
        tts.READ_ONLY_AUDIO_DIR = None
        return

    prepare_profile(source, profile, copy_progress=os.getenv("BANHGAU_WEB_EMPTY") != "1")
    database.USER_DB_PATH = profile / "user_data.db"
    settings.DATA_DIR = profile
    settings.SETTINGS_FILE = profile / "settings.json"
    tts.AUDIO_DIR = profile / "audio_cache"
    tts.READ_ONLY_AUDIO_DIR = source / "audio_cache"
    database.init_user_db()
    settings.initialize_web_sqlite_settings()


def seed_sample_words() -> int:
    now = datetime.now()
    now_iso = now.isoformat(timespec="seconds")
    candidates = [(dictionary.get_exact(word) or SAMPLE_DEFINITIONS.get(word), stage, days)
                  for word, stage, days in SAMPLES]
    added = 0
    with closing(database.get_user_connection()) as conn, conn:
        for entry, stage, days in candidates:
            if entry is None:
                continue
            due = now + timedelta(days=days)
            cursor = conn.execute(
                """
                INSERT INTO notebook (word, phonetic, pos, meaning_vi, level, added_date, next_review_date)
                VALUES (?, ?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING RETURNING id
                """,
                (entry.word, entry.phonetic, entry.pos, entry.meaning_vi, stage - 1,
                 now.date().isoformat(), due.date().isoformat()),
            )
            inserted = cursor.fetchone()
            if inserted is None:
                continue
            conn.execute(
                """
                INSERT INTO user_vocabulary
                    (word_id, stage, next_review_at, interval_days, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """, (inserted["id"], stage, due.isoformat(timespec="seconds"), days, now_iso, now_iso),
            )
            added += 1
    return added
