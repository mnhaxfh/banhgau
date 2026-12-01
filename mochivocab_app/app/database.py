"""
database.py
------------
Quản lý kết nối SQLite duy nhất cho toàn app.

Có 2 file db tách biệt:
- data/dictionary.db  -> chỉ đọc, chứa bảng "dictionary" (FTS5), import 1 lần
                         bằng scripts/import_dictionary.py
- data/user_data.db   -> đọc/ghi, chứa "notebook" và "review_log"

Tách riêng để nếu sau này bạn cập nhật bộ từ điển mới, chỉ cần thay file
dictionary.db mà không đụng tới dữ liệu học tập của người dùng.
"""

import sqlite3
from pathlib import Path
from typing import Callable

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DICTIONARY_DB_PATH = DATA_DIR / "dictionary.db"
USER_DB_PATH = DATA_DIR / "user_data.db"
DICTIONARY_READ_ONLY = False
USER_CONNECTION_FACTORY: Callable | None = None


def get_dictionary_connection() -> sqlite3.Connection:
    """Kết nối tới db từ điển (read-only theo logic dùng, không ép uri=ro để đơn giản)."""
    if DICTIONARY_READ_ONLY:
        conn = sqlite3.connect(f"{DICTIONARY_DB_PATH.resolve().as_uri()}?mode=ro", uri=True)
    else:
        DICTIONARY_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(DICTIONARY_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def uses_cloud_storage() -> bool:
    return USER_CONNECTION_FACTORY is not None


def get_user_connection():
    """Kết nối tới db dữ liệu người dùng (notebook, review_log)."""
    if USER_CONNECTION_FACTORY is not None:
        return USER_CONNECTION_FACTORY()
    USER_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(USER_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_dictionary_db() -> None:
    """
    Tạo bảng dictionary dạng FTS5 (full text search) để tra từ tức thời.
    Chạy 1 lần khi setup, hoặc mỗi lần import_dictionary.py chạy lại từ đầu.
    """
    conn = get_dictionary_connection()
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS dictionary
        USING fts5(word, phonetic, pos, meaning_vi, tokenize='unicode61', prefix='2 3 4');
        """
    )
    conn.commit()
    conn.close()


def init_user_db() -> None:
    """Tạo bảng notebook, review_log, user_vocabulary và review_history nếu chưa tồn tại."""
    conn = get_user_connection()
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS notebook (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            word            TEXT NOT NULL UNIQUE,
            phonetic        TEXT,
            pos             TEXT,
            meaning_vi      TEXT,
            level           INTEGER NOT NULL DEFAULT 0,
            added_date      TEXT NOT NULL,
            next_review_date TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS review_log (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            word_id     INTEGER NOT NULL,
            review_date TEXT NOT NULL,
            quiz_type   TEXT NOT NULL,   -- 'typing' hoặc 'audio'
            is_correct  INTEGER NOT NULL,
            FOREIGN KEY (word_id) REFERENCES notebook (id)
        );

        -- Bảng 5 Memory Stages theo kiến trúc mới
        CREATE TABLE IF NOT EXISTS user_vocabulary (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id         INTEGER NOT NULL DEFAULT 1,
            word_id         INTEGER NOT NULL UNIQUE,
            stage           INTEGER NOT NULL DEFAULT 1,  -- 1 đến 5
            next_review_at  TEXT NOT NULL,
            last_review_at  TEXT,
            review_count    INTEGER NOT NULL DEFAULT 0,
            correct_count   INTEGER NOT NULL DEFAULT 0,
            wrong_count     INTEGER NOT NULL DEFAULT 0,
            streak          INTEGER NOT NULL DEFAULT 0,
            ease_factor     REAL NOT NULL DEFAULT 2.5,
            interval_days   REAL NOT NULL DEFAULT 0.0,
            created_at      TEXT NOT NULL,
            updated_at      TEXT NOT NULL,
            FOREIGN KEY (word_id) REFERENCES notebook (id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS review_history (
            id                  INTEGER PRIMARY KEY AUTOINCREMENT,
            user_vocabulary_id  INTEGER NOT NULL,
            stage_before        INTEGER NOT NULL,
            stage_after         INTEGER NOT NULL,
            question_type       TEXT NOT NULL,
            is_correct          INTEGER NOT NULL,
            response_time       REAL NOT NULL DEFAULT 0.0,
            reviewed_at         TEXT NOT NULL,
            FOREIGN KEY (user_vocabulary_id) REFERENCES user_vocabulary (id) ON DELETE CASCADE
        );

        CREATE INDEX IF NOT EXISTS idx_user_vocab_due
            ON user_vocabulary (user_id, next_review_at);
        CREATE INDEX IF NOT EXISTS idx_user_vocab_stage
            ON user_vocabulary (user_id, stage);
        CREATE INDEX IF NOT EXISTS idx_user_vocab_word
            ON user_vocabulary (word_id);
        CREATE INDEX IF NOT EXISTS idx_review_hist_vocab
            ON review_history (user_vocabulary_id);
        CREATE INDEX IF NOT EXISTS idx_review_hist_date
            ON review_history (reviewed_at);
        """
    )
    conn.commit()

    # Đồng bộ dữ liệu hiện có từ notebook sang user_vocabulary nếu chưa có
    _migrate_notebook_to_user_vocab(conn)
    conn.close()


def _migrate_notebook_to_user_vocab(conn: sqlite3.Connection) -> None:
    """Tự động đồng bộ các từ trong notebook sang user_vocabulary."""
    from datetime import datetime
    now_iso = datetime.now().isoformat(timespec="seconds")

    cursor = conn.cursor()
    # Tìm các từ trong notebook chưa có trong user_vocabulary
    unmigrated = cursor.execute(
        """
        SELECT n.id, n.level, n.added_date, n.next_review_date
        FROM notebook n
        LEFT JOIN user_vocabulary uv ON n.id = uv.word_id
        WHERE uv.id IS NULL
        """
    ).fetchall()

    for row in unmigrated:
        word_id = row["id"]
        level = row["level"]
        # level cũ 0..4 -> stage 1..5
        stage = min(5, max(1, level + 1))
        # Format next_review_at: nếu chỉ có ngày YYYY-MM-DD, chuyển thành YYYY-MM-DD 00:00:00
        n_date = row["next_review_date"] or now_iso[:10]
        if "T" not in n_date and " " not in n_date:
            next_review_at = f"{n_date}T00:00:00"
        else:
            next_review_at = n_date
        added_at = row["added_date"] or now_iso[:10]
        if "T" not in added_at and " " not in added_at:
            created_at = f"{added_at}T00:00:00"
        else:
            created_at = added_at

        cursor.execute(
            """
            INSERT OR IGNORE INTO user_vocabulary (
                user_id, word_id, stage, next_review_at, last_review_at,
                review_count, correct_count, wrong_count, streak,
                ease_factor, interval_days, created_at, updated_at
            ) VALUES (1, ?, ?, ?, NULL, 0, 0, 0, 0, 2.5, 0.0, ?, ?)
            """,
            (word_id, stage, next_review_at, created_at, now_iso),
        )
    conn.commit()


def init_all() -> None:
    """Gọi 1 lần lúc khởi động app để đảm bảo cả 2 db đã sẵn sàng."""
    init_dictionary_db()
    init_user_db()
