"""
settings.py
-----------
Quản lý cài đặt ôn tập. Bản web lưu cùng cơ sở dữ liệu với sổ tay.
"""

import json
import tempfile
from contextlib import closing
from pathlib import Path
from typing import Dict, Any

from app.database import DATA_DIR, get_user_connection, uses_cloud_storage

SETTINGS_FILE = DATA_DIR / "settings.json"
WEB_SQLITE_SETTINGS = False

LEGACY_STAGE_KEYS = (
    "stage_1_interval_min",
    "stage_2_interval_days",
    "stage_3_interval_days",
    "stage_4_interval_days",
    "stage_5_interval_days",
)
STAGE_MAX_DAYS = (1, 30, 60, 120, 365)
MINUTES_PER_UNIT = {"minute": 1, "hour": 60, "day": 1440}

DEFAULT_SETTINGS: Dict[str, Any] = {
    "downgrade_policy": "step_down",   # "step_down" (giảm 1 stage) hoặc "reset" (về stage 1)
    "stage_1_interval_min": 10,
    "stage_2_interval_days": 1,
    "stage_3_interval_days": 3,
    "stage_4_interval_days": 7,
    "stage_5_interval_days": 21,
    "auto_play_audio": True,
    "theme": "light",                  # "light" hoặc "dark"
    "session_batch_size": 20,          # Số từ ôn tập tối đa mỗi lượt (0 = tất cả)
}


def _read_settings_file() -> Dict[str, Any]:
    try:
        data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def initialize_web_sqlite_settings() -> None:
    """Import the local web profile's JSON settings once."""
    global WEB_SQLITE_SETTINGS
    with closing(get_user_connection()) as conn, conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS learner_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                preferences TEXT NOT NULL
            )
        """)
        if conn.execute("SELECT 1 FROM learner_settings WHERE id = 1").fetchone() is None:
            conn.execute(
                "INSERT INTO learner_settings (id, preferences) VALUES (1, ?) ON CONFLICT DO NOTHING",
                (json.dumps(_read_settings_file()),),
            )
    WEB_SQLITE_SETTINGS = True


def load_settings(conn=None) -> Dict[str, Any]:
    if not (uses_cloud_storage() or WEB_SQLITE_SETTINGS):
        return {**DEFAULT_SETTINGS, **_read_settings_file()}
    if conn is None:
        with closing(get_user_connection()) as connection:
            return load_settings(connection)
    row = conn.execute("SELECT preferences FROM learner_settings").fetchone()
    data = row["preferences"] if row else {}
    if isinstance(data, str):
        data = json.loads(data)
    return {**DEFAULT_SETTINGS, **data}


def stage_intervals(preferences: dict) -> list[dict]:
    stored = preferences.get("stage_intervals")
    intervals = []
    for index, key in enumerate(LEGACY_STAGE_KEYS):
        if isinstance(stored, list) and len(stored) == len(LEGACY_STAGE_KEYS):
            item = stored[index]
            if isinstance(item, dict):
                value, unit = item.get("value"), item.get("unit")
                if (type(value) is int and isinstance(unit, str) and unit in MINUTES_PER_UNIT
                        and 1 <= value <= max_interval_value(index, unit)):
                    intervals.append({"value": value, "unit": unit})
                    continue

        unit = "minute" if index == 0 else "day"
        value = preferences.get(key)
        if type(value) is not int or not 1 <= value <= max_interval_value(index, unit):
            value = DEFAULT_SETTINGS[key]
        intervals.append({"value": value, "unit": unit})
    return intervals


def max_interval_value(index: int, unit: str) -> int:
    return STAGE_MAX_DAYS[index] * MINUTES_PER_UNIT["day"] // MINUTES_PER_UNIT[unit]


def lock_schedule(conn) -> None:
    if uses_cloud_storage():
        # Serialize a learner's review and settings writes across web instances.
        conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(current_setting('banhgau.user_id'), 0))")
    else:
        conn.execute("BEGIN IMMEDIATE")


def save_settings(settings: Dict[str, Any], conn=None) -> None:
    if uses_cloud_storage() or WEB_SQLITE_SETTINGS:
        if conn is None:
            with closing(get_user_connection()) as connection, connection:
                save_settings(settings, connection)
            return
        encoded = json.dumps(settings)
        if uses_cloud_storage():
            conn.execute(
                "INSERT INTO learner_settings (preferences) VALUES (CAST(? AS jsonb)) "
                "ON CONFLICT (owner_id) DO UPDATE SET preferences = EXCLUDED.preferences",
                (encoded,),
            )
        else:
            conn.execute(
                "INSERT INTO learner_settings (id, preferences) VALUES (1, ?) "
                "ON CONFLICT (id) DO UPDATE SET preferences = EXCLUDED.preferences",
                (encoded,),
            )
        return
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=DATA_DIR, mode="w", encoding="utf-8", suffix=".json", delete=False
        ) as output:
            temporary = Path(output.name)
            json.dump(settings, output, indent=2, ensure_ascii=False)
        temporary.replace(SETTINGS_FILE)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
