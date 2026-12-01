"""Giao diện lật thẻ, trả lời và xem kết quả phiên ôn."""

from typing import Optional, List
from html import escape
import re

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QMessageBox,
    QFrame,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QKeySequence, QPixmap, QShortcut

from app.models import (
    UserVocabulary,
    Question,
    QuestionType,
    SessionSummary,
    STAGE_CONFIGS,
)
from app.review_engine import ReviewSessionManager, normalize_answer
from app.ui.theme import COLOR_DANGER_LIGHT, COLOR_DANGER_TEXT
from app.ui.widgets.audio_button import StudyAudioControls


class ReviewTopBar(QWidget):
    """Thanh tiến độ tối giản trên cùng: Nút thoát [✕], thanh tiến trình mảnh và bộ đếm."""
    exit_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(52)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QHBoxLayout(self)
        layout.setContentsMargins(28, 12, 28, 12)
        layout.setSpacing(18)

        # Nút thoát [✕] tối giản, không viền nặng
        self.exit_btn = QPushButton("✕")
        self.exit_btn.setToolTip("Dừng phiên học (Esc)")
        self.exit_btn.setFixedSize(32, 32)
        self.exit_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.exit_btn.setStyleSheet(
            """
            QPushButton {
                background: transparent;
                border: none;
                border-radius: 8px;
                color: #94A3B8;
                font-size: 16px;
                font-weight: 700;
            }
            QPushButton:hover {
                background-color: #F1F5F9;
                color: #0F172A;
            }
            """
        )
        self.exit_btn.clicked.connect(self.exit_requested.emit)
        layout.addWidget(self.exit_btn)

        # Thanh tiến trình siêu mảnh (5px), tinh tế
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(5)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet(
            """
            QProgressBar {
                background-color: #E2E8F0;
                border-radius: 2px;
                border: none;
            }
            QProgressBar::chunk {
                background-color: #10B981;
                border-radius: 2px;
            }
            """
        )
        layout.addWidget(self.progress_bar, 1)

        # Bộ đếm số lượng từ: "3 / 10"
        self.counter_label = QLabel("0 / 0")
        self.counter_label.setStyleSheet("color: #64748B; font-size: 13px; font-weight: 700; min-width: 48px;")
        self.counter_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        layout.addWidget(self.counter_label)

        # Nhãn Stage nhỏ nhẹ
        self.stage_badge = QLabel("Stage 1")
        self.stage_badge.setStyleSheet(
            """
            QLabel {
                background-color: #F1F5F9;
                color: #64748B;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                font-size: 11px;
                font-weight: 700;
                padding: 2px 8px;
            }
            """
        )
        layout.addWidget(self.stage_badge)

    def set_progress(self, current: int, total: int, stage: int = 1) -> None:
        self.progress_bar.setMaximum(max(1, total))
        self.progress_bar.setValue(current)
        self.counter_label.setText(f"{current} / {total}")
        self.stage_badge.setText(f"Stage {stage}")
        cfg = STAGE_CONFIGS.get(stage)
        if cfg:
            self.stage_badge.setStyleSheet(
                f"""
                QLabel {{
                    background-color: {cfg.bg_hex};
                    color: {cfg.color_hex};
                    border: 1px solid {cfg.border_hex};
                    border-radius: 6px;
                    font-size: 11px;
                    font-weight: 700;
                    padding: 2px 8px;
                }}
                """
            )


class ReviewView(QWidget):
    review_finished = Signal()
    back_to_dashboard = Signal()
    review_more_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.session_mgr: Optional[ReviewSessionManager] = None
        self.current_question: Optional[Question] = None
        self.state = "idle"  # 'idle', 'question', 'revealed', 'feedback', 'complete'
        self.choice_buttons: List[QPushButton] = []
        self.choice_shortcuts: List[QShortcut] = []
        self.auto_play_audio = True
        self._listening_ready = False

        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("reviewView")
        self._build_ui()
        self._setup_shortcuts()

    def _build_ui(self) -> None:
        # Nền sáng trung tính thanh thoát (Warm off-white)
        self.setStyleSheet("background-color: #FAF9F6; color: #0F172A;")

        root_layout = QVBoxLayout(self)

        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Top Bar
        self.top_bar = ReviewTopBar(self)
        self.top_bar.exit_requested.connect(self._on_exit_clicked)
        root_layout.addWidget(self.top_bar)

        # 2. Vùng cuộn linh hoạt bảo đảm không tràn trên bất kỳ độ phân giải nào
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setStyleSheet("background: transparent; border: none;")

        self.canvas_widget = QWidget()
        self.canvas_widget.setStyleSheet("background: transparent;")
        canvas_h_layout = QHBoxLayout(self.canvas_widget)
        canvas_h_layout.setContentsMargins(20, 10, 20, 24)

        canvas_h_layout.addStretch(1)

        # Cột nội dung chính với giới hạn max-width để học tập tập trung nhất
        self.center_column = QWidget()
        self.center_column.setMaximumWidth(560)
        self.center_column.setMinimumWidth(360)
        self.center_column.setStyleSheet("background: transparent;")

        self.content_layout = QVBoxLayout(self.center_column)
        self.content_layout.setContentsMargins(0, 8, 0, 24)
        self.content_layout.setSpacing(0)
        self.content_layout.setAlignment(Qt.AlignCenter)

        self._build_study_canvas(self.content_layout)

        canvas_h_layout.addWidget(self.center_column)
        canvas_h_layout.addStretch(1)

        self.scroll_area.setWidget(self.canvas_widget)
        root_layout.addWidget(self.scroll_area, 1)

        # 3. Màn hình hoàn thành (Completion Screen)
        self.completion_container = QWidget(self)
        self.completion_container.setStyleSheet("background: transparent;")
        self._build_completion_ui()
        root_layout.addWidget(self.completion_container, 1)
        self.completion_container.hide()

    def _build_study_canvas(self, layout: QVBoxLayout) -> None:
        """Xây dựng trực tiếp các thành phần trên Study Canvas - Không dùng card lồng nhau."""
        layout.addStretch(2)

        # A. Điều khiển phát âm thanh kép (🔊 Chuẩn & 🐌 Chậm)
        self.audio_controls = StudyAudioControls(parent=self.center_column)
        self.audio_controls.changed.connect(self._on_audio_changed)
        layout.addWidget(self.audio_controls, alignment=Qt.AlignCenter)
        layout.addSpacing(14)

        # B. Ảnh từ vựng (Hiển thị nhẹ nhàng khi có, ẩn hoàn toàn khi không có)
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.image_label.setStyleSheet(
            """
            QLabel {
                border-radius: 12px;
                background-color: transparent;
            }
            """
        )
        self.image_label.hide()
        layout.addWidget(self.image_label, alignment=Qt.AlignCenter)
        layout.addSpacing(10)

        # C. Từ vựng chính (Vocabulary Word - Cực kỳ nổi bật, typography đậm nét)
        self.word_label = QLabel("")
        self.word_label.setAlignment(Qt.AlignCenter)
        self.word_label.setTextFormat(Qt.PlainText)
        self.word_label.setWordWrap(True)
        self.word_label.setStyleSheet(
            """
            color: #0F172A;
            font-size: 38px;
            font-weight: 800;
            letter-spacing: -0.5px;
            margin: 4px 0px;
            """
        )
        layout.addWidget(self.word_label)

        # D. Phiên âm IPA (/əˈbændən/)
        self.phonetic_label = QLabel("")
        self.phonetic_label.setAlignment(Qt.AlignCenter)
        self.phonetic_label.setTextFormat(Qt.PlainText)
        self.phonetic_label.setWordWrap(True)
        self.phonetic_label.setStyleSheet("color: #64748B; font-size: 17px; font-weight: 500;")
        layout.addWidget(self.phonetic_label)
        layout.addSpacing(12)

        # E. Nghĩa tiếng Việt (Vietnamese Meaning)
        self.meaning_label = QLabel("")
        self.meaning_label.setAlignment(Qt.AlignCenter)
        self.meaning_label.setTextFormat(Qt.PlainText)
        self.meaning_label.setWordWrap(True)
        self.meaning_label.setStyleSheet("color: #334155; font-size: 20px; font-weight: 600; line-height: 1.4;")
        layout.addWidget(self.meaning_label)
        layout.addSpacing(8)

        # F. Câu ví dụ ngữ cảnh (Example Sentence)
        self.example_label = QLabel("")
        self.example_label.setAlignment(Qt.AlignCenter)
        self.example_label.setWordWrap(True)
        self.example_label.setTextFormat(Qt.RichText)
        self.example_label.setStyleSheet("color: #475569; font-size: 15px; font-weight: 400; line-height: 1.6;")
        layout.addWidget(self.example_label)
        layout.addSpacing(18)

        # G. Vùng tương tác bài tập (Options / Typing)
        self.interactive_widget = QWidget()
        self.interactive_widget.setStyleSheet("background: transparent;")
        self.interactive_layout = QVBoxLayout(self.interactive_widget)
        self.interactive_layout.setContentsMargins(0, 0, 0, 0)
        self.interactive_layout.setSpacing(10)
        layout.addWidget(self.interactive_widget)

        # Ô nhập liệu cho Typing / Context / Active Recall
        self.typing_input = QLineEdit()
        self.typing_input.setFixedHeight(48)
        self.typing_input.setPlaceholderText("Gõ từ tiếng Anh...")
        self.typing_input.setAlignment(Qt.AlignCenter)
        self.typing_input.setStyleSheet(
            """
            QLineEdit {
                background-color: #FFFFFF;
                border: 1.5px solid #CBD5E1;
                border-radius: 12px;
                padding: 8px 16px;
                font-size: 17px;
                font-weight: 600;
                color: #0F172A;
            }
            QLineEdit:focus {
                border-color: #10B981;
                background-color: #FFFFFF;
            }
            """
        )
        self.typing_input.textChanged.connect(self._on_text_changed)
        self.interactive_layout.addWidget(self.typing_input)
        self.typing_input.hide()

        # H. Phản hồi kết quả
        self.feedback_widget = QWidget()
        self.feedback_widget.setStyleSheet("background: transparent;")
        fb_layout = QVBoxLayout(self.feedback_widget)
        fb_layout.setContentsMargins(0, 8, 0, 8)
        fb_layout.setSpacing(4)
        fb_layout.setAlignment(Qt.AlignCenter)

        self.fb_status_label = QLabel("")
        self.fb_status_label.setAlignment(Qt.AlignCenter)
        self.fb_status_label.setTextFormat(Qt.PlainText)
        self.fb_status_label.setWordWrap(True)
        self.fb_status_label.setStyleSheet("font-size: 16px; font-weight: 700;")
        fb_layout.addWidget(self.fb_status_label)

        self.fb_stage_change_label = QLabel("")
        self.fb_stage_change_label.setAlignment(Qt.AlignCenter)
        self.fb_stage_change_label.setStyleSheet("font-size: 13px; font-weight: 600;")
        fb_layout.addWidget(self.fb_stage_change_label)

        layout.addWidget(self.feedback_widget)
        self.feedback_widget.hide()

        layout.addStretch(3)

        # I. Nút hành động chính (Primary Action Button: [ Tiếp tục ] / [ Kiểm tra ])
        self.primary_btn = QPushButton("Tiếp tục")
        self.primary_btn.setFixedHeight(48)
        self.primary_btn.setMinimumWidth(240)
        self.primary_btn.setMaximumWidth(280)
        self.primary_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.primary_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #10B981;
                color: #FFFFFF;
                border: none;
                border-radius: 24px;
                font-size: 15px;
                font-weight: 700;
                padding: 0px 24px;
            }
            QPushButton:hover {
                background-color: #059669;
            }
            QPushButton:pressed {
                background-color: #047857;
            }
            QPushButton:focus {
                border: 2px solid #0F766E;
            }
            """
        )
        self.primary_btn.clicked.connect(self._on_primary_action)
        layout.addWidget(self.primary_btn, alignment=Qt.AlignCenter)
        layout.addSpacing(10)

        # Hành động phụ cho thẻ đã lật và bài nghe gặp lỗi.
        self.secondary_btn = QPushButton("Chưa nhớ")
        self.secondary_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.secondary_btn.setStyleSheet(
            """
            QPushButton {
                background: transparent;
                border: none;
                color: #475569;
                font-size: 13px;
                font-weight: 500;
                padding: 4px 10px;
            }
            QPushButton:hover {
                color: #475569;
                text-decoration: underline;
            }
            QPushButton:focus {
                border: 2px solid #0F766E;
                border-radius: 8px;
            }
            """
        )
        self.secondary_btn.clicked.connect(self._on_secondary_action)
        layout.addWidget(self.secondary_btn, alignment=Qt.AlignCenter)
        layout.addSpacing(12)

    def _build_completion_ui(self) -> None:
        """Xây dựng màn hình chúc mừng hoàn thành phiên học sáng sủa, thoáng đãng."""
        comp_scroll = QScrollArea(self.completion_container)
        comp_scroll.setWidgetResizable(True)
        comp_scroll.setFrameShape(QFrame.NoFrame)
        comp_scroll.setStyleSheet("background: transparent; border: none;")

        inner_wrapper = QWidget()
        inner_wrapper.setStyleSheet("background: transparent;")
        h_layout = QHBoxLayout(inner_wrapper)
        h_layout.setContentsMargins(20, 20, 20, 20)
        h_layout.addStretch(1)

        card = QWidget()
        card.setMaximumWidth(520)
        card.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(card)
        layout.setSpacing(18)
        layout.setAlignment(Qt.AlignCenter)

        layout.addStretch(1)

        celebrate_icon = QLabel("🎉")
        celebrate_icon.setAlignment(Qt.AlignCenter)
        celebrate_icon.setStyleSheet("font-size: 52px;")
        layout.addWidget(celebrate_icon)

        self.complete_title = QLabel("Hoàn thành phiên học!")
        self.complete_title.setAlignment(Qt.AlignCenter)
        self.complete_title.setStyleSheet("color: #0F172A; font-size: 26px; font-weight: 800; letter-spacing: -0.5px;")
        layout.addWidget(self.complete_title)

        self.complete_accuracy = QLabel("100%")
        self.complete_accuracy.setAlignment(Qt.AlignCenter)
        self.complete_accuracy.setStyleSheet("color: #10B981; font-size: 52px; font-weight: 900;")
        layout.addWidget(self.complete_accuracy)

        self.complete_stats_label = QLabel("")
        self.complete_stats_label.setAlignment(Qt.AlignCenter)
        self.complete_stats_label.setWordWrap(True)
        self.complete_stats_label.setStyleSheet("color: #475569; font-size: 14px; line-height: 1.7;")
        layout.addWidget(self.complete_stats_label)

        # Hộp từ cần ôn luyện thêm (chỉ hiển thị khi có từ trả lời sai)
        self.needs_practice_box = QFrame()
        self.needs_practice_box.setStyleSheet(
            """
            QFrame {
                background-color: #FFFBEB;
                border: 1px solid #FDE68A;
                border-radius: 12px;
                padding: 14px 18px;
            }
            """
        )
        np_layout = QVBoxLayout(self.needs_practice_box)
        np_layout.setSpacing(6)
        np_title = QLabel("Cần ôn luyện thêm:")
        np_title.setStyleSheet("color: #B45309; font-size: 13px; font-weight: 700;")
        np_layout.addWidget(np_title)

        self.needs_practice_words = QLabel("")
        self.needs_practice_words.setTextFormat(Qt.PlainText)
        self.needs_practice_words.setWordWrap(True)
        self.needs_practice_words.setStyleSheet("color: #92400E; font-size: 14px; font-weight: 600;")
        np_layout.addWidget(self.needs_practice_words)
        layout.addWidget(self.needs_practice_box)

        layout.addSpacing(12)

        # Nút chuyển trang
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(10)
        btn_layout.setAlignment(Qt.AlignCenter)

        self.done_btn = QPushButton("Trở về Trang chủ")
        self.done_btn.setFixedHeight(46)
        self.done_btn.setFixedWidth(240)
        self.done_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.done_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #10B981;
                color: #FFFFFF;
                border: none;
                border-radius: 23px;
                font-size: 14px;
                font-weight: 700;
            }
            QPushButton:hover { background-color: #059669; }
            """
        )
        self.done_btn.clicked.connect(self._on_done_clicked)
        btn_layout.addWidget(self.done_btn)

        self.practice_again_btn = QPushButton("Ôn tập tiếp")
        self.practice_again_btn.setFixedHeight(38)
        self.practice_again_btn.setFixedWidth(240)
        self.practice_again_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.practice_again_btn.setStyleSheet(
            """
            QPushButton {
                background-color: transparent;
                color: #64748B;
                border: 1.5px solid #CBD5E1;
                border-radius: 19px;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #F8FAFC;
                color: #0F172A;
                border-color: #94A3B8;
            }
            """
        )
        self.practice_again_btn.clicked.connect(self.review_more_requested.emit)
        btn_layout.addWidget(self.practice_again_btn)

        layout.addLayout(btn_layout)
        self.next_review_label = QLabel()
        self.next_review_label.setWordWrap(True)
        self.next_review_label.setAlignment(Qt.AlignCenter)
        self.next_review_label.setStyleSheet("color: #475569; font-size: 13px;")
        layout.addWidget(self.next_review_label)
        layout.addStretch(1)

        h_layout.addWidget(card)
        h_layout.addStretch(1)

        comp_scroll.setWidget(inner_wrapper)
        c_layout = QVBoxLayout(self.completion_container)
        c_layout.setContentsMargins(0, 0, 0, 0)
        c_layout.addWidget(comp_scroll)

    def _set_word_image(self, img_path: Optional[str]) -> None:
        """Hiển thị ảnh từ vựng nếu có, thu gọn hoàn toàn nếu không có (tránh khoảng trống thừa)."""
        if img_path:
            pixmap = QPixmap(img_path)
            if not pixmap.isNull():
                scaled = pixmap.scaled(280, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.image_label.setPixmap(scaled)
                self.image_label.show()
                return
        self.image_label.clear()
        self.image_label.hide()

    def _setup_shortcuts(self) -> None:
        for key, action in (
            ("Escape", self._on_exit_clicked),
            ("Return", self._on_enter),
            ("Enter", self._on_enter),
        ):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.WidgetWithChildrenShortcut)
            shortcut.setAutoRepeat(False)
            shortcut.activated.connect(action)

        for index in range(4):
            shortcut = QShortcut(QKeySequence(str(index + 1)), self)
            shortcut.setContext(Qt.WidgetWithChildrenShortcut)
            shortcut.setAutoRepeat(False)
            shortcut.activated.connect(lambda index=index: self._on_choice_shortcut(index))
            shortcut.setEnabled(False)
            self.choice_shortcuts.append(shortcut)

    def start_session(
        self, words: List[UserVocabulary], downgrade_policy: str = "step_down", *, auto_play_audio: bool = True
    ) -> None:
        self.session_mgr = ReviewSessionManager(words, downgrade_policy)
        self.auto_play_audio = auto_play_audio
        self.scroll_area.show()
        self.top_bar.show()
        self.completion_container.hide()
        self._next_question()

    def _next_question(self) -> None:
        self.state = "idle"
        self.audio_controls.stop()
        self.feedback_widget.hide()
        self.secondary_btn.hide()
        self._clear_choices()
        self.typing_input.hide()
        self.image_label.hide()
        self.meaning_label.hide()
        self.example_label.hide()
        self.primary_btn.hide()
        self.primary_btn.setEnabled(True)

        self.current_question = self.session_mgr.next_question()
        if self.current_question is None:
            self._show_completion()
            return

        question = self.current_question
        self.state = "question"
        self.top_bar.set_progress(self.session_mgr.current_index, self.session_mgr.total_initial, question.vocab.stage)
        self.scroll_area.verticalScrollBar().setValue(0)
        self.word_label.setText(question.prompt)
        self.phonetic_label.setText(question.prompt_sub or question.hint)
        self.audio_controls.set_word(question.audio_word)
        self.audio_controls.setVisible(bool(question.audio_word))
        self._listening_ready = False

        if question.question_type == QuestionType.FLASHCARD:
            self.primary_btn.setText("Lật thẻ")
            self.primary_btn.show()
            self.primary_btn.setFocus()
        elif question.question_type == QuestionType.LISTENING:
            if len(question.options) < 2:
                self.phonetic_label.setText("Chưa có đủ từ để tạo lựa chọn.")
                self.audio_controls.hide()
                self.secondary_btn.setText("Bỏ qua")
                self.secondary_btn.show()
                self.secondary_btn.setFocus()
                return
            self._build_choice_buttons(question.options)
            self.phonetic_label.setText("Phát âm trước khi chọn đáp án.")
            self.audio_controls.normal_btn.setFocus()
        else:
            self.typing_input.clear()
            self.typing_input.show()
            self.typing_input.setFocus()
            self.primary_btn.setText("Kiểm tra")
            self.primary_btn.setEnabled(False)
            self.primary_btn.show()

        if question.audio_word and self.auto_play_audio:
            self.audio_controls.play()

    def _build_choice_buttons(self, options: List[str]) -> None:
        for index, option in enumerate(options):
            button = QPushButton(f"{index + 1}.  {option}")
            button.setMinimumHeight(40)
            button.setMinimumWidth(0)
            button.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            button.setToolTip(option)
            button.setCursor(Qt.PointingHandCursor)
            button.setStyleSheet("""
                QPushButton {
                    background: white; color: #0F172A; border: 1px solid #CBD5E1;
                    border-radius: 12px; padding: 8px 16px; text-align: left;
                    font-size: 15px; font-weight: 600;
                }
                QPushButton:hover, QPushButton:focus { border: 2px solid #059669; }
                QPushButton:disabled { background: #F1F5F9; color: #475569; }
            """)
            button.clicked.connect(lambda checked=False, index=index: self._on_choice_selected(index))
            button.setEnabled(False)
            self.interactive_layout.addWidget(button)
            self.choice_buttons.append(button)

    def _clear_choices(self) -> None:
        for shortcut in self.choice_shortcuts:
            shortcut.setEnabled(False)
        for button in self.choice_buttons:
            self.interactive_layout.removeWidget(button)
            button.hide()
            button.deleteLater()
        self.choice_buttons.clear()

    def _on_audio_changed(self, state: str, _message: str) -> None:
        question = self.current_question
        if (
            self.state != "question"
            or question is None
            or question.question_type != QuestionType.LISTENING
            or not self.choice_buttons
        ):
            return

        if state == "ready":
            self._listening_ready = True
            self.phonetic_label.clear()
        elif state == "error":
            self._listening_ready = False
            self.phonetic_label.setText("Hãy phát lại trước khi chọn.")
        self.primary_btn.setText("Thử lại")
        self.primary_btn.setVisible(state == "error")
        self.secondary_btn.setText("Bỏ qua")
        self.secondary_btn.setVisible(state == "error")
        for index, button in enumerate(self.choice_buttons):
            button.setEnabled(self._listening_ready)
            self.choice_shortcuts[index].setEnabled(self._listening_ready)

    def _on_choice_shortcut(self, index: int) -> None:
        if index < len(self.choice_buttons):
            self.choice_buttons[index].click()

    def _on_text_changed(self, text: str) -> None:
        if self.state == "question" and self.typing_input.isVisible():
            self.primary_btn.setEnabled(bool(normalize_answer(text)))

    def _on_enter(self) -> None:
        focused = self.focusWidget()
        if isinstance(focused, QPushButton) and focused.isVisible() and focused.isEnabled():
            focused.click()
        else:
            self._on_primary_action()

    def _on_primary_action(self) -> None:
        if self.state == "feedback":
            self._next_question()
            return

        question = self.current_question
        if question is None:
            return

        if question.question_type == QuestionType.FLASHCARD:
            if self.state == "question":
                self._reveal_flashcard()
            elif self.state == "revealed":
                self._process_answer("remembered")
        elif question.question_type == QuestionType.LISTENING:
            if self.state == "question" and self.primary_btn.isVisible():
                self.audio_controls.play()
        elif self.state == "question" and normalize_answer(self.typing_input.text()):
            self._process_answer(self.typing_input.text())

    def _on_secondary_action(self) -> None:
        if self.state == "revealed":
            self._process_answer("forgotten")
        elif self.state == "question" and self.secondary_btn.isVisible():
            self.session_mgr.skip_current()
            self._next_question()

    def _show_word_details(self, question: Question) -> None:
        vocab = question.vocab
        pos = f"({vocab.pos}) " if vocab.pos else ""
        self.meaning_label.setText(f"{pos}{vocab.meaning_vi}")
        self.meaning_label.show()
        sentence = question.metadata.get("example", "")
        if sentence:
            pattern = rf"(?<!\w){re.escape(question.correct_answer)}(?!\w)"
            match = re.search(pattern, sentence, re.IGNORECASE)
            if match:
                before, word, after = sentence[:match.start()], match.group(), sentence[match.end():]
                sentence = f"{escape(before)}<b><u>{escape(word)}</u></b>{escape(after)}"
            else:
                sentence = escape(sentence)
            self.example_label.setText(sentence)
        self.example_label.setVisible(bool(sentence))
        self._set_word_image(question.metadata.get("image_path"))

    def _reveal_flashcard(self) -> None:
        self.state = "revealed"
        self._show_word_details(self.current_question)
        self.secondary_btn.setText("Chưa nhớ")
        self.secondary_btn.show()
        self.primary_btn.setText("Đã nhớ")
        self.primary_btn.setFocus()

    def _on_choice_selected(self, index: int) -> None:
        if self.state != "question" or not self._listening_ready:
            return
        self._process_answer(self.current_question.options[index], selected_index=index)

    def _process_answer(self, answer: str, selected_index: Optional[int] = None) -> None:
        self.state = "feedback"
        question = self.current_question
        is_correct, updated = self.session_mgr.evaluate_current(answer)
        self.typing_input.hide()
        self.secondary_btn.hide()
        for index, button in enumerate(self.choice_buttons):
            self.choice_shortcuts[index].setEnabled(False)
            button.setEnabled(False)
            correct = normalize_answer(question.options[index]) == normalize_answer(question.correct_answer)
            if correct or index == selected_index:
                background, foreground = ("#ECFDF5", "#065F46") if correct else ("#FEF2F2", "#991B1B")
                button.setStyleSheet(
                    f"background: {background}; color: {foreground}; border: 1px solid {foreground};"
                    " border-radius: 12px; padding: 8px 16px; text-align: left; font-weight: 600;"
                )

        self.word_label.setText(question.vocab.word)
        self.phonetic_label.setText(question.vocab.phonetic)
        self._show_word_details(question)

        status_style = "font-size: 16px; font-weight: 700;"
        if updated is None:
            self.fb_status_label.setText("Lịch ôn của từ đã thay đổi. Đã bỏ qua câu này.")
            self.fb_stage_change_label.clear()
            color = "#92400E"
        else:
            if question.question_type == QuestionType.FLASHCARD:
                message = "Đã nhớ" if is_correct else "Sẽ ôn lại từ này"
            else:
                message = "Chính xác!" if is_correct else f"Đáp án đúng: {question.correct_answer}"
            color = "#047857" if is_correct else "#92400E"
            if not is_correct and question.question_type in (
                QuestionType.TYPING, QuestionType.CONTEXT, QuestionType.ACTIVE_RECALL
            ):
                message = f"Chưa đúng\n{message}"
                color = COLOR_DANGER_TEXT
                status_style += (
                    f" background-color: {COLOR_DANGER_LIGHT};"
                    " border-radius: 10px; padding: 8px 16px;"
                )
            self.fb_status_label.setText(message)
            old_stage, new_stage = question.vocab.stage, updated.stage
            if new_stage != old_stage:
                self.fb_stage_change_label.setText(f"Mốc {old_stage} → Mốc {new_stage}")
            else:
                self.fb_stage_change_label.setText(f"Duy trì mốc {new_stage}")
        self.fb_status_label.setStyleSheet(f"color: {color}; {status_style}")
        self.feedback_widget.show()
        self.primary_btn.setEnabled(True)
        self.primary_btn.setText("Tiếp tục")
        self.primary_btn.show()
        self.primary_btn.setFocus()

        # Dừng yêu cầu của câu vừa làm rồi cho nghe đáp án khi cần.
        self.audio_controls.stop()
        self.audio_controls.set_word(question.vocab.word)
        self.audio_controls.show()
        if self.auto_play_audio and is_correct and question.question_type not in (
            QuestionType.FLASHCARD, QuestionType.LISTENING
        ):
            self.audio_controls.play()

    def _show_completion(self) -> None:
        self.state = "complete"
        self.audio_controls.stop()
        self.scroll_area.hide()
        self.top_bar.hide()
        self.completion_container.show()

        summary: SessionSummary = self.session_mgr.get_summary()
        self.complete_accuracy.setText(f"{summary.accuracy:g}%" if summary.reviewed_count else "—")
        skipped = f" &nbsp;•&nbsp; Bỏ qua: <b>{summary.skipped_count}</b>" if summary.skipped_count else ""
        timing = f"<br>Phản hồi trung bình: <b>{summary.avg_response_time:g} giây</b>" if summary.reviewed_count else ""
        self.complete_stats_label.setText(
            f"Đã ôn: <b>{summary.reviewed_count}</b> &nbsp;•&nbsp; Đúng: <b>{summary.correct_count}</b>"
            f"{skipped}<br>Thăng mốc: <b>{summary.words_up}</b> &nbsp;•&nbsp; "
            f"Giảm mốc: <b>{summary.words_down}</b>{timing}"
        )
        self.needs_practice_words.setText(", ".join(v.word for v in summary.needs_practice))
        self.needs_practice_box.setVisible(bool(summary.needs_practice))
        self.done_btn.setFocus()
        self.review_finished.emit()

    def set_next_review(self, has_more: bool, message: str) -> None:
        self.practice_again_btn.setVisible(has_more)
        self.next_review_label.setText(message if not has_more else "")

    def hideEvent(self, event) -> None:
        self.audio_controls.stop()
        super().hideEvent(event)

    def _on_exit_clicked(self) -> None:
        if self.state == "complete":
            self._on_done_clicked()
            return
        reply = QMessageBox.question(
            self,
            "Kết thúc phiên ôn",
            "Bạn có chắc chắn muốn dừng phiên ôn tập hiện tại không?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            self.back_to_dashboard.emit()

    def _on_done_clicked(self) -> None:
        self.back_to_dashboard.emit()
