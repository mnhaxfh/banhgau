"""
import_from_source_db.py
-------------------------
Import từ file dict.db dạng "av / va" (Anh-Việt / Việt-Anh) sang
data/dictionary.db (bảng FTS5 mà app dùng).

Đây là định dạng phổ biến của các bộ convert VNEDICT/EVBS trôi nổi trên
GitHub: 2 bảng "av" (word, html, description, pronounce) và "va" tương tự
theo chiều Việt-Anh.

CÁCH DÙNG:
    python scripts/import_from_source_db.py path/to/dict.db
    python scripts/import_from_source_db.py path/to/dict.db --table va   (nếu muốn import chiều Việt-Anh)

Logic tách pos / meaning từ cột "description":
    - description thường có dạng "danh từ, ...: nghĩa tiếng Việt"
      -> tách tại dấu ':' đầu tiên: phần trước là pos, phần sau là meaning.
    - Nếu không có dấu ':' (khoảng 46% bản ghi, thường là từ tham chiếu kiểu
      "xem allegoric" hoặc entry rất ngắn) -> để pos rỗng, lấy nguyên
      description làm meaning.
    - Nếu description rỗng -> vẫn import word (phonetic vẫn có ích), meaning để trống.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import init_dictionary_db, get_dictionary_connection  # noqa: E402


def split_pos_meaning(description: str) -> tuple[str, str]:
    if not description:
        return "", ""
    if ":" in description:
        pos, meaning = description.split(":", 1)
        return pos.strip(), meaning.strip()
    return "", description.strip()


def import_from_source_db(source_path: str, table: str = "av") -> None:
    if table not in ("av", "va"):
        raise ValueError('table phải là "av" (Anh-Việt) hoặc "va" (Việt-Anh)')

    src_conn = sqlite3.connect(source_path)
    src_conn.row_factory = sqlite3.Row

    init_dictionary_db()
    dst_conn = get_dictionary_connection()

    inserted = 0
    empty_desc = 0

    cursor = src_conn.execute(f"SELECT word, description, pronounce FROM {table};")
    for row in cursor:
        word = (row["word"] or "").strip().lstrip("\ufeff").lower()
        if not word:
            continue

        pos, meaning = split_pos_meaning(row["description"] or "")
        if not meaning:
            empty_desc += 1

        phonetic = (row["pronounce"] or "").strip()

        dst_conn.execute(
            "INSERT INTO dictionary (word, phonetic, pos, meaning_vi) VALUES (?, ?, ?, ?);",
            (word, phonetic, pos, meaning),
        )
        inserted += 1

        if inserted % 10000 == 0:
            dst_conn.commit()
            print(f"  Đã import {inserted} từ...")

    dst_conn.commit()
    dst_conn.close()
    src_conn.close()

    print(f"\nHoàn tất: {inserted} từ đã import từ bảng '{table}'.")
    print(f"({empty_desc} từ không có nghĩa tiếng Việt rõ ràng — thường là entry tham chiếu kiểu 'xem X')")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Cách dùng: python scripts/import_from_source_db.py path/to/dict.db [--table av|va]")
        sys.exit(1)

    source = sys.argv[1]
    table_name = "av"
    if "--table" in sys.argv:
        idx = sys.argv.index("--table")
        table_name = sys.argv[idx + 1]

    import_from_source_db(source, table_name)
