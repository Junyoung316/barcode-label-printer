"""첫 화면: 라벨 만들기 / PDF 출력 / 설정 카드 세 개."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QPushButton, QVBoxLayout, QWidget

from .. import fonts
from . import style
from .widgets import LabelView, StatusPill, icon_tile, label, shadow


class BigCard(QFrame):
    """전체가 버튼처럼 눌리는 큰 카드. 파일을 끌어다 놓을 수도 있음."""

    clicked = Signal()

    def __init__(self, icon, icon_fg, icon_bg, title, desc, button_text, primary):
        super().__init__()
        self.setObjectName("bigCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumWidth(260)
        shadow(self, blur=10, alpha=12)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(28, 28, 28, 28)
        lay.setSpacing(14)
        lay.addWidget(icon_tile(icon, icon_fg, icon_bg, 52, 26, 14))
        lay.addWidget(label(title, "h1"))
        lay.addWidget(label(desc, "body", wrap=True))
        self.body = QVBoxLayout()
        lay.addLayout(self.body, 1)
        self.meta = label("", "muted13", wrap=True)
        lay.addWidget(self.meta)
        self.button = QPushButton(button_text)
        self.button.setObjectName("primary" if primary else "secondary")
        self.button.setMinimumHeight(48)
        self.button.setCursor(Qt.PointingHandCursor)
        self.button.clicked.connect(self.clicked)
        lay.addWidget(self.button)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def enterEvent(self, e):
        self.setProperty("hover", True)
        self.style().polish(self)

    def leaveEvent(self, e):
        self.setProperty("hover", False)
        self.style().polish(self)


class HomePage(QWidget):
    open_labels = Signal()
    open_settings = Signal()

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.s = settings
        self.setObjectName("page")

        # 상단: 앱 이름 + 프린터 상태
        top = QHBoxLayout()
        top.setSpacing(12)
        logo = icon_tile("barcode", "#FFFFFF", style.ACCENT, 36, 20, 9)
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(label("바코드 라벨 프린터", "appTitle"))
        names.addWidget(label("무엇을 할까요?", "muted13"))
        self.status = StatusPill()
        top.addWidget(logo)
        top.addLayout(names)
        top.addStretch(1)
        top.addWidget(self.status)

        # 카드 1: 라벨 만들기
        self.labels_card = BigCard("barcode", style.ACCENT, style.ACCENT_SOFT, "라벨 출력",
                                   "구글 시트·엑셀 상품과 PDF 라벨을 한 목록에 모아 수량만큼 출력하거나 파일로 저장합니다.",
                                   "시작하기", True)
        self.label_view = LabelView(min_height=180, radius=12, bench="#F0F2EE")
        self.label_view.max_card_w = 300
        self.labels_card.body.addWidget(self.label_view)
        self.labels_card.clicked.connect(self.open_labels)

        # 카드 3: 설정
        self.settings_card = BigCard("settings", "#3A3F45", "#ECEDEA", "설정",
                                     "라벨 크기와 글꼴, 여백, 프린터 연결과 위치 보정을 정합니다.",
                                     "설정 열기", False)
        summary = QFrame()
        summary.setStyleSheet("QFrame#sum { background: #F0F2EE; border-radius: 12px; }")
        summary.setObjectName("sum")
        sl = QVBoxLayout(summary)
        sl.setContentsMargins(20, 20, 20, 20)
        sl.setSpacing(10)
        sl.addStretch(1)
        self.summary_rows = {}
        for key in ("라벨 크기", "해상도", "글꼴", "연결"):
            row = QFrame()
            row.setStyleSheet("background: white; border-radius: 8px;")
            rl = QHBoxLayout(row)
            rl.setContentsMargins(12, 10, 12, 10)
            rl.addWidget(label(key, "body"))
            rl.addStretch(1)
            value = label("", "strong")
            rl.addWidget(value)
            self.summary_rows[key] = value
            sl.addWidget(row)
        sl.addStretch(1)
        self.settings_card.body.addWidget(summary)
        self.settings_card.meta.setText("처음 연결했다면 정렬 테스트부터 해 보세요")
        self.settings_card.clicked.connect(self.open_settings)

        grid = QGridLayout()
        grid.setSpacing(24)
        for i, c in enumerate((self.labels_card, self.settings_card)):
            grid.addWidget(c, 0, i)
            grid.setColumnStretch(i, 1)

        inner = QWidget()
        inner.setMaximumWidth(1140)
        il = QVBoxLayout(inner)
        il.setContentsMargins(0, 0, 0, 0)
        il.setSpacing(28)
        il.addLayout(top)
        il.addLayout(grid, 1)

        outer = QHBoxLayout(self)
        outer.setContentsMargins(32, 36, 32, 40)
        outer.addWidget(inner)

    def refresh(self, label_pixmap, ratio, data_text):
        s = self.s
        if label_pixmap is not None:
            self.label_view.set_label(label_pixmap, ratio)
        self.labels_card.meta.setText(data_text)
        self.summary_rows["라벨 크기"].setText(f"{s.label_w_mm:g} × {s.label_h_mm:g}mm")
        self.summary_rows["해상도"].setText(f"{s.dpi}dpi")
        title_font = s.title_font if not fonts.missing_fonts(s.title_font) else "내장 나눔고딕"
        self.summary_rows["글꼴"].setText(title_font.split("/")[-1][:22])
        self.summary_rows["연결"].setText("USB 직접" if s.connection == "usb" else "시스템 프린터")
