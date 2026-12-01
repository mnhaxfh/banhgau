"""
stats_view.py
-------------
Màn hình thống kê chi tiết theo chuẩn UI/UX Pro Max:
- Số liệu tổng quan (StatCards)
- Phân bố 5 Memory Stages
- Hoạt động ôn tập 7 ngày qua
- Hiệu quả theo dạng bài tập & Từ vựng cần lưu ý
"""

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QFrame,
    QProgressBar,
    QScrollArea,
)
from PySide6.QtCore import Qt

from app.stats import (
    get_overall_stats,
    get_question_type_stats,
    get_recent_daily_activity,
    get_hardest_words,
    OverallStats,
)
from app.ui.widgets.stat_card import StatCard
from app.ui.theme import STAGE_COLORS


def clear_layout_items(layout):
    """Xoá sạch sẽ toàn bộ widget con và layout con trong layout tránh bị trùng lặp."""
    while layout.count() > 0:
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.setParent(None)
            widget.deleteLater()
        elif item.layout() is not None:
            clear_layout_items(item.layout())


class StatsView(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("statsView")
        self.setStyleSheet("background-color: #FAF9F6; color: #0F172A;")
        self._build_ui()
        self.refresh_stats()

    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setStyleSheet("background-color: #FAF9F6; border: none;")

        container = QWidget()
        container.setObjectName("scrollContent")
        container.setStyleSheet("background-color: #FAF9F6;")
        self.content_layout = QVBoxLayout(container)
        self.content_layout.setContentsMargins(36, 32, 36, 36)
        self.content_layout.setSpacing(24)


        # Header
        header_layout = QVBoxLayout()
        header_layout.setSpacing(4)
        title = QLabel("Thống kê học tập")
        title.setStyleSheet("color: #0F172A; font-size: 26px; font-weight: 800; letter-spacing: -0.5px;")
        header_layout.addWidget(title)

        subtitle = QLabel("Theo dõi độ bền trí nhớ, hiệu quả ghi nhớ và xu hướng ôn tập qua 5 cấp độ.")
        subtitle.setStyleSheet("color: #64748B; font-size: 13px; font-weight: 500;")
        header_layout.addWidget(subtitle)
        self.content_layout.addLayout(header_layout)

        # 1. Hàng 4 Card chỉ số chính
        stats_row = QHBoxLayout()
        stats_row.setSpacing(14)

        self.card_total = StatCard("📚", "Tổng từ vựng", "0 từ", "Trong sổ tay", "#2563EB")
        self.card_learned = StatCard("🌱", "Đang học (S2-S5)", "0 từ", "Đã vượt Stage 1", "#3B82F6")
        self.card_mastered = StatCard("🏆", "Thành thạo (S5)", "0 từ", "Trí nhớ dài hạn", "#10B981")
        self.card_accuracy = StatCard("🎯", "Độ chính xác", "0%", "Tỷ lệ trả lời đúng", "#F59E0B")

        stats_row.addWidget(self.card_total)
        stats_row.addWidget(self.card_learned)
        stats_row.addWidget(self.card_mastered)
        stats_row.addWidget(self.card_accuracy)
        self.content_layout.addLayout(stats_row)

        # 2. Hai cột: Phân bố 5 Stages (Trái) & Hoạt động 7 ngày gần đây (Phải)
        grid_row = QHBoxLayout()
        grid_row.setSpacing(18)

        # Cột Trái: Phân bố 5 Stages
        self.stage_dist_card = QFrame()
        self.stage_dist_card.setObjectName("statsDistCard")
        self.stage_dist_card.setStyleSheet(
            """
            #statsDistCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            """
        )
        self.stage_dist_layout = QVBoxLayout(self.stage_dist_card)
        self.stage_dist_layout.setContentsMargins(20, 18, 20, 18)
        self.stage_dist_layout.setSpacing(14)


        dist_title = QLabel("Phân bố 5 Memory Stages")
        dist_title.setStyleSheet("color: #0F172A; font-size: 15px; font-weight: 700;")
        self.stage_dist_layout.addWidget(dist_title)

        self.stage_bar_widgets = {}
        for s in range(1, 6):
            cfg = STAGE_COLORS[s]
            s_row = QHBoxLayout()
            s_row.setSpacing(10)

            badge = QLabel(f"Stage {s}")
            badge.setFixedWidth(64)
            badge.setStyleSheet(
                f"""
                color: {cfg['main']};
                background-color: {cfg['bg']};
                border: 1px solid {cfg['border']};
                border-radius: 4px;
                padding: 2px 6px;
                font-size: 11px;
                font-weight: 700;
                """
            )
            s_row.addWidget(badge)

            pbar = QProgressBar()
            pbar.setFixedHeight(8)
            pbar.setTextVisible(False)
            pbar.setStyleSheet(
                f"""
                QProgressBar {{
                    background-color: #F1F5F9;
                    border-radius: 4px;
                    border: none;
                }}
                QProgressBar::chunk {{
                    background-color: {cfg['main']};
                    border-radius: 4px;
                }}
                """
            )
            s_row.addWidget(pbar, 1)

            cnt_lbl = QLabel("0 từ")
            cnt_lbl.setFixedWidth(50)
            cnt_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            cnt_lbl.setStyleSheet("color: #0F172A; font-size: 13px; font-weight: 700;")
            s_row.addWidget(cnt_lbl)

            self.stage_bar_widgets[s] = (pbar, cnt_lbl)
            self.stage_dist_layout.addLayout(s_row)

        grid_row.addWidget(self.stage_dist_card, 1)

        # Cột Phải: Hoạt động ôn tập 7 ngày qua
        self.activity_card = QFrame()
        self.activity_card.setObjectName("statsActCard")
        self.activity_card.setStyleSheet(
            """
            #statsActCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            """
        )
        self.activity_layout = QVBoxLayout(self.activity_card)
        self.activity_layout.setContentsMargins(20, 18, 20, 18)
        self.activity_layout.setSpacing(12)


        act_title = QLabel("Lịch sử ôn tập 7 ngày gần nhất")
        act_title.setStyleSheet("color: #0F172A; font-size: 15px; font-weight: 700;")
        self.activity_layout.addWidget(act_title)

        self.activity_container = QVBoxLayout()
        self.activity_container.setSpacing(8)
        self.activity_layout.addLayout(self.activity_container)

        grid_row.addWidget(self.activity_card, 1)
        self.content_layout.addLayout(grid_row)

        # 3. Hàng: Độ chính xác theo dạng câu hỏi & Từ hay sai
        bottom_row = QHBoxLayout()
        bottom_row.setSpacing(18)

        # Thống kê theo Question Type
        self.qtype_card = QFrame()
        self.qtype_card.setObjectName("statsQtypeCard")
        self.qtype_card.setStyleSheet(
            """
            #statsQtypeCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            """
        )
        self.qtype_layout = QVBoxLayout(self.qtype_card)
        self.qtype_layout.setContentsMargins(20, 18, 20, 18)
        self.qtype_layout.setSpacing(12)

        qtype_title = QLabel("Hiệu quả theo dạng bài tập")
        qtype_title.setStyleSheet("color: #0F172A; font-size: 15px; font-weight: 700;")
        self.qtype_layout.addWidget(qtype_title)

        self.qtype_container = QVBoxLayout()
        self.qtype_container.setSpacing(8)
        self.qtype_layout.addLayout(self.qtype_container)

        bottom_row.addWidget(self.qtype_card, 1)

        # Từ hay trả lời sai (Needs Practice)
        self.hard_card = QFrame()
        self.hard_card.setObjectName("statsHardCard")
        self.hard_card.setStyleSheet(
            """
            #statsHardCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            """
        )
        self.hard_layout = QVBoxLayout(self.hard_card)
        self.hard_layout.setContentsMargins(20, 18, 20, 18)
        self.hard_layout.setSpacing(12)


        hard_title = QLabel("Từ cần chú ý (Hay trả lời sai)")
        hard_title.setStyleSheet("color: #0F172A; font-size: 15px; font-weight: 700;")
        self.hard_layout.addWidget(hard_title)

        self.hard_container = QVBoxLayout()
        self.hard_container.setSpacing(8)
        self.hard_layout.addLayout(self.hard_container)

        bottom_row.addWidget(self.hard_card, 1)

        self.content_layout.addLayout(bottom_row)
        self.content_layout.addStretch(1)

        scroll.setWidget(container)
        main_layout.addWidget(scroll)

    def refresh_stats(self) -> None:
        stats: OverallStats = get_overall_stats()

        # Cập nhật Stat Cards
        self.card_total.update_value(f"{stats.total_vocab} từ", f"{stats.words_due_today} cần ôn hôm nay")
        self.card_learned.update_value(f"{stats.words_learned} từ", "Đã quen thuộc")
        self.card_mastered.update_value(f"{stats.words_mastered} từ", "Khắc sâu trí nhớ")
        self.card_accuracy.update_value(f"{stats.overall_accuracy}%", f"Tốc độ: {stats.avg_response_time}s")

        # Cập nhật thanh phân bố Stage
        total = max(1, stats.total_vocab)
        for s in range(1, 6):
            cnt = stats.stage_counts.get(s, 0)
            pbar, lbl = self.stage_bar_widgets[s]
            pct = int((cnt / total) * 100) if stats.total_vocab > 0 else 0
            pbar.setValue(pct)
            lbl.setText(f"{cnt} từ")

        # Cập nhật Hoạt động 7 ngày - dùng widget bao bọc tránh rác layout
        clear_layout_items(self.activity_container)

        activities = get_recent_daily_activity(7)
        max_rev = max([a.review_count for a in activities] + [1])
        for act in activities:
            row_widget = QWidget()
            row = QHBoxLayout(row_widget)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(10)

            d_lbl = QLabel(act.day_label)
            d_lbl.setFixedWidth(70)
            d_lbl.setStyleSheet("color: #64748B; font-size: 12px; font-weight: 600;")
            row.addWidget(d_lbl)

            act_pbar = QProgressBar()
            act_pbar.setFixedHeight(8)
            act_pbar.setTextVisible(False)
            act_pbar.setMaximum(max_rev)
            act_pbar.setValue(act.review_count)
            act_pbar.setStyleSheet(
                """
                QProgressBar { background-color: #F1F5F9; border-radius: 4px; border: none; }
                QProgressBar::chunk { background-color: #2563EB; border-radius: 4px; }
                """
            )
            row.addWidget(act_pbar, 1)

            c_lbl = QLabel(f"{act.review_count} lượt")
            c_lbl.setFixedWidth(50)
            c_lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            c_lbl.setStyleSheet("color: #0F172A; font-size: 12px; font-weight: 700;")
            row.addWidget(c_lbl)

            self.activity_container.addWidget(row_widget)

        # Cập nhật Hiệu quả theo Question Type
        clear_layout_items(self.qtype_container)

        qstats = get_question_type_stats()
        if not qstats:
            no_q = QLabel("Chưa có dữ liệu bài tập")
            no_q.setStyleSheet("color: #94A3B8; font-size: 13px;")
            self.qtype_container.addWidget(no_q)
        else:
            for qs in qstats:
                row_widget = QWidget()
                row = QHBoxLayout(row_widget)
                row.setContentsMargins(0, 0, 0, 0)

                name_lbl = QLabel(qs.question_type.upper().replace("_", " "))
                name_lbl.setStyleSheet("color: #334155; font-size: 12px; font-weight: 700;")
                row.addWidget(name_lbl, 1)

                acc_lbl = QLabel(f"{qs.accuracy}% ({qs.correct_count}/{qs.total_count})")
                acc_lbl.setStyleSheet("color: #10B981; font-size: 12px; font-weight: 700;")
                row.addWidget(acc_lbl)
                self.qtype_container.addWidget(row_widget)

        # Cập nhật Từ hay sai
        clear_layout_items(self.hard_container)

        hard_words = get_hardest_words(limit=4)
        if not hard_words:
            no_hw = QLabel("Chưa có từ nào bị trả lời sai 🎉")
            no_hw.setStyleSheet("color: #10B981; font-size: 13px; font-weight: 600;")
            self.hard_container.addWidget(no_hw)
        else:
            for hw in hard_words:
                row_widget = QWidget()
                row = QHBoxLayout(row_widget)
                row.setContentsMargins(0, 0, 0, 0)

                w_lbl = QLabel(hw.word)
                w_lbl.setStyleSheet("color: #0F172A; font-size: 14px; font-weight: 700;")
                row.addWidget(w_lbl, 1)

                m_lbl = QLabel(f"Sai {hw.wrong_count} lần (Stage {hw.stage})")
                m_lbl.setStyleSheet("color: #EF4444; font-size: 12px; font-weight: 600;")
                row.addWidget(m_lbl)
                self.hard_container.addWidget(row_widget)
