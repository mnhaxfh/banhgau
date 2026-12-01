"""
notebook_view.py
----------------
Quản lý toàn bộ sổ tay từ vựng: tìm kiếm, lọc theo 5 Memory Stages hoặc từ tới hạn,
phát âm thanh, xem ngày ôn tiếp theo và xoá từ theo chuẩn UI/UX Pro Max.
"""

from typing import Optional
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

from app.ui.views.stage_view import VocabCard
from app.models import STAGE_CONFIGS, UserVocabulary
from app import notebook


class NotebookView(QWidget):
    open_stage_requested = Signal(int)
    vocabulary_removed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("notebookView")
        self.setStyleSheet("background-color: transparent; color: #0F172A;")
        self.current_filter_stage: Optional[int] = None
        self.filter_only_due = False
        self.stage_filter_buttons = []
        self._build_ui()
        self.refresh_list()


    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(36, 32, 36, 32)
        main_layout.setSpacing(18)

        # 1. Header
        header_layout = QHBoxLayout()
        title_layout = QVBoxLayout()
        title_layout.setSpacing(4)
        title = QLabel("Sổ tay từ vựng")
        title.setStyleSheet("color: #0F172A; font-size: 26px; font-weight: 800; letter-spacing: -0.5px;")
        title_layout.addWidget(title)

        self.subtitle = QLabel("Quản lý toàn bộ từ vựng và cấp độ ghi nhớ trong sổ tay của bạn.")
        self.subtitle.setStyleSheet("color: #64748B; font-size: 13px; font-weight: 500;")
        title_layout.addWidget(self.subtitle)
        header_layout.addLayout(title_layout, 1)

        self.count_badge = QLabel("0 từ vựng")
        self.count_badge.setStyleSheet(
            """
            background-color: #ECFDF5;
            color: #065F46;
            font-size: 13px;
            font-weight: 700;
            padding: 6px 14px;
            border-radius: 12px;
            border: 1px solid #A7F3D0;
            """
        )
        header_layout.addWidget(self.count_badge)
        main_layout.addLayout(header_layout)

        # 2. Bộ lọc Stage (Filter Pills)
        filter_pills_layout = QHBoxLayout()
        filter_pills_layout.setSpacing(8)

        self.btn_all = self._create_pill_button("Tất cả", None)
        filter_pills_layout.addWidget(self.btn_all)

        for s in range(1, 6):
            btn = self._create_pill_button(f"Stage {s}", s)
            filter_pills_layout.addWidget(btn)

        self.btn_due = self._create_pill_button("⚡ Cần ôn ngay", "due")
        filter_pills_layout.addWidget(self.btn_due)

        filter_pills_layout.addStretch(1)
        main_layout.addLayout(filter_pills_layout)

        # 3. Thanh tìm kiếm & sắp xếp
        search_row = QHBoxLayout()
        search_row.setSpacing(12)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Tìm kiếm từ tiếng Anh hoặc nghĩa tiếng Việt...")
        self.search_box.setFixedHeight(42)
        self.search_box.setStyleSheet(
            """
            QLineEdit {
                background-color: #FFFFFF;
                border: 1.5px solid #CBD5E1;
                border-radius: 10px;
                padding: 6px 14px;
                font-size: 14px;
                color: #0F172A;
            }
            QLineEdit:focus {
                border-color: #10B981;
            }
            """
        )
        self.search_box.textChanged.connect(self._on_search_changed)
        search_row.addWidget(self.search_box, 1)

        self.sort_combo = QComboBox()
        self.sort_combo.setFixedHeight(42)
        self.sort_combo.addItems([
            "Hạn ôn tập gần nhất",
            "Cấp độ Stage (S1 -> S5)",
            "Từ A - Z",
            "Tỷ lệ đúng cao nhất",
            "Mới thêm gần đây",
        ])
        self.sort_combo.setStyleSheet(
            """
            QComboBox {
                background-color: #FFFFFF;
                border: 1.5px solid #CBD5E1;
                border-radius: 10px;
                padding: 6px 14px;
                font-weight: 600;
                color: #334155;
            }
            QComboBox:focus {
                border-color: #10B981;
            }
            """
        )
        self.sort_combo.currentIndexChanged.connect(self._on_search_changed)
        search_row.addWidget(self.sort_combo)

        main_layout.addLayout(search_row)

        # 4. Danh sách từ vựng trong Scroll Area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("background-color: transparent; border: none;")
        self.scroll_area.viewport().setStyleSheet("background-color: transparent;")
        self.scroll_area.verticalScrollBar().valueChanged.connect(lambda _: self.scroll_area.viewport().update())

        self.cards_container = QWidget()
        self.cards_container.setObjectName("scrollContent")
        self.cards_container.setStyleSheet("background-color: transparent;")
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setContentsMargins(0, 8, 0, 8)
        self.cards_layout.setSpacing(10)

        self.scroll_area.setWidget(self.cards_container)
        main_layout.addWidget(self.scroll_area, 1)


    def _create_pill_button(self, label: str, target_val) -> QPushButton:
        btn = QPushButton(label)
        btn.setFixedHeight(34)
        btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        btn.setProperty("targetVal", target_val)
        btn.clicked.connect(lambda: self._on_pill_clicked(btn, target_val))
        self.stage_filter_buttons.append(btn)
        self._update_pill_style(btn, active=(target_val is None))
        return btn

    def _update_pill_style(self, btn: QPushButton, active: bool) -> None:
        if active:
            btn.setStyleSheet(
                """
                QPushButton {
                    background-color: #10B981;
                    color: #FFFFFF;
                    border: none;
                    border-radius: 17px;
                    padding: 0px 16px;
                    font-size: 13px;
                    font-weight: 700;
                }
                """
            )
        else:
            btn.setStyleSheet(
                """
                QPushButton {
                    background-color: #FFFFFF;
                    color: #64748B;
                    border: 1px solid #E2E8F0;
                    border-radius: 17px;
                    padding: 0px 16px;
                    font-size: 13px;
                    font-weight: 600;
                }
                QPushButton:hover {
                    background-color: #F8FAFC;
                    color: #0F172A;
                    border-color: #CBD5E1;
                }
                """
            )

    def _on_pill_clicked(self, clicked_btn: QPushButton, target_val) -> None:
        for b in self.stage_filter_buttons:
            self._update_pill_style(b, active=(b is clicked_btn))

        if target_val == "due":
            self.filter_only_due = True
            self.current_filter_stage = None
        elif isinstance(target_val, int):
            self.filter_only_due = False
            self.current_filter_stage = target_val
        else:
            self.filter_only_due = False
            self.current_filter_stage = None

        self.refresh_list()

    def _on_search_changed(self) -> None:
        self.refresh_list()

    def refresh_list(self) -> None:
        # Xoá card cũ
        while self.cards_layout.count() > 0:
            item = self.cards_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        sort_map = {
            0: "due",
            1: "stage",
            2: "word",
            3: "accuracy",
            4: "recent",
        }
        order_by = sort_map.get(self.sort_combo.currentIndex(), "due")
        search_query = self.search_box.text().strip()

        if self.filter_only_due:
            vocabs = notebook.get_due_user_vocabularies()
            if search_query:
                q = search_query.lower()
                vocabs = [v for v in vocabs if q in v.word.lower() or q in v.meaning_vi.lower()]
        else:
            vocabs = notebook.get_user_vocabularies(
                stage=self.current_filter_stage,
                search_query=search_query,
                order_by=order_by,
            )

        self.count_badge.setText(f"{len(vocabs)} từ vựng")

        if not vocabs:
            empty_box = QFrame()
            empty_box.setStyleSheet(
                """
                QFrame {
                    background-color: #FFFFFF;
                    border: 1.5px dashed #CBD5E1;
                    border-radius: 14px;
                    padding: 36px;
                }
                """
            )
            empty_layout = QVBoxLayout(empty_box)
            empty_layout.setAlignment(Qt.AlignCenter)
            lbl = QLabel("Không tìm thấy từ vựng nào phù hợp")
            lbl.setStyleSheet("color: #94A3B8; font-size: 14px; font-weight: 600;")
            empty_layout.addWidget(lbl)
            self.cards_layout.addWidget(empty_box)
            self.cards_layout.addStretch(1)
            return

        for v in vocabs:
            card = VocabCard(v, show_stage_badge=True)
            card.delete_requested.connect(self._on_delete_word)
            self.cards_layout.addWidget(card)

        self.cards_layout.addStretch(1)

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
            self.refresh_list()
            self.vocabulary_removed.emit()
