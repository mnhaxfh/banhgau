"""
dictionary_view.py
------------------
Màn hình tra cứu từ điển Anh-Việt tích hợp FTS5 cực nhanh (>100,000 từ),
kèm phát âm thanh và thêm vào sổ tay (tự động vào Stage 1) theo chuẩn UI/UX Pro Max.
"""

from typing import Optional
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QPushButton,
    QFrame,
    QMessageBox,
)
from PySide6.QtCore import Qt, Signal

from app import dictionary, notebook
from app.dictionary import DictEntry
from app.ui.widgets.audio_button import AudioButton


class DictionaryView(QWidget):
    word_added_to_notebook = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setObjectName("dictionaryView")
        self.setStyleSheet("background-color: transparent; color: #0F172A;")
        self._current_entry: Optional[DictEntry] = None
        self._build_ui()
        self._load_initial_suggestions()


    def _load_initial_suggestions(self) -> None:
        self.result_list.clear()
        sample_words = [
            "abandon", "accurate", "achieve", "brilliant", "challenge",
            "determine", "efficient", "fascinate", "genuine", "harmony",
            "innovative", "prospect", "resilient", "sustainable"
        ]
        found_entries = []
        for w in sample_words:
            entry = dictionary.get_exact(w)
            if entry:
                found_entries.append(entry)
                item = QListWidgetItem(entry.word)
                item.setData(Qt.UserRole, entry)
                self.result_list.addItem(item)

        if found_entries:
            self.result_list.setCurrentRow(0)
            self._on_result_selected(self.result_list.item(0))

    def _build_ui(self) -> None:
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(36, 32, 36, 32)
        main_layout.setSpacing(18)

        # Header
        header_layout = QVBoxLayout()
        header_layout.setSpacing(4)
        title = QLabel("Tra cứu từ điển")
        title.setStyleSheet("color: #0F172A; font-size: 26px; font-weight: 800; letter-spacing: -0.5px;")
        header_layout.addWidget(title)

        subtitle = QLabel("Tra cứu tức thời trong kho từ vựng và lưu vào sổ tay học theo chu kỳ 5 Memory Stages.")
        subtitle.setStyleSheet("color: #64748B; font-size: 13px; font-weight: 500;")
        header_layout.addWidget(subtitle)
        main_layout.addLayout(header_layout)

        # Ô tìm kiếm
        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Gõ từ tiếng Anh cần tra (ví dụ: abandon, achieve, focus...)...")
        self.search_box.setFixedHeight(46)
        self.search_box.setStyleSheet(
            """
            QLineEdit {
                background-color: #FFFFFF;
                border: 1.5px solid #CBD5E1;
                border-radius: 12px;
                padding: 8px 18px;
                font-size: 15px;
                color: #0F172A;
            }
            QLineEdit:focus {
                border-color: #10B981;
            }
            """
        )
        self.search_box.textChanged.connect(self._on_search_changed)
        main_layout.addWidget(self.search_box)

        # Hai cột: Danh sách kết quả (Trái) và Chi tiết từ (Phải)
        content_layout = QHBoxLayout()
        content_layout.setSpacing(18)

        # Cột trái: Result List
        self.result_list = QListWidget()
        self.result_list.setFixedWidth(280)
        self.result_list.setStyleSheet(
            """
            QListWidget {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 12px;
                padding: 6px;
            }
            QListWidget::item {
                border-radius: 8px;
                padding: 10px 14px;
                font-size: 14px;
                font-weight: 600;
                color: #1E293B;
            }
            QListWidget::item:hover {
                background-color: #F8FAFC;
            }
            QListWidget::item:selected {
                background-color: #ECFDF5;
                color: #065F46;
                font-weight: 700;
            }
            """
        )
        self.result_list.itemClicked.connect(self._on_result_selected)
        content_layout.addWidget(self.result_list)

        # Cột phải: Thẻ chi tiết từ
        self.detail_card = QFrame()
        self.detail_card.setObjectName("dictDetailCard")
        self.detail_card.setStyleSheet(
            """
            #dictDetailCard {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 14px;
            }
            """
        )
        detail_layout = QVBoxLayout(self.detail_card)
        detail_layout.setContentsMargins(24, 24, 24, 24)
        detail_layout.setSpacing(14)

        # Header từ: Word + Audio
        word_row = QHBoxLayout()
        self.word_label = QLabel("Chọn một từ để xem chi tiết")
        self.word_label.setStyleSheet("color: #0F172A; font-size: 26px; font-weight: 800; letter-spacing: -0.4px;")
        word_row.addWidget(self.word_label)
        word_row.addStretch(1)

        self.audio_btn = AudioButton()
        self.audio_btn.hide()
        word_row.addWidget(self.audio_btn)
        detail_layout.addLayout(word_row)

        # Phonetic & POS
        meta_row = QHBoxLayout()
        meta_row.setSpacing(10)
        self.phonetic_label = QLabel("")
        self.phonetic_label.setStyleSheet("color: #64748B; font-size: 16px; font-weight: 500;")
        meta_row.addWidget(self.phonetic_label)

        self.pos_label = QLabel("")
        self.pos_label.setStyleSheet(
            """
            background-color: #F1F5F9;
            color: #475569;
            border-radius: 4px;
            padding: 3px 8px;
            font-size: 11px;
            font-weight: 700;
            """
        )
        meta_row.addWidget(self.pos_label)
        meta_row.addStretch(1)
        detail_layout.addLayout(meta_row)

        # Meaning
        self.meaning_label = QLabel("")
        self.meaning_label.setWordWrap(True)
        self.meaning_label.setStyleSheet(
            "color: #334155; font-size: 15px; line-height: 1.6; margin-top: 6px; background-color: transparent; border: none;"
        )
        detail_layout.addWidget(self.meaning_label)


        detail_layout.addStretch(1)

        # Nút Thêm vào sổ tay
        self.add_button = QPushButton("+ Thêm vào sổ tay (Bắt đầu ở Stage 1)")
        self.add_button.setFixedHeight(46)
        self.add_button.setEnabled(False)
        self.add_button.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        self.add_button.setStyleSheet(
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
            QPushButton:pressed { background-color: #047857; }
            QPushButton:disabled {
                background-color: #F1F5F9;
                color: #94A3B8;
                border: 1px solid #E2E8F0;
            }
            """
        )
        self.add_button.clicked.connect(self._on_add_clicked)
        detail_layout.addWidget(self.add_button)

        content_layout.addWidget(self.detail_card, 1)
        main_layout.addLayout(content_layout, 1)

    def _on_search_changed(self, text: str) -> None:
        query = text.strip()
        if not query:
            self._load_initial_suggestions()
            return

        self.result_list.clear()
        self._current_entry = None
        self.add_button.setEnabled(False)

        results = dictionary.search_word(query, limit=30)
        for entry in results:
            item = QListWidgetItem(entry.word)
            item.setData(Qt.UserRole, entry)
            self.result_list.addItem(item)

        if results:
            self.result_list.setCurrentRow(0)
            self._on_result_selected(self.result_list.item(0))

    def _on_result_selected(self, item: QListWidgetItem) -> None:
        entry: DictEntry = item.data(Qt.UserRole)
        self._current_entry = entry

        self.word_label.setText(entry.word)
        self.phonetic_label.setText(f"/{entry.phonetic}/" if entry.phonetic else "")
        self.pos_label.setText(entry.pos if entry.pos else "")
        self.pos_label.setVisible(bool(entry.pos))

        self.meaning_label.setText(entry.meaning_vi)
        self.audio_btn.set_word(entry.word)
        self.audio_btn.show()

        # Kiểm tra xem từ đã có trong notebook chưa
        conn = notebook.get_user_connection()
        row = conn.execute("SELECT id FROM notebook WHERE word = ?;", (entry.word.strip().lower(),)).fetchone()
        conn.close()

        if row:
            self.add_button.setEnabled(False)
            self.add_button.setText("✓ Đã có trong sổ tay")
            self.add_button.setStyleSheet(
                """
                QPushButton {
                    background-color: #ECFDF5;
                    color: #065F46;
                    border: 1px solid #A7F3D0;
                    border-radius: 23px;
                    font-size: 14px;
                    font-weight: 700;
                }
                """
            )
        else:
            self.add_button.setEnabled(True)
            self.add_button.setText("+ Thêm vào sổ tay (Bắt đầu ở Stage 1)")
            self.add_button.setStyleSheet(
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
                QPushButton:pressed { background-color: #047857; }
                """
            )

    def _reset_detail_view(self) -> None:
        self.word_label.setText("Chọn một từ để xem chi tiết")
        self.phonetic_label.setText("")
        self.pos_label.setText("")
        self.meaning_label.setText("")
        self.audio_btn.hide()
        self.add_button.setEnabled(False)
        self.add_button.setText("+ Thêm vào sổ tay")

    def _on_add_clicked(self) -> None:
        if self._current_entry is None:
            return

        success = notebook.add_word(self._current_entry)
        if success:
            self.add_button.setEnabled(False)
            self.add_button.setText("✓ Đã có trong sổ tay")
            self.add_button.setStyleSheet(
                """
                QPushButton {
                    background-color: #ECFDF5;
                    color: #065F46;
                    border: 1px solid #A7F3D0;
                    border-radius: 23px;
                    font-size: 14px;
                    font-weight: 700;
                }
                """
            )
            QMessageBox.information(
                self,
                "Thành công",
                f'Đã thêm "{self._current_entry.word}" vào sổ tay!\nTừ này sẽ bắt đầu ở Stage 1 (Từ mới).',
            )
            self.word_added_to_notebook.emit()
        else:
            QMessageBox.warning(
                self,
                "Đã tồn tại",
                f'"{self._current_entry.word}" đã có trong sổ tay rồi.',
            )
