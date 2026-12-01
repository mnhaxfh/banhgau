"""Web session state around the desktop review engine."""

from dataclasses import asdict
from random import Random
from typing import Literal
from unicodedata import normalize
from uuid import uuid4

from fastapi import HTTPException
from pydantic import BaseModel, Field

from app import notebook, settings
from app.models import Question, QuestionType
from app.review_engine import ReviewSessionManager, normalize_answer


def build_typing_slots(word: str, question_id: str) -> list[dict[str, str]]:
    characters = normalize("NFC", " ".join(word.split()))
    letters = [index for index, character in enumerate(characters) if character.isalnum()]
    if not letters:
        return [{"kind": "separator", "text": character} for character in characters]

    first = letters[0]
    first_hint = characters[first].upper()
    hints = {first: first_hint if len(first_hint) == 1 else characters[first]}
    random = Random(question_id)
    if len(letters) >= 8 and random.randrange(3) == 0:
        for index in random.sample(letters[1:-1], 1 if len(letters) < 12 else 2):
            hints[index] = characters[index]

    slots = []
    for index, character in enumerate(characters):
        if index in hints:
            slots.append({"kind": "letter", "hint": hints[index]})
        elif character.isalnum():
            slots.append({"kind": "letter"})
        else:
            slots.append({"kind": "separator", "text": character})
    return slots


class ReviewAction(BaseModel):
    action: Literal["reveal", "heard", "audio_error", "answer", "skip", "next", "exit", "more"]
    question_id: str | None = Field(default=None, max_length=32)
    answer: str = Field(default="", max_length=512)


class WebReview:
    def __init__(self, stage: int | None):
        self.id = uuid4().hex
        self.stage = stage
        self.skipped_ids: set[int] = set()
        self.question: Question | None = None
        self.question_id = ""
        self.phase = "complete"
        self.feedback: dict | None = None
        self.heard = False
        self.manager: ReviewSessionManager
        self.start_round()

    def due_words(self):
        return [item for item in notebook.get_due_user_vocabularies(stage=self.stage)
                if item.id not in self.skipped_ids]

    def start_round(self) -> None:
        words = self.due_words()
        if not words:
            raise HTTPException(409, "Chưa có từ đến hạn để ôn.")
        preferences = settings.load_settings()
        self.auto_play = preferences["auto_play_audio"]
        self.manager = ReviewSessionManager(words, preferences["downgrade_policy"])
        self.advance()

    def advance(self) -> None:
        self.question = self.manager.next_question()
        self.question_id = uuid4().hex if self.question else ""
        self.typing_slots = (
            build_typing_slots(self.question.correct_answer, self.question_id)
            if self.question and self.question.question_type == QuestionType.TYPING else []
        )
        self.phase = "question" if self.question else "complete"
        self.heard = False
        self.feedback = None

    def word_details(self) -> dict:
        question = self.question
        vocab = question.vocab
        return {
            "word": vocab.word, "meaning_vi": vocab.meaning_vi, "phonetic": vocab.phonetic,
            "pos": vocab.pos, "example": question.metadata.get("example", ""),
            "illustration": bool(question.metadata.get("image_path")),
            "correct_answer": question.correct_answer,
        }

    def snapshot(self) -> dict:
        result = {"id": self.id, "phase": self.phase, "auto_play": self.auto_play}
        if self.phase == "complete":
            all_due = notebook.get_due_user_vocabularies(stage=self.stage)
            has_skipped = any(item.id in self.skipped_ids for item in all_due)
            result.update(
                summary=asdict(self.manager.get_summary()),
                has_more=any(item.id not in self.skipped_ids for item in all_due),
                wait_message=("Các từ bị bỏ qua vẫn đến hạn. Vào Ôn tập để thử lại."
                              if has_skipped else notebook.review_wait_message(self.stage)),
            )
        elif self.phase != "closed":
            question = self.question
            result["question"] = {
                "id": self.question_id, "type": question.question_type,
                "stage": question.vocab.stage, "prompt": question.prompt,
                "subtitle": question.prompt_sub, "hint": question.hint,
                "options": question.options,
                "audio_word": question.audio_word if question.question_type == QuestionType.FLASHCARD else "",
                "listening_ready": self.heard,
                "index": self.manager.current_index, "total": self.manager.total_initial,
            }
            if self.typing_slots and self.phase == "question":
                result["question"]["typing_slots"] = self.typing_slots
            if self.phase in {"revealed", "feedback"}:
                result["details"] = self.word_details()
            if self.feedback is not None:
                result["feedback"] = self.feedback
        return result

    def apply(self, event: ReviewAction) -> dict:
        action = event.action
        if action == "exit":
            self.phase = "closed"
            return self.snapshot()
        if action == "more" and self.phase == "complete":
            self.start_round()
            return self.snapshot()
        if not self.question or self.phase == "closed" or event.question_id != self.question_id:
            raise HTTPException(409, "Câu này đã thay đổi. Hãy tải lại phiên ôn.")

        question_type = self.question.question_type
        is_listening = question_type == QuestionType.LISTENING
        if action == "reveal" and question_type == QuestionType.FLASHCARD and self.phase in {"question", "revealed"}:
            self.phase = "revealed"
        elif action in {"heard", "audio_error"} and is_listening and self.phase == "question" and len(self.question.options) >= 2:
            self.heard = action == "heard"
        elif action == "skip" and is_listening and self.phase == "question":
            self.manager.skip_current()
            self.skipped_ids.update(self.manager.skipped_ids)
            self.advance()
        elif action == "answer" and self.phase == "feedback":
            if self.feedback["submitted"] != event.answer:
                raise HTTPException(409, "Câu này đã được chấm.")
        elif action == "answer" and self.phase in {"question", "revealed"}:
            self.grade(event.answer)
        elif action == "next" and self.phase == "feedback":
            self.advance()
        else:
            raise HTTPException(409, "Thao tác chưa khả dụng ở câu này.")
        return self.snapshot()

    def grade(self, answer: str) -> None:
        question = self.question
        if question.question_type == QuestionType.FLASHCARD:
            if self.phase != "revealed" or answer not in {"remembered", "forgotten"}:
                raise HTTPException(422, "Hãy lật thẻ và chọn mức độ ghi nhớ.")
        elif question.question_type == QuestionType.LISTENING:
            if not self.heard or answer not in question.options:
                raise HTTPException(422, "Hãy nghe phát âm rồi chọn một đáp án.")
        elif not normalize_answer(answer):
            raise HTTPException(422, "Hãy nhập từ hoặc cụm từ tiếng Anh.")

        correct, updated = self.manager.evaluate_current(answer)
        self.skipped_ids.update(self.manager.skipped_ids)
        self.feedback = {
            "correct": correct if updated else None,
            "submitted": answer,
            "stage_before": question.vocab.stage,
            "stage_after": updated.stage if updated else None,
        }
        self.phase = "feedback"
