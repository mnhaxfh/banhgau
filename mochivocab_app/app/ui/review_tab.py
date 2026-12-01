"""
review_tab.py
-------------
Tab "Ôn tập": lấy các từ tới hạn trong sổ tay, hỏi lần lượt theo 2 kiểu:

- typing: hiện nghĩa tiếng Việt -> người dùng gõ từ tiếng Anh
- audio : phát âm thanh -> người dùng chọn đúng từ trong 4 đáp án trắc nghiệm

Kiểu quiz được chọn ngẫu nhiên cho mỗi từ để đỡ nhàm chán, giống Mochi.
"""

import random

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
)
from PySide6.QtCore import Qt, QUrl
from PySide6.QtMultimedia import QMediaPlayer, QAudioOutput

from app import notebook, tts


class ReviewTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._queue: list = []
        self._current = None
        self._current_quiz_type = None
        self._choice_buttons = []

        self._player = QMediaPlayer()
        self._audio_output = QAudioOutput()
        self._player.setAudioOutput(self._audio_output)

        self._build_ui()
        self.refresh_queue()

    def _build_ui(self) -> None:
        self.layout_main = QVBoxLayout(self)

        self.progress_label = QLabel("")
        self.layout_main.addWidget(self.progress_label)

        self.prompt_label = QLabel("")
        self.prompt_label.setStyleSheet("font-size: 22px; font-weight: bold;")
        self.prompt_label.setWordWrap(True)
        self.layout_main.addWidget(self.prompt_label)

        # --- Vùng dùng cho kiểu "typing" ---
        self.answer_input = QLineEdit()
        self.answer_input.setPlaceholderText("Gõ từ tiếng Anh...")
        self.answer_input.returnPressed.connect(self._on_submit_typing)
        self.layout_main.addWidget(self.answer_input)

        self.submit_button = QPushButton("Kiểm tra")
        self.submit_button.clicked.connect(self._on_submit_typing)
        self.layout_main.addWidget(self.submit_button)

        # --- Vùng dùng cho kiểu "audio" (nút phát lại + các nút đáp án) ---
        self.replay_button = QPushButton("🔊 Nghe lại")
        self.replay_button.clicked.connect(self._play_current_audio)
        self.layout_main.addWidget(self.replay_button)

        self.choices_layout = QVBoxLayout()
        self.layout_main.addLayout(self.choices_layout)

        self.layout_main.addStretch(1)

    def refresh_queue(self) -> None:
        """Nạp lại danh sách từ cần ôn hôm nay, gọi khi mở tab hoặc sau khi ôn xong hết."""
        self._queue = notebook.get_due_words()
        random.shuffle(self._queue)
        self._next_word()

    def _next_word(self) -> None:
        self._clear_choice_buttons()

        if not self._queue:
            self._current = None
            self.progress_label.setText("Không còn từ nào cần ôn hôm nay 🎉")
            self.prompt_label.setText("")
            self.answer_input.hide()
            self.submit_button.hide()
            self.replay_button.hide()
            return

        self._current = self._queue.pop(0)
        self.progress_label.setText(f"Còn lại: {len(self._queue) + 1} từ")

        self._current_quiz_type = random.choice(["typing", "audio"])

        if self._current_quiz_type == "typing":
            self.answer_input.show()
            self.submit_button.show()
            self.replay_button.hide()
            self.answer_input.clear()
            self.answer_input.setFocus()
            self.prompt_label.setText(f"Nghĩa: {self._current.meaning_vi}\n(Gõ từ tiếng Anh tương ứng)")
        else:
            self.answer_input.hide()
            self.submit_button.hide()
            self.replay_button.show()
            self.prompt_label.setText("Nghe và chọn từ đúng:")
            self._build_choice_buttons()
            self._play_current_audio()

    def _play_current_audio(self) -> None:
        if self._current is None:
            return
        audio_path = tts.ensure_audio_file(self._current.word)
        self._player.setSource(QUrl.fromLocalFile(str(audio_path)))
        self._player.play()

    def _build_choice_buttons(self) -> None:
        distractors = notebook.get_random_words_excluding(self._current.id, count=3)
        options = distractors + [self._current]
        random.shuffle(options)

        for entry in options:
            btn = QPushButton(entry.word)
            btn.clicked.connect(lambda _checked, e=entry: self._on_submit_audio(e))
            self.choices_layout.addWidget(btn)
            self._choice_buttons.append(btn)

    def _clear_choice_buttons(self) -> None:
        for btn in self._choice_buttons:
            btn.deleteLater()
        self._choice_buttons = []

    def _on_submit_typing(self) -> None:
        if self._current is None:
            return
        user_answer = self.answer_input.text().strip().lower()
        is_correct = user_answer == self._current.word.strip().lower()
        self._finish_current(is_correct, "typing")

    def _on_submit_audio(self, chosen_entry) -> None:
        if self._current is None:
            return
        is_correct = chosen_entry.id == self._current.id
        self._finish_current(is_correct, "audio")

    def _finish_current(self, is_correct: bool, quiz_type: str) -> None:
        notebook.submit_review_result(
            word_id=self._current.id,
            current_level=self._current.level,
            quiz_type=quiz_type,
            is_correct=is_correct,
        )

        if is_correct:
            QMessageBox.information(self, "Chính xác!", f'"{self._current.word}" — đúng rồi 🎉')
        else:
            QMessageBox.warning(
                self, "Chưa đúng", f'Đáp án đúng là: "{self._current.word}"\n(Từ này sẽ quay lại từ đầu.)'
            )

        self._next_word()
