"""
main_window.py
--------------
Cửa sổ chính của ứng dụng MochiVocab với thanh điều hướng Sidebar hiện đại:
- Home (Dashboard 5 Memory Stages)
- Sổ tay (Notebook)
- Ôn tập (Review Session)
- Tra từ (Dictionary FTS5)
- Thống kê (Statistics)
- Cài đặt (Settings)
- Chi tiết cấp độ (StageView)
"""

from datetime import datetime
from typing import Optional, Dict
from pathlib import Path
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QStackedWidget,
    QFrame,
    QApplication,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QPixmap, QColor

from app.ui.theme import MAIN_STYLE, apply_light_theme, set_windows_light_titlebar
from app.ui.views.dashboard_view import DashboardView
from app.ui.views.notebook_view import NotebookView
from app.ui.views.review_view import ReviewView
from app.ui.views.review_hub_view import ReviewHubView
from app.ui.views.dictionary_view import DictionaryView
from app.ui.views.stats_view import StatsView
from app.ui.views.settings_view import SettingsView
from app.ui.views.stage_view import StageView
from app.settings import load_settings
from app import notebook
from app.models import UserVocabulary


class BackgroundWidget(QWidget):
    """
    Widget nền phủ hình ảnh banhgaubg.png mượt mà, tự động điều chỉnh theo kích thước
    cửa sổ với thuật toán SmoothTransformation và caching tăng tối đa tốc độ hiển thị.
    """
    def __init__(self, bg_path: Optional[Path] = None, parent=None):
        super().__init__(parent)
        self.setObjectName("centralWidget")
        self._bg_path = bg_path
        self._bg_pixmap: Optional[QPixmap] = None
        self._cached_pixmap: Optional[QPixmap] = None
        self._last_size = None
        if self._bg_path and self._bg_path.exists():
            self._bg_pixmap = QPixmap(str(self._bg_path))

    def paintEvent(self, event):
        painter = QPainter(self)
        if self._bg_pixmap and not self._bg_pixmap.isNull():
            sz = self.size()
            if self._last_size != sz or self._cached_pixmap is None:
                # Phóng to phủ kín diện tích nhưng giữ nguyên tỷ lệ không bị méo hình bánh gấu
                self._cached_pixmap = self._bg_pixmap.scaled(
                    sz,
                    Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                    Qt.TransformationMode.SmoothTransformation,
                )
                self._last_size = sz

            if self._cached_pixmap:
                x = (self.width() - self._cached_pixmap.width()) // 2
                y = (self.height() - self._cached_pixmap.height()) // 2
                painter.drawPixmap(x, y, self._cached_pixmap)
        else:
            painter.fillRect(self.rect(), QColor("#FAF9F6"))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bánh Gấu - 5 Memory Stages")
        self.resize(1120, 720)
        self.setMinimumSize(960, 620)
        self.setAttribute(Qt.WA_StyledBackground, True)

        # Áp dụng bảng màu sáng chuẩn & stylesheet giao diện
        apply_light_theme(QApplication.instance())
        self.setStyleSheet(MAIN_STYLE)

        self.nav_buttons: Dict[str, QPushButton] = {}
        self._review_stage: Optional[int] = None
        self._skipped_in_review: set[int] = set()
        self._due_timer = QTimer(self)
        self._due_timer.setSingleShot(True)
        self._due_timer.timeout.connect(self._refresh_review_status)
        self._build_ui()
        self._connect_signals()
        self._set_active_nav("dashboard")
        self._refresh_review_status()
        set_windows_light_titlebar(self)

    def showEvent(self, event) -> None:
        super().showEvent(event)
        set_windows_light_titlebar(self)

    def _build_ui(self) -> None:
        # Tìm đường dẫn ảnh nền banhgaubg.png
        bg_path = Path(__file__).resolve().parent / "assets" / "banhgaubg.png"
        if not bg_path.exists():
            bg_path = Path(__file__).resolve().parents[2] / "banhgaubg.png"

        central_widget = BackgroundWidget(bg_path=bg_path)
        self.setCentralWidget(central_widget)

        root_layout = QHBoxLayout(central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Thanh Sidebar bên trái
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        sidebar_layout = QVBoxLayout(self.sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 16)
        sidebar_layout.setSpacing(4)

        # Header Logo & Tiêu đề app
        header_frame = QWidget()
        header_frame.setObjectName("sidebarHeader")
        header_layout = QVBoxLayout(header_frame)
        header_layout.setContentsMargins(16, 24, 16, 16)
        header_layout.setSpacing(2)

        app_title = QLabel("🐻 Bánh Gấu")
        app_title.setObjectName("appLogoTitle")
        header_layout.addWidget(app_title)

        app_sub = QLabel("5 Memory Stages")
        app_sub.setObjectName("appLogoSubtitle")
        header_layout.addWidget(app_sub)
        sidebar_layout.addWidget(header_frame)

        # Danh sách nút chuyển trang
        self.nav_dashboard_btn = self._add_nav_btn(sidebar_layout, "dashboard", "🏠  Trang chủ")
        self.nav_notebook_btn = self._add_nav_btn(sidebar_layout, "notebook", "📚  Sổ tay")
        self.nav_review_btn = self._add_nav_btn(sidebar_layout, "review", "⚡  Ôn tập", has_badge=True)
        self.nav_dict_btn = self._add_nav_btn(sidebar_layout, "dictionary", "📖  Tra từ")
        self.nav_stats_btn = self._add_nav_btn(sidebar_layout, "stats", "📊  Thống kê")
        self.nav_settings_btn = self._add_nav_btn(sidebar_layout, "settings", "⚙️  Cài đặt")

        sidebar_layout.addStretch(1)

        # Footer phiên bản
        version_lbl = QLabel("v2.0 • Offline Ready")
        version_lbl.setStyleSheet("color: #94A3B8; font-size: 11px; padding-left: 20px; font-weight: 500;")
        sidebar_layout.addWidget(version_lbl)

        root_layout.addWidget(self.sidebar)

        # 2. QStackedWidget chứa các màn hình view
        self.stack = QStackedWidget()
        self.stack.setStyleSheet("background-color: transparent;")

        self.dashboard_view = DashboardView()
        self.notebook_view = NotebookView()
        self.review_hub_view = ReviewHubView()
        self.review_view = ReviewView()
        self.dictionary_view = DictionaryView()
        self.stats_view = StatsView()
        self.settings_view = SettingsView()
        self.stage_view = StageView()

        self.stack.addWidget(self.dashboard_view)    # Index 0
        self.stack.addWidget(self.notebook_view)     # Index 1
        self.stack.addWidget(self.review_hub_view)   # Index 2
        self.stack.addWidget(self.review_view)       # Index 3
        self.stack.addWidget(self.dictionary_view)   # Index 4
        self.stack.addWidget(self.stats_view)        # Index 5
        self.stack.addWidget(self.settings_view)     # Index 6
        self.stack.addWidget(self.stage_view)        # Index 7

        root_layout.addWidget(self.stack, 1)

        # Khởi đầu ở trang Dashboard
        self._set_active_nav("dashboard")

    def _add_nav_btn(self, parent_layout: QVBoxLayout, view_key: str, text: str, has_badge: bool = False) -> QPushButton:
        container = QWidget()
        row = QHBoxLayout(container)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)

        btn = QPushButton(text)
        btn.setProperty("viewKey", view_key)
        btn.setProperty("class", "sidebarNavBtn")
        btn.setCursor(Qt.CursorShape.PointingHandCursor if hasattr(Qt, 'CursorShape') else 13)
        btn.clicked.connect(lambda: self.switch_view(view_key))
        row.addWidget(btn, 1)

        if has_badge:
            self.due_badge = QLabel("0")
            self.due_badge.setProperty("class", "navBadge")
            self.due_badge.setAlignment(Qt.AlignCenter)
            self.due_badge.hide()
            row.addWidget(self.due_badge)

        parent_layout.addWidget(container)
        self.nav_buttons[view_key] = btn
        return btn

    def _connect_signals(self) -> None:
        # Dashboard signals
        self.dashboard_view.start_review_requested.connect(self._on_start_review_requested)
        self.dashboard_view.stage_selected.connect(self._on_stage_selected)
        self.dashboard_view.dictionary_requested.connect(lambda: self.switch_view("dictionary"))

        # ReviewHub signals
        self.review_hub_view.start_review_requested.connect(self._on_start_review_requested)
        self.review_hub_view.open_stage_details.connect(self._on_stage_selected)

        # StageView signals
        self.stage_view.back_requested.connect(lambda: self.switch_view("dashboard"))
        self.stage_view.start_stage_review.connect(self._on_start_stage_review)

        # ReviewView signals (Khi rời phòng ôn tập, trở về Review Hub)
        self.review_view.back_to_dashboard.connect(lambda: self.switch_view("review"))
        self.review_view.review_finished.connect(self._refresh_review_status)
        self.review_view.review_more_requested.connect(self._on_review_more_requested)

        # DictionaryView signals
        self.dictionary_view.word_added_to_notebook.connect(self._on_data_updated)

        # SettingsView signals
        self.settings_view.settings_changed.connect(self._on_data_updated)
        self.notebook_view.open_stage_requested.connect(self._on_stage_selected)
        self.notebook_view.vocabulary_removed.connect(self._on_data_updated)
        self.stage_view.vocabulary_removed.connect(self._on_data_updated)

    def switch_view(self, view_key: str) -> None:
        self._set_active_nav(view_key)
        self.sidebar.show()

        if view_key == "dashboard":
            self.stack.setCurrentWidget(self.dashboard_view)
        elif view_key == "review":
            self.stack.setCurrentWidget(self.review_hub_view)
        elif view_key == "notebook":
            self.notebook_view.refresh_list()
            self.stack.setCurrentWidget(self.notebook_view)
        elif view_key == "dictionary":
            self.stack.setCurrentWidget(self.dictionary_view)
        elif view_key == "stats":
            self.stats_view.refresh_stats()
            self.stack.setCurrentWidget(self.stats_view)
        elif view_key == "settings":
            self.stack.setCurrentWidget(self.settings_view)
        elif view_key == "stage":
            self.stack.setCurrentWidget(self.stage_view)

        self._refresh_review_status()


    def _set_active_nav(self, active_key: str) -> None:
        for key, btn in self.nav_buttons.items():
            btn.setProperty("active", "true" if key == active_key else "false")
            btn.style().unpolish(btn)
            btn.style().polish(btn)

    def _refresh_review_status(self) -> None:
        current = self.stack.currentWidget()
        counts = notebook.get_stage_due_counts()
        due = sum(counts.values())
        self.due_badge.setText(str(due))
        self.due_badge.setVisible(due > 0)

        if current is self.dashboard_view:
            self.dashboard_view.refresh_data()
        elif current is self.review_hub_view:
            self.review_hub_view.refresh_data()
        elif current is self.stage_view:
            self.stage_view.refresh_review_status(counts[self.stage_view.stage])
        elif current is self.review_view and self.review_view.state == "complete":
            self._skipped_in_review.update(self.review_view.session_mgr.skipped_ids)
            due_ids = {
                vocab.id for vocab in notebook.get_due_user_vocabularies(stage=self._review_stage)
            }
            has_more = bool(due_ids - self._skipped_in_review)
            message = (
                "Các từ bị bỏ qua vẫn đến hạn. Vào Ôn tập để thử lại."
                if due_ids & self._skipped_in_review else notebook.review_wait_message(self._review_stage)
            )
            self.review_view.set_next_review(has_more, message)

        self._due_timer.stop()
        next_at = notebook.get_next_review_at()
        if next_at is not None:
            delay_ms = int((next_at - datetime.now()).total_seconds() * 1000)
            self._due_timer.start(min(86_400_000, max(1, delay_ms + 5)))

    def _on_start_review_requested(self, stage: Optional[int]) -> None:
        words = notebook.get_due_user_vocabularies(stage=stage)
        if not words:
            if stage is not None:
                self._on_stage_selected(stage)
            else:
                self._refresh_review_status()
            return
        self._skipped_in_review.clear()
        self._start_review(words, stage)

    def _start_review(self, words: list[UserVocabulary], stage: Optional[int]) -> None:
        self._review_stage = stage
        self._set_active_nav("review")
        self.sidebar.hide()
        settings = load_settings()
        self.stack.setCurrentWidget(self.review_view)
        self.review_view.start_session(
            words,
            downgrade_policy=settings.get("downgrade_policy", "step_down"),
            auto_play_audio=settings.get("auto_play_audio", True),
        )

    def _on_review_more_requested(self) -> None:
        if self.review_view.state != "complete":
            return
        words = [
            vocab for vocab in notebook.get_due_user_vocabularies(stage=self._review_stage)
            if vocab.id not in self._skipped_in_review
        ]
        if words:
            self._start_review(words, self._review_stage)
        else:
            self._refresh_review_status()

    def _on_stage_selected(self, stage: int) -> None:
        self._set_active_nav("")
        self.stage_view.load_stage(stage)
        self.stack.setCurrentWidget(self.stage_view)
        self._refresh_review_status()

    def _on_start_stage_review(self, stage: int) -> None:
        self._on_start_review_requested(stage)

    def _on_data_updated(self) -> None:
        self._refresh_review_status()
