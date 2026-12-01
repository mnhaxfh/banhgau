"""
srs.py
------
Spaced Repetition System (SRS) với 5 Memory Stages.

Stage 1: 10 phút (Làm quen / Từ mới)
Stage 2: 1 ngày   (Nhận biết)
Stage 3: 3 ngày   (Ghi nhớ)
Stage 4: 7 ngày   (Ngữ cảnh)
Stage 5: 21 ngày  (Thành thạo)

Cơ chế thăng / giáng stage:
- Trả lời đúng: Stage n -> min(n + 1, 5)
- Trả lời sai : Stage n -> max(1, n - 1) (hoặc reset về 1 tuỳ config downgrade_policy)
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple

from app.settings import load_settings


# Cấu hình khoảng cách ôn tập cho từng Stage (tính bằng số ngày hoặc phân số ngày)
DEFAULT_STAGE_INTERVALS: Dict[int, timedelta] = {
    1: timedelta(minutes=10),
    2: timedelta(days=1),
    3: timedelta(days=3),
    4: timedelta(days=7),
    5: timedelta(days=21),
}

# Tên và mô tả các cấp độ bộ nhớ
MEMORY_STAGES = 5
MIN_STAGE = 1
MAX_STAGE = 5


@dataclass
class SrsUpdateResult:
    new_stage: int
    next_review_at: str
    interval_days: float
    new_streak: int
    new_ease_factor: float


def get_stage_interval(stage: int, preferences: dict | None = None) -> timedelta:
    """Lấy khoảng cách thời gian ôn tập cho một stage cụ thể."""
    default = DEFAULT_STAGE_INTERVALS.get(stage, timedelta(days=1))
    unit = "min" if stage == 1 else "days"
    settings = load_settings() if preferences is None else preferences
    value = settings.get(f"stage_{stage}_interval_{unit}")
    max_value = {1: 1440, 2: 30, 3: 60, 4: 120, 5: 365}.get(stage, 0)
    if type(value) is not int or not 1 <= value <= max_value:
        return default
    return timedelta(minutes=value) if stage == 1 else timedelta(days=value)


def calculate_review_update(
    current_stage: int,
    is_correct: bool,
    current_streak: int = 0,
    ease_factor: float = 2.5,
    downgrade_policy: str = "step_down",
    *,
    now: Optional[datetime] = None,
    preferences: dict | None = None,
) -> SrsUpdateResult:
    """
    Tính toán stage mới, thời gian ôn tập tiếp theo, streak và ease factor.

    :param current_stage: Stage hiện tại (1..5)
    :param is_correct: True nếu trả lời đúng, False nếu sai
    :param current_streak: Chuỗi trả lời đúng liên tiếp hiện tại
    :param ease_factor: Hệ số dễ/khó (chuẩn bị cho SM-2 nếu mở rộng)
    :param downgrade_policy: "step_down" (giảm 1 stage) hoặc "reset" (về stage 1)
    """
    current_stage = max(MIN_STAGE, min(MAX_STAGE, current_stage))

    if is_correct:
        new_stage = min(MAX_STAGE, current_stage + 1)
        new_streak = current_streak + 1
        new_ease_factor = min(3.0, ease_factor + 0.1)
    else:
        if downgrade_policy == "reset":
            new_stage = MIN_STAGE
        else:
            # step_down: giảm 1 stage, tối thiểu là 1
            new_stage = max(MIN_STAGE, current_stage - 1)
        new_streak = 0
        new_ease_factor = max(1.3, ease_factor - 0.2)

    interval = get_stage_interval(new_stage, preferences)
    now = now if now is not None else datetime.now()
    next_time = now + interval

    next_review_iso = next_time.isoformat(timespec="seconds")
    interval_days = interval.total_seconds() / 86400.0

    return SrsUpdateResult(
        new_stage=new_stage,
        next_review_at=next_review_iso,
        interval_days=round(interval_days, 4),
        new_streak=new_streak,
        new_ease_factor=round(new_ease_factor, 2),
    )


def is_due(next_review_at_iso: str, now: Optional[datetime] = None) -> bool:
    """Kiểm tra một từ đã đến hạn ôn tập chưa."""
    if not next_review_at_iso:
        return True
    try:
        target = datetime.fromisoformat(next_review_at_iso)
        return target <= (now if now is not None else datetime.now(target.tzinfo))
    except ValueError:
        return True


# ============================================================================
# CÁC HÀM TƯƠNG THÍCH NGƯỢC VỚI CODE CŨ
# ============================================================================

INTERVAL_DAYS_LEGACY = {
    0: 1,
    1: 2,
    2: 4,
    3: 7,
    4: 15,
}
MAX_LEVEL_LEGACY = 4
MIN_LEVEL_LEGACY = 0


def next_state(current_level: int, is_correct: bool) -> Tuple[int, str]:
    """Hàm tương thích ngược với code srs cũ (level 0..4)."""
    # Chuyển đổi level 0..4 thành stage 1..5
    stage = current_level + 1
    res = calculate_review_update(stage, is_correct)
    legacy_level = res.new_stage - 1
    # Trả về ngày theo định dạng date iso
    date_str = res.next_review_at[:10]
    return legacy_level, date_str


def is_due_today(next_review_date_iso: str) -> bool:
    """Hàm tương thích ngược với code cũ."""
    return is_due(next_review_date_iso)
