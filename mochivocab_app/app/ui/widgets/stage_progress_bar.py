"""
stage_progress_bar.py
---------------------
Widget thanh phân bố tỷ lệ 5 Memory Stages (Segmented Progress Bar)
kèm các thẻ nút bấm chọn từng Stage (S1 đến S5) theo chuẩn UI/UX Pro Max.
"""

from typing import Dict
from PySide6.QtWidgets import (
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
)
from PySide6.QtCore import Qt, Signal
from app.ui.theme import STAGE_COLORS


class StageCardButton(QFrame):
    """Thẻ hiển thị thông tin 1 Stage (S1..S5) có thể bấm vào để xem danh sách từ."""
    clicked = Signal(int)

    def __init__(self, stage: int, count: int = 0, due_count: int = 0, parent=None):
        super().__init__(parent)
        self.stage = stage
        self.count = count
        self.due_count = due_count
        self.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self._build_ui()

    def _build_ui(self) -> None:
        cfg = STAGE_COLORS.get(self.stage, STAGE_COLORS[1])
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(
            f"""
            QFrame {{
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
            }}
            QFrame:hover {{
                background-color: {cfg['bg']};
                border-color: {cfg['main']};
            }}
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(4)
        layout.setAlignment(Qt.AlignCenter)

        self.badge_label = QLabel(f"Stage {self.stage}")
        self.badge_label.setAlignment(Qt.AlignCenter)
        self.badge_label.setStyleSheet(
            f"""
            color: {cfg['main']};
            font-size: 11px;
            font-weight: 700;
            background-color: {cfg['bg']};
            border-radius: 6px;
            padding: 2px 8px;
            """
        )
        layout.addWidget(self.badge_label)

        self.count_label = QLabel(str(self.count))
        self.count_label.setAlignment(Qt.AlignCenter)
        self.count_label.setStyleSheet("color: #0F172A; font-size: 22px; font-weight: 800; letter-spacing: -0.5px;")
        layout.addWidget(self.count_label)

        self.name_label = QLabel(cfg['label'])
        self.name_label.setAlignment(Qt.AlignCenter)
        self.name_label.setStyleSheet("color: #64748B; font-size: 11px; font-weight: 600;")
        layout.addWidget(self.name_label)

        if self.due_count > 0:
            self.due_label = QLabel(f"{self.due_count} cần ôn")
            self.due_label.setAlignment(Qt.AlignCenter)
            self.due_label.setStyleSheet("color: #EF4444; font-size: 11px; font-weight: 700;")
            layout.addWidget(self.due_label)
        else:
            self.due_label = QLabel(" ")
            self.due_label.setAlignment(Qt.AlignCenter)
            self.due_label.setStyleSheet("font-size: 11px;")
            layout.addWidget(self.due_label)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.stage)
        super().mousePressEvent(event)

    def update_counts(self, count: int, due_count: int) -> None:
        self.count = count
        self.due_count = due_count
        self.count_label.setText(str(count))
        if due_count > 0:
            self.due_label.setText(f"{due_count} cần ôn")
            self.due_label.setStyleSheet("color: #EF4444; font-size: 11px; font-weight: 700;")
        else:
            self.due_label.setText(" ")


class MemoryProgressWidget(QFrame):
    """Widget tổng hợp Memory Progress: 5 thẻ Stage và thanh tiến trình tỷ lệ."""
    stage_selected = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.stage_cards: Dict[int, StageCardButton] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        self.setStyleSheet(
            """
            QFrame {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            """
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(14)

        header_layout = QHBoxLayout()
        title = QLabel("Tiến trình ghi nhớ (5 Memory Stages)")
        title.setStyleSheet("color: #0F172A; font-size: 15px; font-weight: 700;")
        header_layout.addWidget(title)
        header_layout.addStretch(1)

        self.retention_label = QLabel("Độ bền trí nhớ: 0%")
        self.retention_label.setStyleSheet("color: #10B981; font-size: 13px; font-weight: 700;")
        header_layout.addWidget(self.retention_label)
        layout.addLayout(header_layout)

        # 5 Thẻ Stage
        self.cards_layout = QHBoxLayout()
        self.cards_layout.setSpacing(10)
        for s in range(1, 6):
            card = StageCardButton(stage=s, count=0, due_count=0)
            card.clicked.connect(self._on_card_clicked)
            self.stage_cards[s] = card
            self.cards_layout.addWidget(card)
        layout.addLayout(self.cards_layout)

        # Thanh phân đoạn tỷ lệ (Segmented Bar)
        self.bar_layout = QHBoxLayout()
        self.bar_layout.setSpacing(3)
        self.bar_segments: Dict[int, QFrame] = {}

        for s in range(1, 6):
            seg = QFrame()
            seg.setFixedHeight(6)
            cfg = STAGE_COLORS[s]
            seg.setStyleSheet(f"background-color: {cfg['main']}; border-radius: 3px;")
            self.bar_segments[s] = seg
            self.bar_layout.addWidget(seg, 1)

        layout.addLayout(self.bar_layout)

    def _on_card_clicked(self, stage: int) -> None:
        self.stage_selected.emit(stage)

    def update_data(self, stage_counts: Dict[int, int], stage_due_counts: Dict[int, int]) -> None:
        total = sum(stage_counts.values())

        # Cập nhật từng card
        for s in range(1, 6):
            cnt = stage_counts.get(s, 0)
            due = stage_due_counts.get(s, 0)
            self.stage_cards[s].update_counts(cnt, due)

        # Cập nhật thanh phân đoạn tỷ lệ
        if total > 0:
            for s in range(1, 6):
                cnt = stage_counts.get(s, 0)
                weight = max(1, cnt) if total == 0 else max(1, int((cnt / total) * 100))
                self.bar_layout.setStretch(s - 1, weight)

            weighted_score = sum(stage_counts.get(s, 0) * (s * 20) for s in range(1, 6))
            retention_pct = int(weighted_score / (total * 100) * 100) if total > 0 else 0
            self.retention_label.setText(f"Độ bền trí nhớ: {retention_pct}%")
        else:
            self.retention_label.setText("Chưa có từ vựng")
