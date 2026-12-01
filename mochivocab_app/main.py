"""
main.py
-------
Điểm khởi chạy app. Chạy bằng: python main.py
"""

import os
import sys

# Tắt log debug chi tiết của Qt Multimedia / FFmpeg để console sạch sẽ
os.environ.setdefault("QT_LOGGING_RULES", "qt.multimedia*=false")

from PySide6.QtWidgets import QApplication

from app.database import init_all
from app.ui.theme import apply_light_theme
from app.ui.main_window import MainWindow


def main() -> None:
    init_all()  # đảm bảo dictionary.db + user_data.db đã có bảng cần thiết

    app = QApplication(sys.argv)
    apply_light_theme(app)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
