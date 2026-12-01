"""
settings.py
-----------
Quản lý cài đặt ứng dụng: thời gian các stage, chính sách rớt cấp độ, âm thanh.
Lưu trữ vào file JSON trong thư mục data/settings.json.
"""

import json
import tempfile
from contextlib import closing
from pathlib import Path
from typing import Dict, Any

from app.database import DATA_DIR, get_user_connection, uses_cloud_storage

SETTINGS_FILE = DATA_DIR / "settings.json"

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


def load_settings() -> Dict[str, Any]:
    if uses_cloud_storage():
        with closing(get_user_connection()) as conn:
            row = conn.execute("SELECT preferences FROM learner_settings").fetchone()
        return {**DEFAULT_SETTINGS, **(row["preferences"] if row else {})}
    try:
        with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Gộp các key mặc định nếu thiếu
            merged = dict(DEFAULT_SETTINGS)
            merged.update(data)
            return merged
    except Exception:
        return dict(DEFAULT_SETTINGS)


def save_settings(settings: Dict[str, Any]) -> None:
    if uses_cloud_storage():
        with closing(get_user_connection()) as conn, conn:
            conn.execute(
                "INSERT INTO learner_settings (preferences) VALUES (CAST(? AS jsonb)) "
                "ON CONFLICT (owner_id) DO UPDATE SET preferences = EXCLUDED.preferences",
                (json.dumps(settings),),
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
