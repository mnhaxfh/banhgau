"""
stage_view.py
-------------
Màn hình chi tiết của từng Memory Stage (S1 đến S5) theo chuẩn UI/UX Pro Max:
Cho phép xem các từ trong stage đó, hạn ôn tập, và bấm [ Ôn tập Stage X ngay ].
"""

from typing import Optional
from datetime import datetime, date, timedelta
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QComboBox,
    QScrollArea,
    QFrame,
    QMessageBox,
)
from PySide6.QtCore import Qt, Signal

from app.models import STAGE_CONFIGS, UserVocabulary
from app.ui.widgets.stage_badge import StageBadge
from app.ui.widgets.audio_button import AudioButton
from app import notebook


class VocabCard(QFrame):
    delete_requested = Signal(int)

    def __init__(self, vocab: UserVocabulary, show_stage_badge: bool = False, parent=None):
        super().__init__(parent)
        self.vocab = vocab
        self.show_stage_badge = show_stage_badge
        self.setObjectName("vocabCard")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self._build_ui()

    def _build_ui(self) -> None:
        self.setStyleSheet(
            """
            #vocabCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
            }
            #vocabCard:hover {
                border-color: #CBD5E1;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 14)
        layout.setSpacing(8)

        # Header hàng 1: Word + Phonetic + POS + Badge + Audio
        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)

        word_label = QLabel(self.vocab.word)
        word_label.setStyleSheet("color: #0F172A; font-size: 19px; font-weight: 800; letter-spacing: -0.3px;")
        top_layout.addWidget(word_label)

        if self.vocab.phonetic:
            phon_label = QLabel(f"/{self.vocab.phonetic}/")
            phon_label.setStyleSheet("color: #64748B; font-size: 14px; font-weight: 500;")
            top_layout.addWidget(phon_label)

        if self.vocab.pos:
            pos_label = QLabel(self.vocab.pos)
            pos_label.setStyleSheet(
                """
                background-color: #F1F5F9;
                color: #475569;
                border-radius: 4px;
                padding: 2px 6px;
                font-size: 11px;
                font-weight: 700;
                """
            )
            top_layout.addWidget(pos_label)

        if self.show_stage_badge:
            badge = StageBadge(self.vocab.stage, show_name=False)
            top_layout.addWidget(badge)

        top_layout.addStretch(1)

        audio_btn = AudioButton(word=self.vocab.word, text=" 🔊")
        audio_btn.setFixedSize(48, 30)
        top_layout.addWidget(audio_btn)

        layout.addLayout(top_layout)

        # Hàng 2: Meaning
        meaning_label = QLabel(self.vocab.meaning_vi)
        meaning_label.setWordWrap(True)
        meaning_label.setStyleSheet("color: #334155; font-size: 14px; line-height: 1.4;")
        layout.addWidget(meaning_label)

        # Hàng 3: Metadata (Hạn ôn tập, Tỷ lệ đúng, Lượt ôn, Xóa)
        meta_layout = QHBoxLayout()
        meta_layout.setContentsMargins(0, 4, 0, 0)
        meta_layout.setSpacing(12)

        next_rev_text = self._format_next_review(self.vocab.next_review_at)
        due_label = QLabel(f"Ôn tập: {next_rev_text}")
        due_label.setStyleSheet("color: #64748B; font-size: 12px; font-weight: 600;")
        meta_layout.addWidget(due_label)

        acc = (self.vocab.correct_count / max(1, self.vocab.review_count)) * 100
        stats_label = QLabel(f"Đúng: {self.vocab.correct_count}/{self.vocab.review_count} ({int(acc)}%)")
        stats_label.setStyleSheet("color: #94A3B8; font-size: 12px;")
        meta_layout.addWidget(stats_label)

        meta_layout.addStretch(1)

        del_btn = QPushButton("Xoá")
        del_btn.setFixedSize(50, 26)
        del_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        del_btn.setStyleSheet(
            """
            QPushButton {
                background: transparent;
                color: #EF4444;
                border: 1px solid #FECACA;
                border-radius: 6px;
                font-size: 11px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #FEF2F2;
            }
            """
        )
        del_btn.clicked.connect(lambda: self.delete_requested.emit(self.vocab.word_id))
        meta_layout.addWidget(del_btn)

        layout.addLayout(meta_layout)

    def _format_next_review(self, next_iso: str) -> str:
        if not next_iso:
            return "Hôm nay"
        try:
            target_date = datetime.fromisoformat(next_iso).date()
            today = date.today()
            if target_date <= today:
                return "⚡ Đã tới hạn hôm nay"
            elif target_date == today + timedelta(days=1):
                return "Ngày mai"
            else:
                days_left = (target_date - today).days
                return f"Sau {days_left} ngày ({target_date.strftime('%d/%m')})"
        except Exception:
            return next_iso[:10]


class StageView(QWidget):
    back_requested = Signal()
    vocabulary_removed = Signal()
    start_stage_review = Signal(int)  # stage

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("stageView")
        self.setStyleSheet("background-color: #FAF9F6; color: #0F172A;")
        self.stage = 1
        self._build_ui()


    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(36, 32, 36, 32)
        main_layout.setSpacing(18)

        # 1. Header Bar: Nút quay lại + Tiêu đề Stage + Nút Ôn tập Stage
        header_layout = QHBoxLayout()
        header_layout.setSpacing(16)

        self.back_btn = QPushButton("← Trang chủ")
        self.back_btn.setFixedHeight(38)
        self.back_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.back_btn.setStyleSheet(
            """
            QPushButton {
                background: #FFFFFF;
                border: 1.5px solid #E2E8F0;
                border-radius: 8px;
                color: #475569;
                padding: 0px 14px;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: #F8FAFC;
                border-color: #CBD5E1;
                color: #0F172A;
            }
            """
        )
        self.back_btn.clicked.connect(self.back_requested.emit)
        header_layout.addWidget(self.back_btn)

        title_layout = QVBoxLayout()
        title_layout.setSpacing(4)
        self.title_label = QLabel("Stage 1 - Từ mới")
        self.title_label.setStyleSheet("color: #0F172A; font-size: 22px; font-weight: 800; letter-spacing: -0.4px;")
        title_layout.addWidget(self.title_label)

        self.review_status = QLabel()
        self.review_status.setStyleSheet("color: #475569; font-size: 13px;")
        self.review_status.setWordWrap(True)
        self.sub_label = QLabel("Mô tả cấp độ ghi nhớ")
        self.sub_label.setStyleSheet("color: #64748B; font-size: 13px; font-weight: 500;")
        title_layout.addWidget(self.sub_label)
        title_layout.addWidget(self.review_status)
        header_layout.addLayout(title_layout, 1)

        self.review_stage_btn = QPushButton("⚡ Ôn tập Stage này")
        self.review_stage_btn.setFixedHeight(40)
        self.review_stage_btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.review_stage_btn.setStyleSheet(
            """
            QPushButton {
                background-color: #10B981;
                color: #FFFFFF;
                border: none;
                border-radius: 20px;
                padding: 0px 20px;
                font-size: 13px;
                font-weight: 700;
            }
            QPushButton:hover { background-color: #059669; }
            QPushButton:pressed { background-color: #047857; }
            """
        )
        self.review_stage_btn.clicked.connect(lambda: self.start_stage_review.emit(self.stage))
        header_layout.addWidget(self.review_stage_btn)

        main_layout.addLayout(header_layout)

        # 2. Thanh lọc / Tìm kiếm
        filter_bar = QHBoxLayout()
        filter_bar.setSpacing(12)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Tìm kiếm từ hoặc nghĩa trong stage này...")
        self.search_box.setFixedHeight(40)
        self.search_box.setStyleSheet(
            """
            QLineEdit {
                background-color: #FFFFFF;
                border: 1.5px solid #CBD5E1;
                border-radius: 8px;
                padding: 6px 14px;
                font-size: 13px;
                color: #0F172A;
            }
            QLineEdit:focus { border-color: #10B981; }
            """
        )
        self.search_box.textChanged.connect(self._on_filter_changed)
        filter_bar.addWidget(self.search_box, 1)

        self.sort_combo = QComboBox()
        self.sort_combo.setFixedHeight(40)
        self.sort_combo.addItems([
            "Hạn ôn tập gần nhất",
            "Từ A - Z",
            "Tỷ lệ đúng cao nhất",
            "Mới thêm gần đây",
        ])
        self.sort_combo.setStyleSheet(
            """
            QComboBox {
                background-color: #FFFFFF;
                border: 1.5px solid #CBD5E1;
                border-radius: 8px;
                padding: 6px 14px;
                font-weight: 600;
                color: #334155;
            }
            QComboBox:focus { border-color: #10B981; }
            """
        )
        self.sort_combo.currentIndexChanged.connect(self._on_filter_changed)
        filter_bar.addWidget(self.sort_combo)

        main_layout.addLayout(filter_bar)

        # 3. Danh sách từ vựng trong ScrollArea
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("background-color: #FAF9F6; border: none;")

        self.cards_container = QWidget()
        self.cards_container.setObjectName("scrollContent")
        self.cards_container.setStyleSheet("background-color: #FAF9F6;")
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setContentsMargins(0, 8, 0, 8)
        self.cards_layout.setSpacing(10)

        self.scroll_area.setWidget(self.cards_container)
        main_layout.addWidget(self.scroll_area, 1)


    def load_stage(self, stage: int) -> None:
        self.stage = stage
        cfg = STAGE_CONFIGS.get(stage, STAGE_CONFIGS[1])
        self.title_label.setText(cfg.title)
        self.sub_label.setText(f"{cfg.description} • Chu kỳ ôn mặc định: {cfg.interval_display}")
        self._refresh_list()

    def _on_filter_changed(self) -> None:
        self._refresh_list()

    def _refresh_list(self) -> None:
        while self.cards_layout.count() > 0:
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        sort_map = {
            0: "due",
            1: "word",
            2: "accuracy",
            3: "recent",
        }
        order_by = sort_map.get(self.sort_combo.currentIndex(), "due")
        search_query = self.search_box.text().strip()

        vocabs = notebook.get_user_vocabularies(
            stage=self.stage,
            search_query=search_query,
            order_by=order_by,
        )

        if not vocabs:
            empty_box = QFrame()
            empty_box.setStyleSheet(
                """
                QFrame {
                    background-color: #FFFFFF;
                    border: 1.5px dashed #CBD5E1;
                    border-radius: 12px;
                    padding: 32px;
                }
                """
            )
            empty_layout = QVBoxLayout(empty_box)
            empty_layout.setAlignment(Qt.AlignCenter)
            lbl = QLabel(f"Chưa có từ vựng nào trong Stage {self.stage}")
            lbl.setStyleSheet("color: #94A3B8; font-size: 14px; font-weight: 600;")
            empty_layout.addWidget(lbl)
            self.cards_layout.addWidget(empty_box)
            self.cards_layout.addStretch(1)
            return

        for v in vocabs:
            card = VocabCard(v, show_stage_badge=False)
            card.delete_requested.connect(self._on_delete_word)
            self.cards_layout.addWidget(card)

        self.cards_layout.addStretch(1)

    def refresh_review_status(self, count: int) -> None:
        self.review_stage_btn.setVisible(count > 0)
        self.review_stage_btn.setText(f"Ôn mốc {self.stage} ({count} từ)")
        self.review_status.setText("" if count else notebook.review_wait_message(self.stage))
        self.review_status.setVisible(count == 0)

    def _on_delete_word(self, word_id: int) -> None:
        reply = QMessageBox.question(
            self,
            "Xác nhận xoá",
            "Bạn có chắc muốn xoá từ này khỏi sổ tay không?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply == QMessageBox.Yes:
            notebook.remove_word(word_id)
            self._refresh_list()
            self.vocabulary_removed.emit()
