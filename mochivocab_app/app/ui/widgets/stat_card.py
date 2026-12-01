"""
stat_card.py
------------
Widget hiển thị chỉ số thống kê (Stat Card) sạch sẽ, hiện đại theo chuẩn UI/UX Pro Max.
Không dùng shadow nặng hay màu sắc chói mắt.
"""

from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel
from PySide6.QtCore import Qt


class StatCard(QFrame):
    def __init__(
        self,
        icon: str,
        title: str,
        value: str,
        subtitle: str = "",
        accent_color: str = "#10B981",
        parent=None,
    ):
        super().__init__(parent)
        self.setObjectName("statCard")
        self.accent_color = accent_color
        self._build_ui(icon, title, value, subtitle)

    def _build_ui(self, icon: str, title: str, value: str, subtitle: str) -> None:
        self.setFrameShape(QFrame.StyledPanel)
        self.setStyleSheet(
            """
            #statCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
            }
            #statCard:hover {
                border-color: #CBD5E1;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(6)

        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(0, 0, 0, 0)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("color: #64748B; font-size: 13px; font-weight: 600;")
        header_layout.addWidget(self.title_label)
        header_layout.addStretch(1)

        self.icon_label = QLabel(icon)
        self.icon_label.setStyleSheet(
            f"""
            background-color: {self.accent_color}14;
            color: {self.accent_color};
            font-size: 14px;
            font-weight: bold;
            padding: 3px 7px;
            border-radius: 6px;
            """
        )
        header_layout.addWidget(self.icon_label)
        layout.addLayout(header_layout)

        self.value_label = QLabel(value)
        self.value_label.setStyleSheet("color: #0F172A; font-size: 24px; font-weight: 800; letter-spacing: -0.5px;")
        layout.addWidget(self.value_label)

        if subtitle:
            self.sub_label = QLabel(subtitle)
            self.sub_label.setStyleSheet("color: #94A3B8; font-size: 12px; font-weight: 500;")
            layout.addWidget(self.sub_label)

    def update_value(self, value: str, subtitle: str = "") -> None:
        self.value_label.setText(value)
        if subtitle and hasattr(self, 'sub_label'):
            self.sub_label.setText(subtitle)
