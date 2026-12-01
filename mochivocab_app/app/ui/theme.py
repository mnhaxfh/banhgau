

"""
theme.py
--------
Hệ thống thiết kế (Design Tokens) & Stylesheet (QSS) giao diện theo chuẩn UI/UX Pro Max:
- Tối giản, thanh lịch, nền sáng trung tính (Warm off-white #FAF9F6).
- Ép buộc bảng màu sáng (Enforce Light Palette) bất kể Windows đang ở Dark Mode hay Light Mode.
- Tự động chuyển Titlebar Windows sang chế độ Light (tránh thanh tiêu đề đen ngòm).
- Phân cấp Typography rõ ràng, độ tương phản cao đạt chuẩn WCAG AAA.
- Loại bỏ hoàn toàn tình trạng trùng màu chữ trên nền tối của OS.
"""

from typing import Optional
from pathlib import Path
import ctypes
from ctypes import c_int, byref, sizeof
from PySide6.QtWidgets import QApplication, QWidget
from PySide6.QtGui import QPalette, QColor, QFontDatabase, QFont

# ==========================================
# 1. BẢNG MÀU CHỦ ĐẠO (DESIGN TOKENS)
# ==========================================

# Nền Canvas trung tính sáng dịu (Warm Off-White)
COLOR_CANVAS = "#FAF9F6"           # Warm off-white - nền chủ đạo chống mỏi mắt
COLOR_SURFACE = "#FFFFFF"          # Trắng tinh tế cho các vùng điều khiển & thẻ
COLOR_SURFACE_MUTED = "#F8FAFC"    # Nền phụ nhẹ nhàng
COLOR_SURFACE_HOVER = "#F1F5F9"    # Hover nhạt

# Màu nhấn thương hiệu & Trạng thái (Accent & State Colors)
COLOR_PRIMARY = "#10B981"          # Emerald Green - tươi mới, thân thiện, tập trung
COLOR_PRIMARY_HOVER = "#059669"
COLOR_PRIMARY_ACTIVE = "#047857"
COLOR_PRIMARY_LIGHT = "#ECFDF5"    # Nền nhạt cho trạng thái được chọn

COLOR_ACCENT = "#2563EB"           # Royal Blue cho liên kết / thông tin phụ
COLOR_ACCENT_LIGHT = "#EFF6FF"

COLOR_DANGER = "#EF4444"           # Đỏ tươi cho cảnh báo / cần ôn lại
COLOR_DANGER_LIGHT = "#FEF2F2"
COLOR_DANGER_TEXT = "#991B1B"

COLOR_WARNING = "#F59E0B"          # Hổ phách cho từ tới hạn / chuỗi ngày học
COLOR_WARNING_LIGHT = "#FFFBEB"

COLOR_SUCCESS = "#10B981"          # Xanh lá cho câu trả lời chính xác
COLOR_SUCCESS_LIGHT = "#ECFDF5"
COLOR_SUCCESS_TEXT = "#065F46"

# Đường viền (Borders) - Tinh tế, không thô nặng
COLOR_BORDER = "#E2E8F0"
COLOR_BORDER_LIGHT = "#F1F5F9"
COLOR_BORDER_STRONG = "#CBD5E1"
COLOR_BORDER_FOCUS = "#10B981"

# Typography Colors (Độ tương phản cao trên nền sáng)
COLOR_TEXT_MAIN = "#0F172A"        # Slate 900 - Chữ chính cực kỳ sắc nét
COLOR_TEXT_BODY = "#334155"        # Slate 700 - Nghĩa và nội dung học
COLOR_TEXT_SECONDARY = "#475569"   # Slate 600 - Câu ví dụ, chú thích
COLOR_TEXT_MUTED = "#64748B"       # Slate 500 - Phiên âm, nhãn phụ
COLOR_TEXT_LIGHT = "#94A3B8"       # Slate 400 - Icon, placeholder

# 5 Memory Stages (Cấp độ ghi nhớ Mochi SRS)
STAGE_COLORS = {
    1: {"name": "S1 - Từ mới", "main": "#64748B", "bg": "#F1F5F9", "border": "#CBD5E1", "label": "Làm quen"},
    2: {"name": "S2 - Nhận biết", "main": "#2563EB", "bg": "#EFF6FF", "border": "#BFDBFE", "label": "Nhận biết"},
    3: {"name": "S3 - Ghi nhớ", "main": "#7C3AED", "bg": "#F5F3FF", "border": "#DDD6FE", "label": "Ghi nhớ"},
    4: {"name": "S4 - Ngữ cảnh", "main": "#D97706", "bg": "#FFFBEB", "border": "#FDE68A", "label": "Ngữ cảnh"},
    5: {"name": "S5 - Thành thạo", "main": "#059669", "bg": "#ECFDF5", "border": "#A7F3D0", "label": "Thành thạo"},
}


# ==========================================
# 2. GLOBAL STYLESHEET (QSS)
# ==========================================

MAIN_STYLE = """
/* Reset & Căn bản toàn ứng dụng: bắt buộc màu nền sáng và chữ tối sắc nét */
QWidget {
    font-family: "Segoe UI", "Segoe UI Emoji", "Inter", -apple-system, sans-serif;
    background-color: #FAF9F6;
    color: #0F172A;
    font-size: 14px;
}

/* Đảm bảo QLabel mặc định không tự vẽ viền từ QFrame */
QLabel {
    background-color: transparent;
    color: #0F172A;
    border: none;
}

/* Nền cửa sổ chính, hộp thoại và toàn bộ các khung chứa */
QMainWindow {
    background-color: #FAF9F6;
    color: #0F172A;
}

QWidget#centralWidget {
    background-color: #FAF9F6;
    color: #0F172A;
}

QStackedWidget {
    background-color: transparent;
    color: #0F172A;
}

QDialog, QMessageBox {
    background-color: #FFFFFF;
    color: #0F172A;
}

/* Tất cả các màn hình View chính: trong suốt để lộ hình nền Bánh Gấu */
DashboardView, NotebookView, ReviewView, ReviewHubView, DictionaryView, StatsView, SettingsView, StageView {
    background-color: transparent;
    color: #0F172A;
}


/* Vùng cuộn & Container con bên trong ScrollArea */
QScrollArea {
    background-color: transparent;
    border: none;
}

QScrollArea > QWidget > QWidget,
QScrollArea QWidget#qt_scrollarea_viewport,
QWidget#scrollContent {
    background-color: transparent;
    color: #0F172A;
    border: none;
}

/* Sidebar bên trái - Nền trắng sáng tinh tế, phân tách rõ ràng */
#sidebar {
    background-color: rgba(255, 255, 255, 0.94);
    border-right: 1px solid #E2E8F0;
    min-width: 210px;
    max-width: 230px;
}

#sidebarHeader {
    padding: 24px 18px 18px 18px;
    background-color: transparent;
}

#appLogoTitle {
    color: #0F172A;
    font-size: 20px;
    font-weight: 800;
    letter-spacing: -0.5px;
    background: transparent;
}

#appLogoSubtitle {
    color: #64748B;
    font-size: 12px;
    font-weight: 500;
    margin-top: 2px;
    background: transparent;
}

/* Nút bấm trên Sidebar */
QPushButton.sidebarNavBtn,
QPushButton[class="sidebarNavBtn"] {
    text-align: left;
    padding: 10px 16px;
    border-radius: 10px;
    border: none;
    background-color: transparent;
    color: #475569;
    font-size: 14px;
    font-weight: 600;
    margin: 2px 10px;
}

QPushButton.sidebarNavBtn:hover,
QPushButton[class="sidebarNavBtn"]:hover {
    background-color: #F1F5F9;
    color: #0F172A;
}

QPushButton.sidebarNavBtn[active="true"],
QPushButton[class="sidebarNavBtn"][active="true"] {
    background-color: #ECFDF5;
    color: #065F46;
    font-weight: 700;
}

/* Badge số lượng ôn tập trên sidebar */
QLabel.navBadge,
QLabel[class="navBadge"] {
    background-color: #EF4444;
    color: #FFFFFF;
    font-size: 11px;
    font-weight: 700;
    padding: 2px 7px;
    border-radius: 9px;
}

/* Nút bấm chính (Primary Button) */
QPushButton.primaryBtn,
QPushButton[class="primaryBtn"] {
    background-color: #10B981;
    color: #FFFFFF;
    border: none;
    border-radius: 10px;
    padding: 10px 22px;
    font-size: 14px;
    font-weight: 700;
}

QPushButton.primaryBtn:hover,
QPushButton[class="primaryBtn"]:hover {
    background-color: #059669;
}

QPushButton.primaryBtn:pressed,
QPushButton[class="primaryBtn"]:pressed {
    background-color: #047857;
}

/* Nút bấm phụ (Secondary Button) */
QPushButton.secondaryBtn,
QPushButton[class="secondaryBtn"] {
    background-color: #FFFFFF;
    color: #334155;
    border: 1.5px solid #E2E8F0;
    border-radius: 10px;
    padding: 9px 18px;
    font-size: 14px;
    font-weight: 600;
}

QPushButton.secondaryBtn:hover,
QPushButton[class="secondaryBtn"]:hover {
    background-color: #F8FAFC;
    border-color: #CBD5E1;
    color: #0F172A;
}

/* Ô nhập liệu */
QLineEdit, QTextEdit, QPlainTextEdit {
    background-color: #FFFFFF;
    border: 1.5px solid #CBD5E1;
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 14px;
    color: #0F172A;
}

QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {
    border-color: #10B981;
}

/* QSpinBox */
QSpinBox {
    background-color: #FFFFFF;
    border: 1.5px solid #CBD5E1;
    border-radius: 8px;
    padding: 6px 10px;
    font-size: 13px;
    color: #0F172A;
}

QSpinBox:focus {
    border-color: #10B981;
}

QSpinBox::up-button, QSpinBox::down-button {
    background-color: #F8FAFC;
    border: none;
    width: 18px;
}

/* ScrollBar siêu mỏng, thanh lịch */
QScrollBar:vertical {
    border: none;
    background: transparent;
    width: 6px;
    border-radius: 3px;
    margin: 0px;
}

QScrollBar::handle:vertical {
    background: #CBD5E1;
    min-height: 24px;
    border-radius: 3px;
}

QScrollBar::handle:vertical:hover {
    background: #94A3B8;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar:horizontal {
    height: 0px;
}

/* Bảng QListWidget */
QListWidget {
    background-color: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    padding: 6px;
    outline: none;
    color: #0F172A;
}

QListWidget::item {
    border-radius: 8px;
    padding: 10px 12px;
    margin: 2px 0px;
    color: #1E293B;
}

QListWidget::item:hover {
    background-color: #F8FAFC;
}

QListWidget::item:selected {
    background-color: #ECFDF5;
    color: #065F46;
    font-weight: 600;
}

/* QComboBox */
QComboBox {
    background-color: #FFFFFF;
    border: 1.5px solid #CBD5E1;
    border-radius: 8px;
    padding: 8px 12px;
    font-size: 13px;
    color: #0F172A;
}

QComboBox:focus {
    border-color: #10B981;
}

QComboBox::drop-down {
    border: none;
    width: 24px;
}

QComboBox QAbstractItemView {
    background-color: #FFFFFF;
    border: 1px solid #CBD5E1;
    selection-background-color: #ECFDF5;
    selection-color: #065F46;
    color: #0F172A;
    padding: 4px;
}

/* CheckBox */
QCheckBox {
    background-color: transparent;
    color: #0F172A;
    font-size: 13px;
    spacing: 8px;
}

/* Hộp thoại thông báo QMessageBox */
QMessageBox {
    background-color: #FFFFFF;
    color: #0F172A;
}

QMessageBox QLabel {
    color: #0F172A;
    font-size: 14px;
    background-color: transparent;
}

QMessageBox QPushButton {
    background-color: #10B981;
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 8px 20px;
    font-size: 13px;
    font-weight: 700;
}

QMessageBox QPushButton:hover {
    background-color: #059669;
}

/* ToolTip */
QToolTip {
    background-color: #0F172A;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}
"""


# ==========================================
# 3. WINDOWS DWM TITLEBAR ENFORCER
# ==========================================

def set_windows_light_titlebar(window: QWidget) -> None:
    """
    Ép buộc thanh tiêu đề (Titlebar) của cửa sổ Windows về Light Theme,
    ngay cả khi hệ điều hành Windows đang bật Dark Mode toàn hệ thống.
    """
    try:
        hwnd = int(window.winId())
        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20 (Windows 11 build 22000+)
        # DWMWA_USE_IMMERSIVE_DARK_MODE_BEFORE_20H1 = 19 (Windows 10)
        # 0 = Light mode title bar (Nền trắng/xám sáng)
        val = c_int(0)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, byref(val), sizeof(val))
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 19, byref(val), sizeof(val))
    except Exception:
        pass


# ==========================================
# 4. HÀM ÉP BUỘC BẢNG MÀU LIGHT TOÀN CỤC
# ==========================================

def apply_light_theme(app: Optional[QApplication] = None) -> None:
    """
    Ép buộc ứng dụng chạy theo bảng màu Light Mode chuẩn mực (#FAF9F6),
    ngăn chặn hoàn toàn việc Windows Dark Mode biến nền thành màu đen gây trùng màu chữ.
    """
    if app is None:
        app = QApplication.instance()
    if app is None:
        return

    # 1. Đặt style engine là Fusion (độc lập với theme tối của Windows)
    app.setStyle("Fusion")

    # 2. Nạp font Segoe UI và Segoe UI Emoji nếu có trên máy Windows
    for f in ["segoeui.ttf", "segoeuib.ttf", "seguiemj.ttf"]:
        p = Path(f"C:/Windows/Fonts/{f}")
        if p.exists():
            QFontDatabase.addApplicationFont(str(p))

    app.setFont(QFont("Segoe UI", 10))

    # 3. Ép buộc bảng màu QPalette toàn diện cho TẤT CẢ các trạng thái
    palette = QPalette()
    c_canvas = QColor("#FAF9F6")
    c_surface = QColor("#FFFFFF")
    c_text_main = QColor("#0F172A")
    c_text_muted = QColor("#64748B")
    c_primary = QColor("#10B981")
    c_danger = QColor("#EF4444")
    c_border = QColor("#E2E8F0")

    for group in [QPalette.ColorGroup.Active, QPalette.ColorGroup.Inactive, QPalette.ColorGroup.Disabled]:
        palette.setColor(group, QPalette.ColorRole.Window, c_canvas)
        palette.setColor(group, QPalette.ColorRole.WindowText, c_text_main)
        palette.setColor(group, QPalette.ColorRole.Base, c_surface)
        palette.setColor(group, QPalette.ColorRole.AlternateBase, QColor("#F8FAFC"))
        palette.setColor(group, QPalette.ColorRole.ToolTipBase, c_text_main)
        palette.setColor(group, QPalette.ColorRole.ToolTipText, c_surface)
        palette.setColor(group, QPalette.ColorRole.Text, c_text_main)
        palette.setColor(group, QPalette.ColorRole.Button, c_surface)
        palette.setColor(group, QPalette.ColorRole.ButtonText, c_text_main)
        palette.setColor(group, QPalette.ColorRole.BrightText, c_danger)
        palette.setColor(group, QPalette.ColorRole.Link, c_primary)
        palette.setColor(group, QPalette.ColorRole.Highlight, c_primary)
        palette.setColor(group, QPalette.ColorRole.HighlightedText, c_surface)
        palette.setColor(group, QPalette.ColorRole.PlaceholderText, c_text_muted)
        palette.setColor(group, QPalette.ColorRole.Dark, c_border)
        palette.setColor(group, QPalette.ColorRole.Mid, c_border)
        palette.setColor(group, QPalette.ColorRole.Midlight, QColor("#F1F5F9"))
        palette.setColor(group, QPalette.ColorRole.Shadow, QColor("#CBD5E1"))

    app.setPalette(palette)

    # 4. Áp dụng QSS Stylesheet
    app.setStyleSheet(MAIN_STYLE)
