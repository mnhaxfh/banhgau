"""
stats.py
--------
Cung cấp các số liệu thống kê học tập, phân bố 5 Memory Stages, độ chính xác,
lịch sử ôn tập và các từ cần chú ý.
"""

from dataclasses import dataclass, field
from datetime import datetime, date, timedelta
from typing import Dict, List, Tuple, Any

from app.database import get_user_connection
from app.models import STAGE_CONFIGS, UserVocabulary
from app import notebook


@dataclass
class OverallStats:
    total_vocab: int
    words_due_today: int
    words_learned: int       # Stage >= 2
    words_mastered: int      # Stage 5
    stage_counts: Dict[int, int]
    stage_due_counts: Dict[int, int]
    learning_streak_days: int
    total_reviews_count: int
    overall_accuracy: float
    avg_response_time: float
    reviews_today: int


@dataclass
class QuestionTypeStat:
    question_type: str
    total_count: int
    correct_count: int
    accuracy: float


@dataclass
class DayActivityStat:
    day_str: str          # YYYY-MM-DD
    day_label: str        # e.g. "T2 28/09"
    review_count: int
    correct_count: int


def get_overall_stats() -> OverallStats:
    """Tổng hợp toàn bộ chỉ số học tập chính của người dùng."""
    now = datetime.now()
    now_iso = now.isoformat(timespec="seconds")
    today_iso = now.date().isoformat()

    stage_counts = notebook.get_stage_counts()
    stage_due_counts = notebook.get_stage_due_counts()
    total_vocab = sum(stage_counts.values())
    words_due_today = sum(stage_due_counts.values())
    words_learned = sum(stage_counts.get(s, 0) for s in [2, 3, 4, 5])
    words_mastered = stage_counts.get(5, 0)

    conn = get_user_connection()
    try:
        # Tổng số lượt review và số câu đúng trong review_history
        hist_row = conn.execute(
            """
            SELECT
                COUNT(*) as total_reviews,
                SUM(is_correct) as total_correct,
                AVG(response_time) as avg_resp
            FROM review_history;
            """
        ).fetchone()

        total_reviews = hist_row["total_reviews"] or 0
        total_correct = hist_row["total_correct"] or 0
        avg_resp = hist_row["avg_resp"] or 0.0

        if total_reviews > 0:
            overall_accuracy = (total_correct / total_reviews) * 100.0
        else:
            # Fallback nếu review_history trống nhưng có review_log cũ
            log_row = conn.execute(
                "SELECT COUNT(*) as cnt, SUM(is_correct) as cor FROM review_log;"
            ).fetchone()
            log_cnt = log_row["cnt"] or 0
            log_cor = log_row["cor"] or 0
            total_reviews = log_cnt
            overall_accuracy = (log_cor / log_cnt * 100.0) if log_cnt > 0 else 0.0

        # Số từ đã ôn trong ngày hôm nay
        today_row = conn.execute(
            """
            SELECT COUNT(*) as today_cnt
            FROM review_history
            WHERE reviewed_at LIKE ?;
            """,
            (f"{today_iso}%",),
        ).fetchone()
        reviews_today = today_row["today_cnt"] or 0

        # Tính chuỗi ngày học liên tục (streak)
        streak_days = _calculate_streak_days(conn)

    finally:
        conn.close()

    return OverallStats(
        total_vocab=total_vocab,
        words_due_today=words_due_today,
        words_learned=words_learned,
        words_mastered=words_mastered,
        stage_counts=stage_counts,
        stage_due_counts=stage_due_counts,
        learning_streak_days=streak_days,
        total_reviews_count=total_reviews,
        overall_accuracy=round(overall_accuracy, 1),
        avg_response_time=round(avg_resp, 1),
        reviews_today=reviews_today,
    )


def _calculate_streak_days(conn) -> int:
    """Tính số ngày học tập liên tiếp kết thúc vào hôm nay hoặc hôm qua."""
    rows = conn.execute(
        """
        SELECT DISTINCT substr(reviewed_at, 1, 10) as rev_day
        FROM review_history
        UNION
        SELECT DISTINCT review_date as rev_day
        FROM review_log
        ORDER BY rev_day DESC;
        """
    ).fetchall()

    if not rows:
        return 0

    dates = set(r["rev_day"] for r in rows if r["rev_day"])
    today = date.today()

    streak = 0
    check_date = today
    if today.isoformat() not in dates:
        # Nếu hôm nay chưa học, kiểm tra xem hôm qua có học không
        check_date = today - timedelta(days=1)
        if check_date.isoformat() not in dates:
            return 0

    while check_date.isoformat() in dates:
        streak += 1
        check_date -= timedelta(days=1)

    return streak


def get_question_type_stats() -> List[QuestionTypeStat]:
    """Thống kê tỷ lệ chính xác theo từng dạng bài tập."""
    conn = get_user_connection()
    results = []
    try:
        rows = conn.execute(
            """
            SELECT
                question_type,
                COUNT(*) as total_cnt,
                SUM(is_correct) as correct_cnt
            FROM review_history
            GROUP BY question_type
            ORDER BY total_cnt DESC;
            """
        ).fetchall()
        for r in rows:
            qtype = r["question_type"]
            total = r["total_cnt"] or 0
            correct = r["correct_cnt"] or 0
            acc = (correct / total * 100.0) if total > 0 else 0.0
            results.append(
                QuestionTypeStat(
                    question_type=qtype,
                    total_count=total,
                    correct_count=correct,
                    accuracy=round(acc, 1),
                )
            )
    finally:
        conn.close()
    return results


def get_recent_daily_activity(days_count: int = 7) -> List[DayActivityStat]:
    """Lấy số lượt ôn tập trong N ngày gần nhất để vẽ biểu đồ hoạt động."""
    conn = get_user_connection()
    today = date.today()
    stats = []

    try:
        for i in range(days_count - 1, -1, -1):
            d = today - timedelta(days=i)
            d_iso = d.isoformat()
            weekday_str = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"][d.weekday()]
            label = f"{weekday_str} {d.strftime('%d/%m')}"

            row = conn.execute(
                """
                SELECT COUNT(*) as cnt, SUM(is_correct) as cor
                FROM review_history
                WHERE substr(reviewed_at, 1, 10) = ?;
                """,
                (d_iso,),
            ).fetchone()

            cnt = row["cnt"] or 0
            cor = row["cor"] or 0
            stats.append(
                DayActivityStat(
                    day_str=d_iso,
                    day_label=label,
                    review_count=cnt,
                    correct_count=cor,
                )
            )
    finally:
        conn.close()
    return stats


def get_hardest_words(limit: int = 5) -> List[UserVocabulary]:
    """Lấy các từ người dùng hay trả lời sai nhất (cần luyện thêm)."""
    conn = get_user_connection()
    try:
        rows = conn.execute(
            """
            SELECT uv.id as uv_id, uv.*, n.word, n.phonetic, n.pos, n.meaning_vi
            FROM user_vocabulary uv
            JOIN notebook n ON uv.word_id = n.id
            WHERE uv.wrong_count > 0
            ORDER BY uv.wrong_count DESC, (CAST(uv.wrong_count AS FLOAT) / COALESCE(NULLIF(uv.review_count, 0), 1)) DESC
            LIMIT ?;
            """,
            (limit,),
        ).fetchall()
        return [notebook._row_to_user_vocab(r) for r in rows]
    finally:
        conn.close()
