"""
review_hub_view.py
------------------
Màn hình Trung tâm Ôn tập (Review Hub) theo chu kỳ 5 Memory Stages:
- Hiển thị trực quan biểu đồ cột 5 Stages (số lượng từ, số từ tới hạn cbi ôn tập)
  lấy cảm hứng từ thiết kế chuẩn của MochiMochi.
- Nút bấm [ Ôn tập ngay ] to rõ ràng, nổi bật.
- Không tự ý nhảy thẳng vào bài tập câu hỏi khi bấm tab "Ôn tập".
- Hỗ trợ chọn ôn tập riêng từng Stage hoặc toàn bộ từ tới hạn.
"""

from typing import Optional, Dict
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

from app import notebook

# Bảng màu 5 Stages chuẩn mực, tương phản cao, sống động
STAGE_BAR_CONFIGS = {
    1: {
        "name": "Từ mới",
        "sub": "Làm quen",
        "color": "#EF4444",         # Coral Red
        "color_hover": "#DC2626",
        "bg_soft": "#FEF2F2",
        "text": "#991B1B",
    },
    2: {
        "name": "Nhận biết",
        "sub": "Ghi nhớ sơ",
        "color": "#F59E0B",         # Warm Amber Yellow
        "color_hover": "#D97706",
        "bg_soft": "#FFFBEB",
        "text": "#92400E",
    },
    3: {
        "name": "Ghi nhớ",
        "sub": "Khắc sâu",
        "color": "#06B6D4",         # Cyan / Sky
        "color_hover": "#0891B2",
        "bg_soft": "#ECFEFF",
        "text": "#155E75",
    },
    4: {
        "name": "Ngữ cảnh",
        "sub": "Vận dụng",
        "color": "#3B82F6",         # Royal Blue
        "color_hover": "#2563EB",
        "bg_soft": "#EFF6FF",
        "text": "#1E40AF",
    },
    5: {
        "name": "Thành thạo",
        "sub": "Dài hạn",
        "color": "#10B981",         # Emerald Green
        "color_hover": "#059669",
        "bg_soft": "#ECFDF5",
        "text": "#065F46",
    },
}


class StageColumnItem(QWidget):
    """Một cột biểu diễn cho 1 Stage: Số từ bên trên, Cột màu bo tròn, Số thứ tự và Nhãn."""
    clicked = Signal(int)  # stage

    def __init__(self, stage: int, parent=None):
        super().__init__(parent)
        self.stage = stage
        self.cfg = STAGE_BAR_CONFIGS[stage]
        self.word_count = 0
        self.due_count = 0
        self._build_ui()

    def _build_ui(self) -> None:
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 0, 4, 0)
        layout.setSpacing(6)
        layout.setAlignment(Qt.AlignBottom | Qt.AlignHCenter)

        # 1. Badge số từ tới hạn (nếu có)
        self.due_badge = QLabel("")
        self.due_badge.setAlignment(Qt.AlignCenter)
        self.due_badge.setStyleSheet(
            """
            QLabel {
                background-color: #FEF2F2;
                color: #EF4444;
                border: 1px solid #FECACA;
                border-radius: 9px;
                padding: 1px 6px;
                font-size: 11px;
                font-weight: 700;
            }
            """
        )
        self.due_badge.setFixedHeight(18)
        self.due_badge.hide()
        layout.addWidget(self.due_badge, alignment=Qt.AlignHCenter)

        # 2. Nhãn hiển thị số từ: "3 từ"
        self.count_label = QLabel("0 từ")
        self.count_label.setAlignment(Qt.AlignCenter)
        self.count_label.setStyleSheet(
            "color: #0F172A; font-size: 15px; font-weight: 800; letter-spacing: -0.2px;"
        )
        layout.addWidget(self.count_label, alignment=Qt.AlignHCenter)

        # 3. Cột bar (Clickable QFrame với đỉnh bo tròn)
        self.bar = QPushButton()
        self.bar.setFixedWidth(64)
        self.bar.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.bar.clicked.connect(lambda: self.clicked.emit(self.stage))
        layout.addWidget(self.bar, alignment=Qt.AlignHCenter)

        self._update_bar_height(0, 1)

    def _update_bar_height(self, count: int, max_val: int) -> None:
        # Chiều cao min 10px (vẫn có chóp màu khi 0 từ như mockup), max 170px
        min_h = 10
        max_h = 170
        if max_val > 0:
            ratio = count / max_val
            h = int(min_h + ratio * (max_h - min_h))
        else:
            h = min_h

        self.bar.setFixedHeight(h)
        col = self.cfg["color"]
        col_hover = self.cfg["color_hover"]

        self.bar.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {col};
                border: none;
                border-top-left-radius: 18px;
                border-top-right-radius: 18px;
                border-bottom-left-radius: 0px;
                border-bottom-right-radius: 0px;
            }}
            QPushButton:hover {{
                background-color: {col_hover};
            }}
            """
        )

    def set_data(self, count: int, due_count: int, max_val: int) -> None:
        self.word_count = count
        self.due_count = due_count
        self.count_label.setText(f"{count} từ")

        if due_count > 0:
            self.due_badge.setText(f"⚡ {due_count}")
            self.due_badge.show()
        else:
            self.due_badge.hide()

        self._update_bar_height(count, max_val)

        tooltip = (
            f"Stage {self.stage}: {self.cfg['name']}\n"
            f"• Tổng số từ: {count}\n"
            f"• Cần ôn ngay: {due_count} từ\n"
            f"(Bấm vào để ôn tập riêng Stage này)"
        )
        self.setToolTip(tooltip)
        self.bar.setToolTip(tooltip)


class ReviewHubView(QWidget):
    """Màn hình Tổng quan Ôn tập (Review Hub) trước khi bắt đầu bài làm."""
    start_review_requested = Signal(object)  # stage: Optional[int] (None = tất cả từ tới hạn)
    open_stage_details = Signal(int)         # stage: int

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("reviewHubView")
        self.setStyleSheet("background-color: transparent; color: #0F172A;")
        self.column_items: Dict[int, StageColumnItem] = {}
        self._build_ui()
        self.refresh_data()

    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("background-color: transparent; border: none;")
        scroll.viewport().setStyleSheet("background-color: transparent;")
        scroll.verticalScrollBar().valueChanged.connect(lambda _: scroll.viewport().update())

        container = QWidget()
        container.setObjectName("scrollContent")
        container.setStyleSheet("background-color: transparent;")
        layout = QVBoxLayout(container)
        layout.setContentsMargins(36, 32, 36, 36)
        layout.setSpacing(28)

        # 1. Header Màn hình
        header = QVBoxLayout()
        header.setSpacing(6)
        title = QLabel("Trung tâm Ôn tập (5 Memory Stages)")
        title.setStyleSheet("color: #0F172A; font-size: 26px; font-weight: 800; letter-spacing: -0.5px;")
        header.addWidget(title)

        subtitle = QLabel("Theo dõi độ bền trí nhớ của từng nhóm từ vựng và bắt đầu phiên ôn luyện đúng thời điểm vàng.")
        subtitle.setStyleSheet("color: #64748B; font-size: 14px; font-weight: 500;")
        header.addWidget(subtitle)
        layout.addLayout(header)

        # 2. Khung Thẻ Biểu đồ 5 Cột (Stage Visual Chart Card)
        chart_card = QFrame()
        chart_card.setObjectName("stageChartCard")
        chart_card.setStyleSheet(
            """
            #stageChartCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 18px;
            }
            """
        )
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(32, 28, 32, 24)
        chart_layout.setSpacing(0)

        # Tiêu đề nhỏ bên trong Card
        card_header = QHBoxLayout()
        card_title = QLabel("Phân bố số lượng từ vựng qua 5 cấp độ ghi nhớ")
        card_title.setStyleSheet("color: #0F172A; font-size: 15px; font-weight: 700;")
        card_header.addWidget(card_title)
        card_header.addStretch(1)

        self.retention_rate_label = QLabel("Độ bền trí nhớ: 0%")
        self.retention_rate_label.setStyleSheet(
            """
            background-color: #ECFDF5;
            color: #065F46;
            border: 1px solid #A7F3D0;
            border-radius: 8px;
            padding: 4px 10px;
            font-size: 12px;
            font-weight: 700;
            """
        )
        card_header.addWidget(self.retention_rate_label)
        chart_layout.addLayout(card_header)
        chart_layout.addSpacing(20)

        # Hàng 5 cột biểu đồ
        columns_row = QHBoxLayout()
        columns_row.setSpacing(18)
        columns_row.setAlignment(Qt.AlignBottom | Qt.AlignHCenter)

        for s in range(1, 6):
            col_item = StageColumnItem(s)
            col_item.clicked.connect(self._on_stage_clicked)
            self.column_items[s] = col_item
            columns_row.addWidget(col_item)

        chart_layout.addLayout(columns_row)

        # Baseline: Thanh ngang dưới chân 5 cột
        baseline = QFrame()
        baseline.setFixedHeight(3)
        baseline.setStyleSheet("background-color: #CBD5E1; border-radius: 1.5px;")
        chart_layout.addWidget(baseline)
        chart_layout.addSpacing(10)

        # Hàng số Stage và tên Stage dưới baseline
        labels_row = QHBoxLayout()
        labels_row.setSpacing(18)
        labels_row.setAlignment(Qt.AlignHCenter)

        for s in range(1, 6):
            cfg = STAGE_BAR_CONFIGS[s]
            s_box = QWidget()
            s_box.setFixedWidth(64)
            s_layout = QVBoxLayout(s_box)
            s_layout.setContentsMargins(0, 0, 0, 0)
            s_layout.setSpacing(2)
            s_layout.setAlignment(Qt.AlignCenter)

            num_lbl = QLabel(str(s))
            num_lbl.setAlignment(Qt.AlignCenter)
            num_lbl.setStyleSheet("color: #0F172A; font-size: 20px; font-weight: 800;")
            s_layout.addWidget(num_lbl)

            name_lbl = QLabel(cfg["name"])
            name_lbl.setAlignment(Qt.AlignCenter)
            name_lbl.setStyleSheet(f"color: {cfg['color']}; font-size: 12px; font-weight: 700;")
            s_layout.addWidget(name_lbl)

            sub_lbl = QLabel(cfg["sub"])
            sub_lbl.setAlignment(Qt.AlignCenter)
            sub_lbl.setStyleSheet("color: #94A3B8; font-size: 11px; font-weight: 500;")
            s_layout.addWidget(sub_lbl)

            labels_row.addWidget(s_box)

        chart_layout.addLayout(labels_row)
        layout.addWidget(chart_card)

        # 3. Callout Trạng thái Ôn tập & Nút bấm chính "Ôn tập ngay"
        action_card = QFrame()
        action_card.setObjectName("reviewActionCard")
        action_card.setStyleSheet(
            """
            #reviewActionCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 18px;
                padding: 24px;
            }
            """
        )
        act_layout = QVBoxLayout(action_card)
        act_layout.setContentsMargins(24, 24, 24, 24)
        act_layout.setSpacing(16)
        act_layout.setAlignment(Qt.AlignCenter)

        # Dòng trạng thái nổi bật: "Đến giờ ôn tập: X từ"
        self.due_status_label = QLabel("Đến giờ ôn tập: 0 từ")
        self.due_status_label.setAlignment(Qt.AlignCenter)
        self.due_status_label.setStyleSheet(
            "color: #0F172A; font-size: 22px; font-weight: 800; letter-spacing: -0.3px;"
        )
        act_layout.addWidget(self.due_status_label)

        self.due_sub_label = QLabel("Hệ thống đã tính toán các từ vựng cần ôn lại ngay để tối ưu hóa trí nhớ dài hạn.")
        self.due_sub_label.setAlignment(Qt.AlignCenter)
        self.due_sub_label.setWordWrap(True)
        self.due_sub_label.setStyleSheet("color: #64748B; font-size: 14px; font-weight: 500;")
        act_layout.addWidget(self.due_sub_label)
        act_layout.addSpacing(6)

        # NÚT BẤM CHÍNH (Juicy Emerald Green Pill Button)
        self.start_btn = QPushButton("Ôn tập ngay")
        self.start_btn.setFixedHeight(54)
        self.start_btn.setMinimumWidth(260)
        self.start_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.start_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #10B981;
                color: #FFFFFF;
                border: none;
                border-radius: 27px;
                font-size: 17px;
                font-weight: 800;
                padding: 0px 36px;
                letter-spacing: 0.2px;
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
        act_layout.addWidget(self.start_btn, alignment=Qt.AlignCenter)

        layout.addWidget(action_card)

        # 4. Hàng nút ôn nhanh từng Stage riêng biệt
        stage_strip = QHBoxLayout()
        stage_strip.setSpacing(10)
        stage_strip.setAlignment(Qt.AlignCenter)

        strip_label = QLabel("Ôn riêng từng cấp độ:")
        strip_label.setStyleSheet("color: #64748B; font-size: 13px; font-weight: 600;")
        stage_strip.addWidget(strip_label)

        self.stage_review_buttons = {}
        for s in range(1, 6):
            cfg = STAGE_BAR_CONFIGS[s]
            btn = QPushButton(f"Stage {s}")
            btn.setFixedHeight(34)
            btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
            btn.setStyleSheet(
                f"""
                QPushButton {{
                    background-color: #FFFFFF;
                    color: {cfg['color']};
                    border: 1.5px solid #CBD5E1;
                    border-radius: 17px;
                    padding: 0px 14px;
                    font-size: 12px;
                    font-weight: 700;
                }}
                QPushButton:hover {{
                    background-color: {cfg['bg_soft']};
                    border-color: {cfg['color']};
                }}
                """
            )
            btn.clicked.connect(lambda _c, st=s: self.start_review_requested.emit(st))
            stage_strip.addWidget(btn)
            self.stage_review_buttons[s] = btn

        layout.addLayout(stage_strip)
        layout.addStretch(1)

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def refresh_data(self) -> None:
        """Đọc dữ liệu thực tế từ database và vẽ lại biểu đồ 5 Stages."""
        counts = notebook.get_stage_counts()
        due_counts = notebook.get_stage_due_counts()
        total_words = sum(counts.values())
        total_due = sum(due_counts.values())

        max_val = max(counts.values()) if counts else 1
        if max_val < 1:
            max_val = 1

        for s in range(1, 6):
            c = counts.get(s, 0)
            d = due_counts.get(s, 0)
            self.column_items[s].set_data(c, d, max_val)
            self.stage_review_buttons[s].setEnabled(c > 0)

        # Tính độ bền trí nhớ (Weighted average: S1=10%, S2=30%, S3=60%, S4=85%, S5=100%)
        if total_words > 0:
            weights = {1: 0.1, 2: 0.3, 3: 0.6, 4: 0.85, 5: 1.0}
            weighted = sum(counts.get(s, 0) * weights[s] for s in range(1, 6))
            retention = int((weighted / total_words) * 100)
        else:
            retention = 0

        self.retention_rate_label.setText(f"Độ bền trí nhớ: {retention}%")

        self.start_btn.setVisible(total_due > 0)
        if total_due > 0:
            self.due_status_label.setText(f"Đến giờ ôn tập: {total_due} từ")
            self.due_sub_label.setText("Phiên ôn gồm các từ đã đến hạn.")
            self.start_btn.setText(f"Ôn tập ngay ({total_due} từ)")
        else:
            self.due_status_label.setText(
                "Chưa có từ đến hạn" if total_words else "Sổ tay chưa có từ vựng nào"
            )
            self.due_sub_label.setText(notebook.review_wait_message())

    def _on_stage_clicked(self, stage: int) -> None:
        self.open_stage_details.emit(stage)

    def _on_start_clicked(self) -> None:
        self.start_review_requested.emit(None)
