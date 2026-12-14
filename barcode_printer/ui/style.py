"""색상, 글꼴, 전역 스타일시트, 아이콘."""

import sys

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPalette, QPixmap
from PySide6.QtSvg import QSvgRenderer

from ..config import resource_path

BG = "#EEF0EC"          # 창 배경
SURFACE = "#FFFFFF"     # 카드
BENCH = "#E4E6E1"       # 미리보기 받침
SUBTLE = "#F3F4F1"      # 검색창, 세그먼트 배경
BORDER = "#D5D8D2"
DIVIDER = "#E6E8E3"
INK = "#17191C"
TEXT2 = "#4A5058"
MUTED = "#5F6670"
ACCENT = "#1F4FD1"
ACCENT_HOVER = "#163DA6"
ACCENT_SOFT = "#E8EEFF"
SELECTED = "#EEF3FF"
OK = "#2E9E66"
BAD = "#C2410C"

UI_FONTS = ["Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", "Noto Sans KR", "sans-serif"]
MONO_FONTS = ["SF Mono", "Menlo", "Consolas", "monospace"]


def app_font(size=13):
    f = QFont()
    f.setFamilies(UI_FONTS)
    f.setPointSizeF(size * (1.0 if sys.platform == "darwin" else 0.78))
    return f


def mono_font(size=13):
    f = QFont()
    f.setFamilies(MONO_FONTS)
    f.setPointSizeF(size * (1.0 if sys.platform == "darwin" else 0.78))
    return f


CHECK = resource_path("assets", "check.svg").replace("\\", "/")
CHEVRON = resource_path("assets", "chevron.svg").replace("\\", "/")

# 크기는 px 로 써서 macOS/Windows 에서 같게 보이도록
QSS = f"""
QWidget {{ color: {INK}; font-size: 13px; }}
QMainWindow, #page {{ background: {BG}; }}
QScrollArea {{ background: transparent; border: 0; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QToolTip {{ color: {INK}; background: {SURFACE}; border: 1px solid {BORDER}; padding: 4px 6px; }}

#card {{ background: {SURFACE}; border-radius: 12px; }}
#bigCard {{ background: {SURFACE}; border-radius: 16px; }}
#bigCard[hover="true"] {{ background: #FAFBFF; }}
#bench {{ background: {BENCH}; border-radius: 10px; }}
#tile {{ background: {SUBTLE}; border-radius: 8px; }}

QLabel#h1 {{ font-size: 24px; font-weight: 700; }}
QLabel#h2 {{ font-size: 15px; font-weight: 600; }}
QLabel#appTitle {{ font-size: 18px; font-weight: 700; }}
QLabel#muted {{ color: {MUTED}; font-size: 12px; }}
QLabel#muted13 {{ color: {MUTED}; font-size: 13px; }}
QLabel#body {{ color: {TEXT2}; font-size: 14px; }}
QLabel#strong {{ font-size: 14px; font-weight: 600; }}
QLabel#summary {{ font-size: 14px; }}
QLabel#link {{ color: {ACCENT}; font-weight: 600; }}

QPushButton {{
    min-height: 38px; padding: 0 14px; border-radius: 8px;
    border: 1px solid {BORDER}; background: {SURFACE}; font-weight: 500;
}}
QPushButton:hover {{ background: #F6F7F4; }}
QPushButton:pressed {{ background: #ECEEEA; }}
QPushButton:disabled {{ color: #A3A8A0; background: #F6F7F4; }}
QPushButton#primary {{
    min-height: 44px; padding: 0 22px; border-radius: 10px; border: 0;
    background: {ACCENT}; color: white; font-size: 14px; font-weight: 700;
}}
QPushButton#primary:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#primary:disabled {{ background: #9DB0E8; color: white; }}
QPushButton#secondary {{ min-height: 44px; padding: 0 18px; border-radius: 10px; font-size: 14px; font-weight: 600; }}
QPushButton#ghost {{ border: 0; background: transparent; color: {ACCENT}; font-weight: 600; padding: 0 8px; }}
QPushButton#ghost:hover {{ color: {ACCENT_HOVER}; }}
QPushButton#danger {{ border: 0; background: transparent; color: {BAD}; font-weight: 600; padding: 0 8px; }}
QPushButton#danger:hover {{ color: #9A3412; }}
QPushButton#danger:disabled {{ color: #B9BDB6; background: transparent; }}
QPushButton#back {{ padding: 0 14px 0 10px; font-weight: 600; }}
QPushButton#step {{ min-height: 30px; max-height: 30px; min-width: 30px; max-width: 30px; padding: 0; font-size: 15px; }}

QPushButton#seg {{
    min-height: 30px; padding: 0 12px; border: 0; border-radius: 6px;
    background: transparent; color: {TEXT2};
}}
QPushButton#seg:checked {{ background: {SURFACE}; color: {INK}; font-weight: 600; }}
#segGroup {{ background: {SUBTLE}; border-radius: 8px; }}

#pill {{ background: {SURFACE}; border-radius: 16px; }}

QLineEdit, QComboBox, QDoubleSpinBox, QSpinBox {{
    min-height: 34px; border: 1px solid {BORDER}; border-radius: 8px;
    padding: 0 8px; background: {SURFACE}; selection-background-color: {ACCENT};
}}
QLineEdit:focus, QComboBox:focus, QDoubleSpinBox:focus, QSpinBox:focus {{ border-color: {ACCENT}; }}
QLineEdit#qty {{
    min-height: 30px; max-height: 30px; padding: 0 2px; border: 1px solid transparent; border-radius: 6px;
    background: transparent; font-size: 14px; font-weight: 600;
}}
QLineEdit#qty:hover {{ border-color: {BORDER}; background: {SURFACE}; }}
QLineEdit#qty:focus {{ border-color: {ACCENT}; background: {SURFACE}; }}
QLineEdit#search {{ border: 0; background: {SUBTLE}; padding-left: 10px; min-height: 38px; }}
QDoubleSpinBox, QSpinBox {{ padding-right: 4px; }}

QTableWidget {{
    border: 0; background: {SURFACE}; gridline-color: transparent;
    selection-background-color: {SELECTED}; selection-color: {INK}; outline: 0;
}}
QTableWidget::item {{ border-top: 1px solid {BG}; padding: 0 6px; }}
QHeaderView::section {{
    background: {SURFACE}; color: {MUTED}; border: 0; border-bottom: 1px solid {DIVIDER};
    padding: 8px 6px; font-size: 12px; font-weight: 500;
}}

QProgressBar {{ border: 0; background: {SUBTLE}; border-radius: 4px; max-height: 8px; }}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 4px; }}

QSlider::groove:horizontal {{ height: 4px; background: {DIVIDER}; border-radius: 2px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QSlider::handle:horizontal {{ width: 16px; height: 16px; margin: -6px 0; border-radius: 8px; background: {ACCENT}; }}

QCheckBox {{ spacing: 8px; }}

/* 드롭다운 */
QComboBox {{ padding: 0 30px 0 10px; combobox-popup: 0; }}
QComboBox:hover {{ border-color: #B9BDB6; }}
QComboBox:on {{ border-color: {ACCENT}; }}
QComboBox::drop-down {{
    subcontrol-origin: padding; subcontrol-position: center right; width: 28px; border: 0; background: transparent;
}}
QComboBox::down-arrow {{ image: url("{CHEVRON}"); width: 12px; height: 12px; }}
QComboBox QLineEdit {{ border: 0; background: transparent; min-height: 0; padding: 0; }}
/* 펼친 목록: 시스템이 다크 모드여도 항상 밝게. 항목 모양은 ComboDelegate 가 그림 */
QComboBox QAbstractItemView, QListView#completer {{
    background: {SURFACE}; color: {INK}; border: 1px solid {BORDER}; outline: 0; padding: 4px;
    selection-background-color: transparent; selection-color: {INK};
}}
QMenu {{ background: {SURFACE}; color: {INK}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: {SELECTED}; }}
QMenu::separator {{ height: 1px; background: {DIVIDER}; margin: 4px 6px; }}
QDialog, QMessageBox {{ background: {SURFACE}; }}
QCheckBox::indicator, QTableWidget::indicator {{
    width: 16px; height: 16px; border: 1.5px solid #B9BDB6; border-radius: 5px; background: {SURFACE};
}}
QCheckBox::indicator:checked, QTableWidget::indicator:checked {{
    border-color: {ACCENT}; background: {ACCENT}; image: url("{CHECK}");
}}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #C9CCC6; border-radius: 3px; min-height: 32px; }}
QScrollBar::handle:vertical:hover {{ background: #AEB2AB; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #C9CCC6; border-radius: 3px; min-width: 32px; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
"""


def light_palette():
    """시스템 다크 모드와 관계없이 쓰는 밝은 색 팔레트 (팝업, 대화상자, 파일 선택 창 포함)."""
    p = QPalette()
    colors = {
        QPalette.Window: SURFACE, QPalette.WindowText: INK, QPalette.Base: SURFACE,
        QPalette.AlternateBase: SUBTLE, QPalette.Text: INK, QPalette.Button: SURFACE,
        QPalette.ButtonText: INK, QPalette.BrightText: "#FFFFFF", QPalette.Highlight: ACCENT,
        QPalette.HighlightedText: "#FFFFFF", QPalette.ToolTipBase: SURFACE, QPalette.ToolTipText: INK,
        QPalette.PlaceholderText: MUTED, QPalette.Link: ACCENT, QPalette.Light: "#FFFFFF",
        QPalette.Midlight: SUBTLE, QPalette.Mid: BORDER, QPalette.Dark: "#A3A8A0", QPalette.Shadow: "#7A7F78",
    }
    for role, color in colors.items():
        p.setColor(role, QColor(color))
    for role in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        p.setColor(QPalette.Disabled, role, QColor("#A3A8A0"))
    return p


def apply_theme(app):
    """앱 전체를 밝은 테마로 고정."""
    try:
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)   # Qt 6.8+
    except AttributeError:
        pass
    app.setStyle("Fusion")       # macOS/Windows 에서 같은 모양
    app.setPalette(light_palette())
    app.setFont(app_font(13))
    app.setStyleSheet(QSS)


# ---------- 아이콘 (stroke SVG) ----------

ICONS = {
    "barcode": '<path d="M4 6v12M8 6v12M11 6v12M15 6v12M18 6v12M20 6v12"/>',
    "pdf": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>',
    "settings": '<path d="M4 7h10M18 7h2M4 17h4M12 17h8"/><circle cx="16" cy="7" r="2"/><circle cx="10" cy="17" r="2"/>',
    "sheet": '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="M4 9h16M4 15h16M10 9v12"/>',
    "search": '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>',
    "back": '<path d="M15 5l-7 7 7 7"/>',
    "refresh": '<path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 5v6h-6"/>',
}


def icon_pixmap(name, color, size=20, stroke=1.8, dpr=2.0):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">'
           f'{ICONS[name]}</svg>')
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    QSvgRenderer(QByteArray(svg.encode())).render(p, QRectF(0, 0, size * dpr, size * dpr))
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def icon(name, color=INK, size=18):
    return QIcon(icon_pixmap(name, color, size))
