"""Sinh bài ôn theo mốc và ghi kết quả của từng câu đã hoàn thành."""

import random
import re
import string
import time
from collections import deque
from pathlib import Path
from typing import List, Optional, Tuple

from app import notebook
from app.examples_data import EXAMPLES
from app.models import Question, QuestionType, SessionSummary, Stage, UserVocabulary


QUESTION_BY_STAGE = {
    Stage.STAGE_1: QuestionType.FLASHCARD,
    Stage.STAGE_2: QuestionType.TYPING,
    Stage.STAGE_3: QuestionType.LISTENING,
    Stage.STAGE_4: QuestionType.CONTEXT,
    Stage.STAGE_5: QuestionType.ACTIVE_RECALL,
}


def normalize_answer(text: str) -> str:
    text = text.casefold().replace("’", "'")
    return re.sub(r"\s+", " ", text).strip(string.whitespace + string.punctuation)


def evaluate_typing_answer(expected_word: str, user_answer: str) -> bool:
    answer = normalize_answer(user_answer)
    return bool(answer) and answer == normalize_answer(expected_word)


def build_typing_hint(word: str) -> str:
    masked_word = word[:1].upper() + "".join(
        "_" if char.isalnum() else char for char in word[1:]
    )
    return "   ".join(" ".join(part) for part in masked_word.split())


class ReviewEngine:
    @staticmethod
    def select_question_type(vocab: UserVocabulary) -> QuestionType:
        return QUESTION_BY_STAGE[vocab.stage]

    @staticmethod
    def get_word_image_path(word: str) -> Optional[str]:
        """Tìm đường dẫn ảnh minh hoạ nếu có trong data/images hoặc app/assets/images."""
        safe = word.strip().lower().replace(" ", "_")
        from app.database import DATA_DIR
        if Path(safe).name != safe or ":" in safe:
            return None
        search_dirs = [
            DATA_DIR / "images",
            Path(__file__).resolve().parent / "assets" / "images",
        ]
        for d in search_dirs:
            for ext in [".png", ".jpg", ".jpeg", ".webp"]:
                p = d / f"{safe}{ext}"
                if p.exists():
                    return str(p)
        return None

    @staticmethod
    def generate_question(vocab: UserVocabulary) -> Question:
        question_type = ReviewEngine.select_question_type(vocab)
        word = vocab.word.strip()
        pos = f"({vocab.pos.strip()})" if vocab.pos.strip() else ""
        known_example = EXAMPLES.get(word.casefold(), {})
        question = Question(
            question_type=question_type,
            vocab=vocab,
            prompt=vocab.meaning_vi.strip(),
            correct_answer=word,
            metadata={
                "example": known_example.get("sentence", ""),
                "image_path": ReviewEngine.get_word_image_path(word),
            },
        )

        if question_type == QuestionType.FLASHCARD:
            question.prompt = word
            question.prompt_sub = vocab.phonetic
            question.audio_word = word
        elif question_type == QuestionType.TYPING:
            question.hint = build_typing_hint(word)
        elif question_type == QuestionType.LISTENING:
            question.prompt = "Nghe và chọn từ đúng"
            question.audio_word = word
            question.options = [word]
            seen = {normalize_answer(word), ""}
            for record in notebook.get_distractors(
                vocab.word_id,
                count=8,
                prefer_pos=vocab.pos,
                exclude_word=word,
                exclude_phonetic=vocab.phonetic,
            ):
                distractor = record["word"]
                normalized = normalize_answer(distractor)
                if normalized in seen:
                    continue
                question.options.append(distractor)
                seen.add(normalized)
                if len(question.options) == 4:
                    break
            random.shuffle(question.options)
        elif question_type == QuestionType.CONTEXT:
            cloze = known_example.get("cloze", "")
            if cloze.count("______") == 1:
                question.prompt = cloze
                question.prompt_sub = f"Gợi ý: {vocab.meaning_vi.strip()}"
                question.correct_answer = known_example.get("answer", word)
            else:
                question.prompt_sub = f"{pos} Chưa có câu ví dụ. Điền từ theo nghĩa.".strip()

        return question


class ReviewSessionManager:
    def __init__(self, vocab_list: List[UserVocabulary], downgrade_policy: str = "step_down"):
        self.queue = deque(vocab_list)
        self.total_initial = len(vocab_list)
        self.downgrade_policy = downgrade_policy
        self.current_vocab: Optional[UserVocabulary] = None
        self.current_question: Optional[Question] = None
        self.current_index = 0
        self.question_start_time = 0.0
        self.reviewed_count = 0
        self.correct_count = 0
        self.wrong_count = 0
        self.words_up = 0
        self.words_down = 0
        self.response_times: List[float] = []
        self.needs_practice: List[UserVocabulary] = []
        self.skipped_ids: set[int] = set()

    def has_next(self) -> bool:
        return bool(self.queue)

    def next_question(self) -> Optional[Question]:
        if not self.queue:
            return None
        self.current_vocab = self.queue.popleft()
        self.current_index += 1
        self.current_question = ReviewEngine.generate_question(self.current_vocab)
        self.question_start_time = time.monotonic()
        return self.current_question

    def skip_current(self) -> None:
        if self.current_question and self.current_vocab:
            self.skipped_ids.add(self.current_vocab.id)
            self.current_question = None

    def evaluate_current(self, user_answer: str) -> Tuple[bool, Optional[UserVocabulary]]:
        question = self.current_question
        if question is None or not normalize_answer(user_answer):
            return False, None

        if question.question_type == QuestionType.FLASHCARD:
            if user_answer not in {"remembered", "forgotten"}:
                return False, None
            is_correct = user_answer == "remembered"
        else:
            is_correct = evaluate_typing_answer(question.correct_answer, user_answer)

        elapsed = max(0.1, time.monotonic() - self.question_start_time)
        vocab = question.vocab
        updated = notebook.submit_vocab_review(
            uv_id=vocab.id,
            is_correct=is_correct,
            question_type=question.question_type.value,
            response_time=round(elapsed, 2),
            downgrade_policy=self.downgrade_policy,
            expected_vocab=vocab,
        )
        if updated is None:
            self.skip_current()
            return False, None

        self.current_question = None
        self.response_times.append(elapsed)
        self.reviewed_count += 1
        if is_correct:
            self.correct_count += 1
            self.words_up += int(updated.stage > vocab.stage)
        else:
            self.wrong_count += 1
            self.words_down += int(updated.stage < vocab.stage)
            self.needs_practice.append(updated)

        return is_correct, updated

    def get_summary(self) -> SessionSummary:
        accuracy = 100.0 * self.correct_count / max(1, self.reviewed_count)
        avg_response = sum(self.response_times) / max(1, self.reviewed_count)
        return SessionSummary(
            total_words=self.total_initial,
            reviewed_count=self.reviewed_count,
            correct_count=self.correct_count,
            wrong_count=self.wrong_count,
            accuracy=round(accuracy, 1),
            words_up=self.words_up,
            words_down=self.words_down,
            avg_response_time=round(avg_response, 1),
            needs_practice=self.needs_practice,
            skipped_count=len(self.skipped_ids),
        )
