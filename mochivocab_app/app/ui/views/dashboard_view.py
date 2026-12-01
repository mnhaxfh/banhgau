"""
dashboard_view.py
-----------------
Giao diện Dashboard chính: lời chào thân thiện, thẻ Call-to-action ôn tập,
4 chỉ số quan trọng, và trực quan hoá 5 Memory Stages theo chuẩn UI/UX Pro Max.
Nền sáng, không gian thở rộng rãi, không dùng thẻ hộp đen khổng lồ.
"""

from datetime import datetime
from typing import Optional
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QScrollArea,
)
from PySide6.QtCore import Qt, Signal

from app.ui.widgets.stat_card import StatCard
from app.ui.widgets.stage_progress_bar import MemoryProgressWidget
from app import notebook
from app.stats import get_overall_stats, OverallStats


class DashboardView(QWidget):
    start_review_requested = Signal(object)   # stage: Optional[int]
    dictionary_requested = Signal()
    stage_selected = Signal(int)             # stage: int

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("dashboardView")
        self.setStyleSheet("background-color: transparent; color: #0F172A;")
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background-color: transparent; border: none;")
        scroll.viewport().setStyleSheet("background-color: transparent;")
        scroll.verticalScrollBar().valueChanged.connect(lambda _: scroll.viewport().update())

        container = QWidget()
        container.setObjectName("scrollContent")
        container.setStyleSheet("background-color: transparent;")
        self.content_layout = QVBoxLayout(container)
        self.content_layout.setContentsMargins(36, 32, 36, 36)
        self.content_layout.setSpacing(24)


        # 1. Header Lời chào - Thoáng đãng, ấm áp
        header_box = QVBoxLayout()
        header_box.setSpacing(4)
        self.greeting_label = QLabel()
        self.greeting_label.setStyleSheet("color: #0F172A; font-size: 26px; font-weight: 800; letter-spacing: -0.5px;")
        header_box.addWidget(self.greeting_label)

        self.sub_greeting = QLabel("Mỗi từ ôn lại hôm nay là một bước chuyển vững chắc vào trí nhớ dài hạn.")
        self.sub_greeting.setStyleSheet("color: #64748B; font-size: 14px; font-weight: 500;")
        header_box.addWidget(self.sub_greeting)
        self.content_layout.addLayout(header_box)

        # 2. Hero Action Card - Phẳng, thanh lịch, nền sáng dịu
        self.hero_card = QFrame()
        self.hero_card.setObjectName("heroCard")
        self._setup_hero_card()
        self.content_layout.addWidget(self.hero_card)

        # 3. Hàng 4 Stat Cards
        self.stats_row = QHBoxLayout()
        self.stats_row.setSpacing(14)

        self.card_due = StatCard("⚡", "Cần ôn hôm nay", "0 từ", "Đến hạn ôn", "#EF4444")
        self.card_streak = StatCard("🔥", "Chuỗi học tập", "0 ngày", "Liên tiếp", "#F59E0B")
        self.card_accuracy = StatCard("🎯", "Độ chính xác", "0%", "Tỷ lệ trả lời đúng", "#10B981")
        self.card_total = StatCard("📚", "Tổng từ vựng", "0 từ", "Trong sổ tay", "#2563EB")

        self.stats_row.addWidget(self.card_due)
        self.stats_row.addWidget(self.card_streak)
        self.stats_row.addWidget(self.card_accuracy)
        self.stats_row.addWidget(self.card_total)
        self.content_layout.addLayout(self.stats_row)

        # 4. Trực quan hoá 5 Memory Stages
        self.memory_progress = MemoryProgressWidget()
        self.memory_progress.stage_selected.connect(self._on_stage_selected)
        self.content_layout.addWidget(self.memory_progress)

        # 5. Khung mẹo học tập nhẹ nhàng
        self.tip_card = QFrame()
        self.tip_card.setStyleSheet(
            """
            QFrame {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
            }
            """
        )
        tip_layout = QHBoxLayout(self.tip_card)
        tip_layout.setContentsMargins(18, 14, 18, 14)
        tip_layout.setSpacing(12)

        tip_icon = QLabel("💡")
        tip_icon.setStyleSheet("font-size: 18px;")
        tip_layout.addWidget(tip_icon)

        tip_text = QLabel(
            "<b>Mẹo Spaced Repetition:</b> Ôn tập từ vựng đúng thời điểm đến hạn giúp củng cố "
            "vết hằn trí nhớ bền vững gấp 3 lần so với việc học nhồi nhét."
        )
        tip_text.setWordWrap(True)
        tip_text.setStyleSheet("color: #475569; font-size: 13px; line-height: 1.5;")
        tip_layout.addWidget(tip_text, 1)

        self.content_layout.addWidget(self.tip_card)
        self.content_layout.addStretch(1)

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def _setup_hero_card(self) -> None:
        self.hero_card.setStyleSheet(
            """
            #heroCard {
                background-color: #FFFFFF;
                border: 1.5px solid #E2E8F0;
                border-radius: 14px;
            }
            """
        )
        layout = QHBoxLayout(self.hero_card)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(20)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(6)

        self.hero_title = QLabel("Hôm nay có từ vựng cần ôn tập!")
        self.hero_title.setStyleSheet("color: #0F172A; font-size: 19px; font-weight: 800; letter-spacing: -0.3px;")
        text_layout.addWidget(self.hero_title)

        self.hero_sub = QLabel(
            "Khoảng thời gian vàng để củng cố trí nhớ và nâng cao cấp độ Stage của bạn."
        )
        self.hero_sub.setStyleSheet("color: #64748B; font-size: 13px; font-weight: 500;")
        text_layout.addWidget(self.hero_sub)

        layout.addLayout(text_layout, 1)

        self.start_btn = QPushButton("⚡ Bắt đầu ôn tập")
        self.start_btn.setFixedHeight(44)
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.start_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #10B981;
                color: #FFFFFF;
                border: none;
                border-radius: 22px;
                padding: 0px 24px;
                font-size: 14px;
                font-weight: 700;
            }
            QPushButton:hover {
                background-color: #059669;
            }
            QPushButton:pressed {
                background-color: #047857;
            }
            """
        )
        self.start_btn.clicked.connect(self._on_start_clicked)
        layout.addWidget(self.start_btn)

    def _update_greeting(self) -> None:
        hr = datetime.now().hour
        if hr < 12:
            greeting = "Chào buổi sáng ☀️"
        elif hr < 18:
            greeting = "Chào buổi chiều 🌤️"
        else:
            greeting = "Chào buổi tối 🌙"
        self.greeting_label.setText(greeting)

    def refresh_data(self) -> None:
        self._update_greeting()
        stats: OverallStats = get_overall_stats()

        # Cập nhật Stat Cards
        self.card_due.update_value(f"{stats.words_due_today} từ", "Đến hạn ôn")
        self.card_streak.update_value(f"{stats.learning_streak_days} ngày", "Liên tiếp")
        self.card_accuracy.update_value(f"{stats.overall_accuracy}%", f"{stats.total_reviews_count} lượt ôn")
        self.card_total.update_value(f"{stats.total_vocab} từ", f"{stats.words_mastered} từ thành thạo")

        # Cập nhật Memory Progress
        self.memory_progress.update_data(stats.stage_counts, stats.stage_due_counts)

        self.start_btn.setVisible(bool(stats.words_due_today or not stats.total_vocab))
        self._can_add_words = not stats.total_vocab
        if stats.words_due_today > 0:
            self.hero_title.setText(f"Có {stats.words_due_today} từ vựng đến hạn")
            self.hero_sub.setText("Ôn các từ đến hạn để củng cố trí nhớ.")
            self.start_btn.setText(f"Bắt đầu ôn tập ({stats.words_due_today} từ)")
        elif stats.total_vocab > 0:
            self.hero_title.setText("Chưa có từ đến hạn")
            self.hero_sub.setText(notebook.review_wait_message())
        else:
            self.hero_title.setText("Sổ tay chưa có từ vựng nào")
            self.hero_sub.setText(notebook.review_wait_message())
            self.start_btn.setText("Tra từ điển")

    def _on_start_clicked(self) -> None:
        if self._can_add_words:
            self.dictionary_requested.emit()
        else:
            self.start_review_requested.emit(None)

    def _on_stage_selected(self, stage: int) -> None:
        self.stage_selected.emit(stage)
