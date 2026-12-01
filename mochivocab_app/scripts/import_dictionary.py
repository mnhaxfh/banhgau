"""
import_dictionary.py
---------------------
Import bộ từ điển Anh-Việt mã nguồn mở vào data/dictionary.db.

CÁCH DÙNG:
    python scripts/import_dictionary.py path/to/dictionary_source.txt

ĐỊNH DẠNG FILE ĐẦU VÀO MÀ SCRIPT NÀY MONG ĐỢI (tab-separated, 1 dòng = 1 từ):
    word<TAB>phonetic<TAB>pos<TAB>meaning_vi

Ví dụ 1 dòng:
    apple	/ˈæpəl/	n	quả táo

GHI CHÚ VỀ NGUỒN DỮ LIỆU:
    Bộ từ điển Anh-Việt mở phổ biến nhất là VNEDICT / EVBS của Hồ Ngọc Đức.
    Có nhiều repo GitHub đã convert bộ này sang định dạng StarDict (.dict/.idx)
    hoặc text thuần. Nếu bạn tải được bản StarDict thay vì text tab-separated,
    báo lại để mình viết thêm 1 hàm parse riêng cho định dạng đó — cấu trúc
    file StarDict (.ifo/.idx/.dict) khác với text nên cần script convert riêng.

    Nếu file bạn tải về có cấu trúc cột khác (ví dụ không có "pos", hoặc
    phonetic để trống), chỉnh lại phần "parse_line" bên dưới cho khớp.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import init_dictionary_db, get_dictionary_connection  # noqa: E402


def parse_line(line: str) -> tuple[str, str, str, str] | None:
    """Tách 1 dòng text thành (word, phonetic, pos, meaning_vi). Trả None nếu dòng không hợp lệ."""
    line = line.rstrip("\n")
    if not line.strip():
        return None

    parts = line.split("\t")
    if len(parts) < 4:
        # Dòng thiếu cột -> bỏ qua, không làm chết cả quá trình import
        return None

    word, phonetic, pos, meaning_vi = parts[0], parts[1], parts[2], parts[3]
    return word.strip().lower(), phonetic.strip(), pos.strip(), meaning_vi.strip()


def import_file(source_path: str) -> None:
    init_dictionary_db()
    conn = get_dictionary_connection()

    inserted = 0
    skipped = 0

    with open(source_path, "r", encoding="utf-8") as f:
        for line in f:
            parsed = parse_line(line)
            if parsed is None:
                skipped += 1
                continue

            word, phonetic, pos, meaning_vi = parsed
            conn.execute(
                "INSERT INTO dictionary (word, phonetic, pos, meaning_vi) VALUES (?, ?, ?, ?);",
                (word, phonetic, pos, meaning_vi),
            )
            inserted += 1

            if inserted % 5000 == 0:
                conn.commit()
                print(f"  Đã import {inserted} từ...")

    conn.commit()
    conn.close()

    print(f"\nHoàn tất: {inserted} từ đã import, {skipped} dòng bị bỏ qua (sai định dạng).")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Cách dùng: python scripts/import_dictionary.py path/to/dictionary_source.txt")
        sys.exit(1)

    import_file(sys.argv[1])
