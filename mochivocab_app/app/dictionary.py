"""
dictionary.py
-------------
Tra từ trong dictionary.db (bảng FTS5, chỉ đọc).
"""

from dataclasses import dataclass, field
from app.database import get_dictionary_connection


@dataclass
class DictEntry:
    word: str
    phonetic: str
    pos: str
    meaning_vi: str
    entry_id: int | None = field(default=None, compare=False)


def _entry(row) -> DictEntry:
    return DictEntry(
        word=row["word"], phonetic=row["phonetic"] or "", pos=row["pos"] or "",
        meaning_vi=row["meaning_vi"] or "", entry_id=row["rowid"],
    )


def search_word(query: str, limit: int = 20) -> list[DictEntry]:
    """
    Tìm từ khớp chính xác hoặc gần đúng (prefix match) trong từ điển.
    Dùng cú pháp FTS5: "word*" để match prefix.
    """
    query = query.strip().lower()
    if not any(char.isalnum() for char in query):
        return []

    # Quote phrases and punctuation so input is treated as text by FTS5.
    match_query = 'word:"' + query.replace('"', '""') + '"*'

    conn = get_dictionary_connection()
    try:
        # Column filter "word:" giới hạn tìm kiếm chỉ trong cột "word",
        # tránh việc match nhầm vào nội dung nghĩa tiếng Việt (cột meaning_vi).
        rows = conn.execute(
            """
            SELECT rowid, word, phonetic, pos, meaning_vi
            FROM dictionary
            WHERE dictionary MATCH ?
            ORDER BY
                (word = ?) DESC,   -- từ khớp chính xác lên đầu
                length(word) ASC,  -- rồi tới từ ngắn (gần đúng hơn)
                rank
            LIMIT ?;
            """,
            (match_query, query, limit),
        ).fetchall()
    finally:
        conn.close()

    return [_entry(row) for row in rows]


def get_exact(word: str) -> DictEntry | None:
    """Lấy đúng 1 từ (dùng khi cần load lại thông tin để thêm vào sổ tay)."""
    conn = get_dictionary_connection()
    try:
        row = conn.execute(
            "SELECT rowid, word, phonetic, pos, meaning_vi FROM dictionary WHERE word = ? LIMIT 1;",
            (word.strip().lower(),),
        ).fetchone()
    finally:
        conn.close()

    return _entry(row) if row is not None else None


def get_entry(entry_id: int) -> DictEntry | None:
    conn = get_dictionary_connection()
    try:
        row = conn.execute(
            "SELECT rowid, word, phonetic, pos, meaning_vi FROM dictionary WHERE rowid = ?",
            (entry_id,),
        ).fetchone()
    finally:
        conn.close()
    return _entry(row) if row is not None else None
