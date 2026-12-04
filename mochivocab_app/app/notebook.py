"""
notebook.py
-----------
CRUD cho sổ tay từ vựng của người dùng và quản lý UserVocabulary (5 Memory Stages).
Đảm bảo 100% tương thích ngược với API cũ của notebook.py.
"""

import random

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import List, Optional, Dict, Tuple

from app.database import get_user_connection, get_dictionary_connection, uses_cloud_storage
from app.dictionary import DictEntry
from app.models import UserVocabulary, ReviewHistoryRecord
from app import settings, srs


@dataclass
class NotebookEntry:
    id: int
    word: str
    phonetic: str
    pos: str
    meaning_vi: str
    level: int
    added_date: str
    next_review_date: str


# ============================================================================
# API CŨ ĐƯỢC GIỮ NGUYÊN VÀ MỞ RỘNG ĐỒNG BỘ VỚI USER_VOCABULARY
# ============================================================================

def add_word(entry: DictEntry) -> bool:
    """
    Thêm 1 từ từ điển vào sổ tay.
    Tự động khởi tạo ở Stage 1 trong user_vocabulary và level = 0 trong notebook.
    Trả về False nếu từ đã có sẵn trong sổ tay.
    """
    conn = get_user_connection()
    now = datetime.now()
    now_iso = now.isoformat(timespec="seconds")
    today_iso = now.date().isoformat()

    try:
        # 1. Thêm vào bảng notebook (bảng cũ)
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO notebook (word, phonetic, pos, meaning_vi, level, added_date, next_review_date)
            VALUES (?, ?, ?, ?, 0, ?, ?) ON CONFLICT DO NOTHING RETURNING id;
            """,
            (entry.word.strip().lower(), entry.phonetic, entry.pos, entry.meaning_vi, today_iso, today_iso),
        )
        inserted = cursor.fetchone()
        if inserted is None:
            return False
        word_id = inserted["id"]

        # 2. Thêm vào bảng user_vocabulary (bảng 5 Memory Stages mới)
        # Stage 1: từ mới, đến hạn ôn tập ngay lập tức
        cursor.execute(
            """
            INSERT INTO user_vocabulary (
                user_id, word_id, stage, next_review_at, last_review_at,
                review_count, correct_count, wrong_count, streak,
                ease_factor, interval_days, created_at, updated_at
            ) VALUES (1, ?, 1, ?, NULL, 0, 0, 0, 0, 2.5, 0.0, ?, ?);
            """,
            (word_id, now_iso, now_iso, now_iso),
        )

        conn.commit()
        return True
    except Exception:
        # Từ đã tồn tại trong sổ tay (UNIQUE constraint trên "word")
        return False
    finally:
        conn.close()


def remove_word(word_id: int) -> bool:
    """Xoá một từ khỏi notebook và user_vocabulary."""
    conn = get_user_connection()
    try:
        cursor = conn.cursor()
        # Tìm uv_id để xoá review_history liên quan
        uv_row = cursor.execute("SELECT id FROM user_vocabulary WHERE word_id = ?;", (word_id,)).fetchone()
        if uv_row:
            cursor.execute("DELETE FROM review_history WHERE user_vocabulary_id = ?;", (uv_row["id"],))
            cursor.execute("DELETE FROM user_vocabulary WHERE id = ?;", (uv_row["id"],))
        cursor.execute("DELETE FROM review_log WHERE word_id = ?;", (word_id,))
        cursor.execute("DELETE FROM notebook WHERE id = ?;", (word_id,))
        removed = cursor.rowcount > 0
        conn.commit()
        return removed
    finally:
        conn.close()


def get_all_words() -> list[NotebookEntry]:
    """Lấy toàn bộ từ trong notebook theo thứ tự thêm gần nhất."""
    conn = get_user_connection()
    try:
        rows = conn.execute("SELECT * FROM notebook ORDER BY id DESC;").fetchall()
    finally:
        conn.close()
    return [_row_to_entry(r) for r in rows]


def get_due_words() -> list[NotebookEntry]:
    """Lấy danh sách từ cần ôn tập hôm nay (theo API cũ)."""
    now_iso = datetime.now().isoformat(timespec="seconds")
    today_iso = date.today().isoformat()
    conn = get_user_connection()
    try:
        rows = conn.execute(
            """
            SELECT n.*
            FROM notebook n
            JOIN user_vocabulary uv ON n.id = uv.word_id
            WHERE uv.next_review_at <= ? OR n.next_review_date <= ?
            ORDER BY replace(uv.next_review_at, ' ', 'T') ASC, uv.id ASC;
            """,
            (now_iso, today_iso),
        ).fetchall()
    finally:
        conn.close()
    return [_row_to_entry(r) for r in rows]


def get_random_words_excluding(word_id: int, count: int) -> list[NotebookEntry]:
    """Lấy ngẫu nhiên các từ khác trong sổ tay, dùng làm đáp án nhiễu."""
    conn = get_user_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM notebook WHERE id != ? ORDER BY RANDOM() LIMIT ?;",
            (word_id, count),
        ).fetchall()
    finally:
        conn.close()
    return [_row_to_entry(r) for r in rows]


def submit_review_result(word_id: int, current_level: int, quiz_type: str, is_correct: bool) -> None:
    """Hàm ghi log ôn tập theo API cũ."""
    uv = get_user_vocab_by_word_id(word_id)
    if uv:
        submit_vocab_review(uv.id, is_correct=is_correct, question_type=quiz_type)
    else:
        # Fallback cập nhật notebook cũ nếu chưa có uv
        new_level, next_review_date = srs.next_state(current_level, is_correct)
        conn = get_user_connection()
        try:
            conn.execute(
                "UPDATE notebook SET level = ?, next_review_date = ? WHERE id = ?;",
                (new_level, next_review_date, word_id),
            )
            conn.execute(
                """
                INSERT INTO review_log (word_id, review_date, quiz_type, is_correct)
                VALUES (?, ?, ?, ?);
                """,
                (word_id, date.today().isoformat(), quiz_type, int(is_correct)),
            )
            conn.commit()
        finally:
            conn.close()


# ============================================================================
# CÁC HÀM MỚI CHO 5 MEMORY STAGES VÀ USER_VOCABULARY
# ============================================================================

def _row_to_user_vocab(row) -> UserVocabulary:
    return UserVocabulary(
        id=row["uv_id"],
        user_id=row["user_id"],
        word_id=row["word_id"],
        word=row["word"],
        phonetic=row["phonetic"] or "",
        pos=row["pos"] or "",
        meaning_vi=row["meaning_vi"] or "",
        stage=row["stage"],
        next_review_at=row["next_review_at"],
        last_review_at=row["last_review_at"],
        review_count=row["review_count"],
        correct_count=row["correct_count"],
        wrong_count=row["wrong_count"],
        streak=row["streak"],
        ease_factor=row["ease_factor"],
        interval_days=row["interval_days"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def get_user_vocab_by_word_id(word_id: int) -> Optional[UserVocabulary]:
    """Tìm UserVocabulary theo notebook word_id."""
    conn = get_user_connection()
    try:
        row = conn.execute(
            """
            SELECT uv.id as uv_id, uv.*, n.word, n.phonetic, n.pos, n.meaning_vi
            FROM user_vocabulary uv
            JOIN notebook n ON uv.word_id = n.id
            WHERE uv.word_id = ?;
            """,
            (word_id,),
        ).fetchone()
    finally:
        conn.close()
    return _row_to_user_vocab(row) if row else None


def get_user_vocabulary_by_id(uv_id: int) -> Optional[UserVocabulary]:
    """Tìm UserVocabulary theo user_vocabulary.id."""
    conn = get_user_connection()
    try:
        row = conn.execute(
            """
            SELECT uv.id as uv_id, uv.*, n.word, n.phonetic, n.pos, n.meaning_vi
            FROM user_vocabulary uv
            JOIN notebook n ON uv.word_id = n.id
            WHERE uv.id = ?;
            """,
            (uv_id,),
        ).fetchone()
    finally:
        conn.close()
    return _row_to_user_vocab(row) if row else None


def get_user_vocabularies(
    stage: Optional[int] = None,
    search_query: str = "",
    order_by: str = "due",
) -> List[UserVocabulary]:
    """
    Lấy danh sách UserVocabulary có lọc theo stage, tìm kiếm từ/nghĩa, và sắp xếp.
    order_by: 'due', 'stage', 'word', 'accuracy', 'recent'
    """
    conn = get_user_connection()
    params = []
    where_clauses = []

    if stage is not None and 1 <= stage <= 5:
        where_clauses.append("uv.stage = ?")
        params.append(stage)

    if search_query.strip():
        q = f"%{search_query.strip().lower()}%"
        where_clauses.append("(n.word LIKE ? OR n.meaning_vi LIKE ?)")
        params.extend([q, q])

    where_sql = f"WHERE {' AND '.join(where_clauses)}" if where_clauses else ""

    if order_by == "due":
        order_sql = "ORDER BY replace(uv.next_review_at, ' ', 'T') ASC, uv.id ASC"
    elif order_by == "stage":
        order_sql = "ORDER BY uv.stage ASC, uv.next_review_at ASC"
    elif order_by == "word":
        order_sql = "ORDER BY n.word ASC"
    elif order_by == "accuracy":
        order_sql = "ORDER BY (CAST(uv.correct_count AS FLOAT) / COALESCE(NULLIF(uv.review_count, 0), 1)) DESC"
    elif order_by == "recent":
        order_sql = "ORDER BY uv.created_at DESC"
    else:
        order_sql = "ORDER BY replace(uv.next_review_at, ' ', 'T') ASC, uv.id ASC"

    try:
        sql = f"""
            SELECT uv.id as uv_id, uv.*, n.word, n.phonetic, n.pos, n.meaning_vi
            FROM user_vocabulary uv
            JOIN notebook n ON uv.word_id = n.id
            {where_sql}
            {order_sql};
        """
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    return [_row_to_user_vocab(r) for r in rows]


def get_due_user_vocabularies(limit: Optional[int] = None, stage: Optional[int] = None) -> List[UserVocabulary]:
    """Lấy danh sách các từ vựng đã tới hạn ôn tập (next_review_at <= now)."""
    now_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_user_connection()
    params: List[object] = [now_iso]

    stage_clause = ""
    if stage is not None and 1 <= stage <= 5:
        stage_clause = "AND uv.stage = ?"
        params.append(stage)

    limit_clause = f"LIMIT {limit}" if limit else ""

    try:
        sql = f"""
            SELECT uv.id as uv_id, uv.*, n.word, n.phonetic, n.pos, n.meaning_vi
            FROM user_vocabulary uv
            JOIN notebook n ON uv.word_id = n.id
            WHERE replace(uv.next_review_at, ' ', 'T') <= ? {stage_clause}
            ORDER BY replace(uv.next_review_at, ' ', 'T') ASC, uv.id ASC
            {limit_clause};
        """
        rows = conn.execute(sql, params).fetchall()
    finally:
        conn.close()

    return [_row_to_user_vocab(r) for r in rows]


def get_next_review_at(stage: Optional[int] = None) -> Optional[datetime]:
    """Thời điểm ôn gần nhất trong tương lai, tính theo giờ địa phương."""
    now = datetime.now().isoformat(timespec="seconds")
    conn = get_user_connection()
    try:
        row = conn.execute(
            """
            SELECT MIN(replace(next_review_at, ' ', 'T')) AS next_at
            FROM user_vocabulary
            WHERE replace(next_review_at, ' ', 'T') > ? AND (CAST(? AS INTEGER) IS NULL OR stage = ?);
            """,
            (now, stage, stage),
        ).fetchone()
        return datetime.fromisoformat(row["next_at"]) if row["next_at"] else None
    finally:
        conn.close()


def review_wait_message(stage: Optional[int] = None) -> str:
    next_at = get_next_review_at(stage)
    if next_at:
        return f"Lần ôn tiếp theo: {next_at:%H:%M · %d/%m/%Y}."
    if stage is not None:
        return f"Chưa có từ nào cần ôn ở mốc {stage}."
    return "Hãy tra từ và thêm từ mới vào sổ tay để bắt đầu ôn."

def get_stage_counts() -> Dict[int, int]:
    """Đếm số lượng từ trong mỗi stage (1 đến 5)."""
    conn = get_user_connection()
    counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    try:
        rows = conn.execute(
            "SELECT stage, COUNT(*) as cnt FROM user_vocabulary GROUP BY stage;"
        ).fetchall()
        for r in rows:
            st = r["stage"]
            if st in counts:
                counts[st] = r["cnt"]
    finally:
        conn.close()
    return counts


def get_stage_due_counts() -> Dict[int, int]:
    """Đếm số từ tới hạn theo từng stage."""
    now_iso = datetime.now().isoformat(timespec="seconds")
    conn = get_user_connection()
    counts = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    try:
        rows = conn.execute(
            """
            SELECT stage, COUNT(*) as cnt
            FROM user_vocabulary
            WHERE replace(next_review_at, ' ', 'T') <= ?
            GROUP BY stage;
            """,
            (now_iso,),
        ).fetchall()
        for r in rows:
            st = r["stage"]
            if st in counts:
                counts[st] = r["cnt"]
    finally:
        conn.close()
    return counts


def reschedule_pending_reviews(conn, intervals: dict[int, timedelta], now: datetime) -> None:
    """Recalculate pending reviews for stages whose duration changed."""
    if not intervals:
        return
    now_iso = now.isoformat(timespec="seconds")
    vocabulary_updates = []
    notebook_updates = []
    cursor = conn.cursor()
    for stage, interval in intervals.items():
        rows = cursor.execute(
            """
            SELECT id, word_id, last_review_at FROM user_vocabulary
            WHERE stage = ? AND last_review_at IS NOT NULL AND replace(next_review_at, ' ', 'T') > ?
            """,
            (stage, now_iso),
        ).fetchall()
        interval_days = round(interval.total_seconds() / 86400, 4)
        for row in rows:
            last_review = row["last_review_at"]
            if len(last_review) <= 10:
                continue
            try:
                last = datetime.fromisoformat(last_review)
                if last.tzinfo is not None:
                    last = last.astimezone().replace(tzinfo=None)
                next_review = last + interval
            except (ValueError, OverflowError):
                continue
            vocabulary_updates.append((next_review.isoformat(timespec="seconds"), interval_days, now_iso, row["id"]))
            notebook_updates.append((next_review.date().isoformat(), row["word_id"]))

    cursor.executemany(
        "UPDATE user_vocabulary SET next_review_at = ?, interval_days = ?, updated_at = ? WHERE id = ?",
        vocabulary_updates,
    )
    cursor.executemany("UPDATE notebook SET next_review_date = ? WHERE id = ?", notebook_updates)


def submit_vocab_review(
    uv_id: int,
    is_correct: bool,
    question_type: str,
    response_time: float = 0.0,
    downgrade_policy: str = "step_down",
    *,
    expected_vocab: Optional[UserVocabulary] = None,
) -> Optional[UserVocabulary]:
    """
    Cập nhật kết quả ôn tập cho một từ:
    - Tính toán stage mới, next_review_at mới bằng srs.calculate_review_update
    - Ghi log vào review_history
    - Cập nhật user_vocabulary và đồng bộ sang notebook + review_log
    """
    cloud = uses_cloud_storage()
    conn = get_user_connection()
    try:
        settings.lock_schedule(conn)
        cursor = conn.cursor()
        lock = "FOR UPDATE OF uv" if cloud else ""
        row = cursor.execute(
            f"""
            SELECT uv.id AS uv_id, uv.*, n.word, n.phonetic, n.pos, n.meaning_vi
            FROM user_vocabulary uv JOIN notebook n ON uv.word_id = n.id
            WHERE uv.id = ? {lock};
            """,
            (uv_id,),
        ).fetchone()
        if row is None:
            return None

        current_uv = _row_to_user_vocab(row)
        now = datetime.now()
        if expected_vocab is not None and (
            current_uv.stage != expected_vocab.stage
            or current_uv.review_count != expected_vocab.review_count
            or current_uv.next_review_at != expected_vocab.next_review_at
            or not srs.is_due(current_uv.next_review_at, now)
        ):
            return None

        stage_before = current_uv.stage
        srs_res = srs.calculate_review_update(
            current_stage=stage_before,
            is_correct=is_correct,
            current_streak=current_uv.streak,
            ease_factor=current_uv.ease_factor,
            downgrade_policy=downgrade_policy,
            now=now,
            preferences=settings.load_settings(conn),
        )
        now_iso = now.isoformat(timespec="seconds")
        today_iso = now.date().isoformat()
        new_review_count = current_uv.review_count + 1
        new_correct_count = current_uv.correct_count + (1 if is_correct else 0)
        new_wrong_count = current_uv.wrong_count + (0 if is_correct else 1)

        # 1. Cập nhật user_vocabulary
        cursor.execute(
            """
            UPDATE user_vocabulary
            SET stage = ?,
                next_review_at = ?,
                last_review_at = ?,
                review_count = ?,
                correct_count = ?,
                wrong_count = ?,
                streak = ?,
                ease_factor = ?,
                interval_days = ?,
                updated_at = ?
            WHERE id = ?;
            """,
            (
                srs_res.new_stage,
                srs_res.next_review_at,
                now_iso,
                new_review_count,
                new_correct_count,
                new_wrong_count,
                srs_res.new_streak,
                srs_res.new_ease_factor,
                srs_res.interval_days,
                now_iso,
                uv_id,
            ),
        )

        # 2. Ghi review_history
        cursor.execute(
            """
            INSERT INTO review_history (
                user_vocabulary_id, stage_before, stage_after,
                question_type, is_correct, response_time, reviewed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (
                uv_id,
                stage_before,
                srs_res.new_stage,
                question_type,
                1 if is_correct else 0,
                response_time,
                now_iso,
            ),
        )

        # 3. Đồng bộ sang notebook và review_log cũ để tương thích hoàn toàn
        legacy_level = max(0, min(4, srs_res.new_stage - 1))
        legacy_next_date = srs_res.next_review_at[:10]
        cursor.execute(
            "UPDATE notebook SET level = ?, next_review_date = ? WHERE id = ?;",
            (legacy_level, legacy_next_date, current_uv.word_id),
        )
        cursor.execute(
            """
            INSERT INTO review_log (word_id, review_date, quiz_type, is_correct)
            VALUES (?, ?, ?, ?);
            """,
            (current_uv.word_id, today_iso, question_type, 1 if is_correct else 0),
        )

        conn.commit()
    finally:
        conn.close()

    return get_user_vocabulary_by_id(uv_id)


def get_distractors(
    target_word_id: int,
    count: int = 3,
    prefer_pos: str = "",
    *,
    exclude_word: str = "",
    exclude_phonetic: str = "",
) -> List[Dict[str, str]]:
    """Lấy lựa chọn thật, gộp các từ trùng sau khi chuẩn hóa."""
    distractors: List[Dict[str, str]] = []
    seen = {" ".join(exclude_word.casefold().split())}
    target_sound = exclude_phonetic.strip(" /[]").casefold()

    def add_rows(rows) -> None:
        for row in rows:
            word = row["word"].strip()
            key = " ".join(word.casefold().split())
            if key in seen or (target_sound and (row["phonetic"] or "").strip(" /[]").casefold() == target_sound):
                continue
            seen.add(key)
            distractors.append({
                "word": word,
                "pos": row["pos"] or "",
                "meaning_vi": row["meaning_vi"] or "",
            })
            if len(distractors) >= count:
                break

    if count <= 0:
        return []

    conn = get_user_connection()
    try:
        add_rows(conn.execute(
            """
            SELECT word, pos, meaning_vi, phonetic FROM notebook WHERE id != ?
            ORDER BY RANDOM() LIMIT ?;
            """,
            (target_word_id, count + 4),
        ))
    finally:
        conn.close()
    if len(distractors) >= count:
        return distractors

    conn = get_dictionary_connection()
    try:
        first = conn.execute("SELECT rowid FROM dictionary ORDER BY rowid LIMIT 1").fetchone()
        if first is None:
            return distractors
        last = conn.execute("SELECT rowid FROM dictionary ORDER BY rowid DESC LIMIT 1").fetchone()

        # Chọn một cửa sổ nhỏ theo rowid để tránh xáo trộn toàn bộ từ điển.
        start_id = random.randint(first[0], last[0])
        rows = []
        for operator, order in ((">=", "ASC"), ("<", "DESC")):
            rows.extend(conn.execute(
                f"""
                SELECT word, pos, meaning_vi, phonetic FROM dictionary
                WHERE rowid {operator} ? ORDER BY rowid {order} LIMIT ?;
                """,
                (start_id, max(32, count * 4)),
            ))
        random.shuffle(rows)
        if prefer_pos:
            pos = prefer_pos.casefold()
            rows.sort(key=lambda row: (row["pos"] or "").casefold() != pos)
        add_rows(rows)
    finally:
        conn.close()
    return distractors


def _row_to_entry(row) -> NotebookEntry:
    return NotebookEntry(
        id=row["id"],
        word=row["word"],
        phonetic=row["phonetic"] or "",
        pos=row["pos"] or "",
        meaning_vi=row["meaning_vi"] or "",
        level=row["level"],
        added_date=row["added_date"],
        next_review_date=row["next_review_date"],
    )
