"""
stage_badge.py
--------------
Widget hiển thị huy hiệu (Badge) cho 5 Memory Stages với màu sắc đặc trưng.
"""

from PySide6.QtWidgets import QLabel
from PySide6.QtCore import Qt
from app.ui.theme import STAGE_COLORS


class StageBadge(QLabel):
    def __init__(self, stage: int, show_name: bool = True, parent=None):
        super().__init__(parent)
        self.stage = max(1, min(5, stage))
        self.show_name = show_name
        self._update_ui()

    def set_stage(self, stage: int) -> None:
        self.stage = max(1, min(5, stage))
        self._update_ui()

    def _update_ui(self) -> None:
        cfg = STAGE_COLORS.get(self.stage, STAGE_COLORS[1])
        text = f"Stage {self.stage}"
        if self.show_name:
            text = f"Stage {self.stage} • {cfg['label']}"
        self.setText(text)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(
            f"""
            QLabel {{
                background-color: {cfg['bg']};
                color: {cfg['main']};
                border: 1px solid {cfg['border']};
                border-radius: 6px;
                padding: 3px 8px;
                font-size: 11px;
                font-weight: 700;
            }}
            """
        )
