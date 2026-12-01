"""
search_tab.py
-------------
Tab "Tra từ": gõ từ -> hiện danh sách kết quả -> chọn 1 kết quả xem chi tiết
-> bấm "Thêm vào sổ tay".
"""

from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QLabel,
    QPushButton,
    QMessageBox,
)
from PySide6.QtCore import Qt

from app import dictionary, notebook


class SearchTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_entry = None
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Gõ từ tiếng Anh cần tra...")
        self.search_box.textChanged.connect(self._on_search_changed)
        layout.addWidget(self.search_box)

        content_layout = QHBoxLayout()

        self.result_list = QListWidget()
        self.result_list.itemClicked.connect(self._on_result_selected)
        content_layout.addWidget(self.result_list, 1)

        detail_layout = QVBoxLayout()
        self.word_label = QLabel("")
        self.word_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        self.phonetic_label = QLabel("")
        self.pos_label = QLabel("")
        self.meaning_label = QLabel("")
        self.meaning_label.setWordWrap(True)

        detail_layout.addWidget(self.word_label)
        detail_layout.addWidget(self.phonetic_label)
        detail_layout.addWidget(self.pos_label)
        detail_layout.addWidget(self.meaning_label)

        self.add_button = QPushButton("Thêm vào sổ tay")
        self.add_button.setEnabled(False)
        self.add_button.clicked.connect(self._on_add_clicked)
        detail_layout.addWidget(self.add_button)
        detail_layout.addStretch(1)

        content_layout.addLayout(detail_layout, 1)
        layout.addLayout(content_layout)

    def _on_search_changed(self, text: str) -> None:
        self.result_list.clear()
        self._current_entry = None
        self.add_button.setEnabled(False)

        if not text.strip():
            return

        results = dictionary.search_word(text, limit=30)
        for entry in results:
            item = QListWidgetItem(entry.word)
            item.setData(Qt.UserRole, entry)
            self.result_list.addItem(item)

    def _on_result_selected(self, item: QListWidgetItem) -> None:
        entry = item.data(Qt.UserRole)
        self._current_entry = entry

        self.word_label.setText(entry.word)
        self.phonetic_label.setText(entry.phonetic)
        self.pos_label.setText(entry.pos)
        self.meaning_label.setText(entry.meaning_vi)
        self.add_button.setEnabled(True)

    def _on_add_clicked(self) -> None:
        if self._current_entry is None:
            return

        success = notebook.add_word(self._current_entry)
        if success:
            QMessageBox.information(self, "Thành công", f'Đã thêm "{self._current_entry.word}" vào sổ tay.')
        else:
            QMessageBox.warning(self, "Đã tồn tại", f'"{self._current_entry.word}" đã có trong sổ tay rồi.')
