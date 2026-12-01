"""
models.py
---------
Định nghĩa các Data Models, Enums và Types cho ứng dụng học từ vựng 5 Memory Stages.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List, Dict, Any


class Stage(int, Enum):
    STAGE_1 = 1  # New / Làm quen
    STAGE_2 = 2  # Recognition / Nhận biết
    STAGE_3 = 3  # Recall / Ghi nhớ
    STAGE_4 = 4  # Contextual Recall / Ngữ cảnh
    STAGE_5 = 5  # Mastery / Thành thạo


@dataclass(frozen=True)
class StageConfig:
    stage: int
    name: str
    title: str
    description: str
    color_hex: str
    bg_hex: str
    border_hex: str
    interval_display: str


STAGE_CONFIGS: Dict[int, StageConfig] = {
    1: StageConfig(
        stage=1,
        name="New",
        title="Stage 1 - Từ mới",
        description="Làm quen mặt chữ, phát âm và nghĩa cơ bản",
        color_hex="#64748B",       # Slate
        bg_hex="#F1F5F9",
        border_hex="#CBD5E1",
        interval_display="10 phút"
    ),
    2: StageConfig(
        stage=2,
        name="Recognition",
        title="Stage 2 - Nhận biết",
        description="Điền từ tiếng Anh theo nghĩa và chữ cái đầu",
        color_hex="#2563EB",       # Blue
        bg_hex="#EFF6FF",
        border_hex="#BFDBFE",
        interval_display="1 ngày"
    ),
    3: StageConfig(
        stage=3,
        name="Recall",
        title="Stage 3 - Ghi nhớ",
        description="Nghe phát âm và chọn từ tiếng Anh tương ứng",
        color_hex="#7C3AED",       # Purple
        bg_hex="#F5F3FF",
        border_hex="#DDD6FE",
        interval_display="3 ngày"
    ),
    4: StageConfig(
        stage=4,
        name="Contextual",
        title="Stage 4 - Ngữ cảnh",
        description="Điền từ đúng vào câu, phân biệt từ vựng trong văn cảnh",
        color_hex="#D97706",       # Amber
        bg_hex="#FFFBEB",
        border_hex="#FDE68A",
        interval_display="7 ngày"
    ),
    5: StageConfig(
        stage=5,
        name="Mastery",
        title="Stage 5 - Thành thạo",
        description="Tự gõ từ tiếng Anh chỉ dựa vào nghĩa tiếng Việt",
        color_hex="#059669",       # Emerald
        bg_hex="#ECFDF5",
        border_hex="#A7F3D0",
        interval_display="21 ngày"
    ),
}


class QuestionType(str, Enum):
    FLASHCARD = "flashcard"
    MULTIPLE_CHOICE = "multiple_choice"
    TYPING = "typing"
    LISTENING = "listening"
    CONTEXT = "context"
    ACTIVE_RECALL = "active_recall"


@dataclass
class UserVocabulary:
    id: int
    user_id: int
    word_id: int
    word: str
    phonetic: str
    pos: str
    meaning_vi: str
    stage: int
    next_review_at: str
    last_review_at: Optional[str]
    review_count: int
    correct_count: int
    wrong_count: int
    streak: int
    ease_factor: float
    interval_days: float
    created_at: str
    updated_at: str


@dataclass
class ReviewHistoryRecord:
    id: int
    user_vocabulary_id: int
    stage_before: int
    stage_after: int
    question_type: str
    is_correct: bool
    response_time: float
    reviewed_at: str


@dataclass
class Question:
    question_type: QuestionType
    vocab: UserVocabulary
    prompt: str
    prompt_sub: str = ""
    options: List[str] = field(default_factory=list)
    correct_answer: str = ""
    hint: str = ""
    audio_word: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SessionSummary:
    total_words: int
    reviewed_count: int
    correct_count: int
    wrong_count: int
    accuracy: float
    words_up: int
    words_down: int
    avg_response_time: float
    needs_practice: List[UserVocabulary] = field(default_factory=list)
    skipped_count: int = 0
