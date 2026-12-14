"""공통 위젯: 카드, 상단 바, 상태 표시, 세그먼트 버튼, 수량 스텝퍼, 라벨 미리보기."""

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFont, QIntValidator, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QAbstractButton, QAbstractItemView, QApplication, QButtonGroup, QComboBox, QCompleter, QFrame,
    QGraphicsDropShadowEffect, QHBoxLayout, QLabel, QLineEdit, QPushButton, QStyle, QStyledItemDelegate, QSizePolicy, QVBoxLayout, QWidget,
)

from . import style


def label(text="", obj=None, wrap=False):
    w = QLabel(text)
    if obj:
        w.setObjectName(obj)
    w.setWordWrap(wrap)
    return w


def card(obj="card", margins=(16, 16, 16, 16), spacing=12, horizontal=False):
    f = QFrame()
    f.setObjectName(obj)
    lay = QHBoxLayout(f) if horizontal else QVBoxLayout(f)
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    return f, lay


def icon_tile(name, fg, bg, size=40, icon_size=20, radius=10):
    w = QLabel()
    w.setFixedSize(size, size)
    w.setAlignment(Qt.AlignCenter)
    w.setPixmap(style.icon_pixmap(name, fg, icon_size))
    w.setStyleSheet(f"background: {bg}; border-radius: {radius}px;")
    return w


class StatusPill(QFrame):
    """● 프린터 연결됨 · USB · 70×40mm"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("pill")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 8, 14, 8)
        lay.setSpacing(8)
        self.dot = QLabel()
        self.dot.setFixedSize(8, 8)
        self.title = label("", "strong")
        self.title.setStyleSheet("font-size: 13px;")
        self.detail = label("", "muted13")
        lay.addWidget(self.dot)
        lay.addWidget(self.title)
        lay.addWidget(self.detail)
        self.set_status(None, "프린터 확인 중", "")

    def set_status(self, ok, title, detail):
        color = {True: style.OK, False: style.BAD, None: "#A3A8A0"}[ok]
        self.dot.setStyleSheet(f"background: {color}; border-radius: 4px;")
        self.title.setText(title)
        self.detail.setText(detail)
        self.detail.setVisible(bool(detail))


class HeaderBar(QWidget):
    """[< 처음으로]  제목  부제 ........ [상태]"""

    back = Signal()

    def __init__(self, title, subtitle="", parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)
        btn = self.back_btn = QPushButton("처음으로")
        btn.setObjectName("back")
        btn.setIcon(style.icon("back", style.INK, 16))
        btn.setCursor(Qt.PointingHandCursor)
        btn.clicked.connect(self.back)
        lay.addWidget(btn)
        lay.addWidget(label(title, "h1"))
        if subtitle:
            sub = label(subtitle, "muted13")
            lay.addWidget(sub, 0, Qt.AlignBottom)
        lay.addStretch(1)
        self.status = StatusPill()
        lay.addWidget(self.status)

    def set_back_text(self, text):
        self.back_btn.setText(text)


class Segmented(QFrame):
    """[전체 198 | 선택 4] 처럼 하나만 고르는 버튼 묶음."""

    changed = Signal(int)

    def __init__(self, labels, parent=None):
        super().__init__(parent)
        self.setObjectName("segGroup")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(4)
        self.group = QButtonGroup(self)
        self.buttons = []
        for i, text in enumerate(labels):
            b = QPushButton(text)
            b.setObjectName("seg")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            self.group.addButton(b, i)
            lay.addWidget(b)
            self.buttons.append(b)
        self.buttons[0].setChecked(True)
        self.group.idClicked.connect(self.changed)

    def index(self):
        return self.group.checkedId()

    def set_index(self, i):
        self.buttons[i].setChecked(True)

    def set_text(self, i, text):
        self.buttons[i].setText(text)


class QtyEdit(QLineEdit):
    """수량 입력칸. 평소엔 숫자처럼 보이고, 클릭/더블클릭하면 전체 선택돼서 바로 타이핑."""

    def mousePressEvent(self, e):
        first = not self.hasFocus()
        super().mousePressEvent(e)
        if first:
            self.selectAll()

    def mouseDoubleClickEvent(self, e):
        self.selectAll()

    def focusInEvent(self, e):
        super().focusInEvent(e)
        QTimer.singleShot(0, self.selectAll)


class Stepper(QWidget):
    """−  3  +   (가운데 숫자는 직접 입력 가능, 위/아래 화살표 키와 휠로도 조절)"""

    changed = Signal(int)

    def __init__(self, value=1, minimum=0, maximum=9999, parent=None):
        super().__init__(parent)
        self.minimum, self.maximum = minimum, maximum
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(2)
        self.minus = QPushButton("−")
        self.plus = QPushButton("+")
        for b, tip in ((self.minus, "수량 줄이기"), (self.plus, "수량 늘리기")):
            b.setObjectName("step")
            b.setToolTip(tip)
            b.setAccessibleName(tip)
            b.setCursor(Qt.PointingHandCursor)
            b.setAutoRepeat(True)
            b.setFocusPolicy(Qt.NoFocus)
        self.text = QtyEdit()
        self.text.setObjectName("qty")
        self.text.setFixedWidth(52)
        self.text.setAlignment(Qt.AlignCenter)
        self.text.setValidator(QIntValidator(minimum, maximum, self.text))
        self.text.setToolTip("숫자를 눌러 직접 입력할 수 있습니다")
        self.text.setAccessibleName("수량")
        self.text.editingFinished.connect(self._typed)
        self.text.installEventFilter(self)
        lay.addWidget(self.minus)
        lay.addWidget(self.text)
        lay.addWidget(self.plus)
        self.minus.clicked.connect(lambda: self.set_value(self._value - 1, emit=True))
        self.plus.clicked.connect(lambda: self.set_value(self._value + 1, emit=True))
        self._value = None
        self.set_value(value)

    def eventFilter(self, obj, e):
        if obj is self.text:
            if e.type() == QEvent.KeyPress and e.key() in (Qt.Key_Up, Qt.Key_Down):
                self._typed()
                self.set_value(self._value + (1 if e.key() == Qt.Key_Up else -1), emit=True)
                self.text.selectAll()
                return True
            # 빈칸·범위 밖 값은 검사기 때문에 editingFinished 가 오지 않으므로 직접 처리
            if e.type() == QEvent.FocusOut or (e.type() == QEvent.KeyPress and e.key() in (Qt.Key_Return, Qt.Key_Enter)):
                self._typed()
            if e.type() == QEvent.KeyPress and e.key() == Qt.Key_Escape:
                self.text.setText(str(self._value))
                self.text.clearFocus()
                return True
        return super().eventFilter(obj, e)

    def _typed(self):
        txt = self.text.text().strip()
        self.set_value(int(txt) if txt.isdigit() else self._value, emit=True)
        self.text.setText(str(self._value))

    def value(self):
        return self._value

    def set_value(self, v, emit=False):
        v = max(self.minimum, min(self.maximum, int(v)))
        if v == self._value:
            return
        self._value = v
        if not self.text.hasFocus() or self.text.text() != str(v):
            self.text.setText(str(v))
        self.minus.setEnabled(v > self.minimum)
        self.plus.setEnabled(v < self.maximum)
        if emit:
            self.changed.emit(v)


class LabelView(QWidget):
    """회색 받침 위에 흰 라벨 카드를 비율대로 그림. 점선으로 여백 표시 가능."""

    def __init__(self, min_height=160, radius=10, bench=style.BENCH, parent=None):
        super().__init__(parent)
        self.pixmap = None
        self.message = ""
        self.ratio = 70 / 40
        self.margin_ratio = None     # (가로여백/라벨폭, 세로여백/라벨높이)
        self.radius = radius
        self.bench = QColor(bench)
        self.max_card_w = 360
        self.stack = 0               # 뒤에 겹쳐 그릴 페이지 수 (PDF 느낌)
        self.badge = ""              # 왼쪽 위 표시 (예: "PDF 원본")
        self.setMinimumHeight(min_height)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_label(self, pixmap, ratio, margin_ratio=None):
        self.pixmap, self.ratio, self.margin_ratio, self.message = pixmap, ratio, margin_ratio, ""
        self.update()

    def set_message(self, text):
        self.pixmap, self.message = None, text
        self.update()

    def card_rect(self):
        pad = 20
        w = min(self.width() - pad * 2, (self.height() - pad * 2) * self.ratio, self.max_card_w)
        h = w / self.ratio
        return QRectF((self.width() - w) / 2, (self.height() - h) / 2, w, h)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        bg = QPainterPath()
        bg.addRoundedRect(QRectF(self.rect()), self.radius, self.radius)
        p.fillPath(bg, self.bench)
        if self.pixmap is None:
            p.setPen(QColor(style.MUTED))
            p.drawText(self.rect().adjusted(16, 16, -16, -16), Qt.AlignCenter | Qt.TextWordWrap, self.message)
            return
        r = self.card_rect()
        if self.stack:
            step = 12
            r.translate(-step * self.stack / 2, step * self.stack / 2)
            for i in range(self.stack, 0, -1):
                back = QPainterPath()
                back.addRoundedRect(r.translated(step * i, -step * i), 4, 4)
                p.fillPath(back, QColor(0, 0, 0, 14))
                p.fillPath(back.translated(0, -1), QColor(255, 255, 255, 255 - 50 * i))
        # 그림자
        for i, alpha in enumerate((18, 12, 6)):
            shadow = QPainterPath()
            shadow.addRoundedRect(r.adjusted(-i, -i + 3, i, i + 4), 4 + i, 4 + i)
            p.fillPath(shadow, QColor(0, 0, 0, alpha))
        card = QPainterPath()
        card.addRoundedRect(r, 4, 4)
        p.fillPath(card, QColor("white"))
        p.save()
        p.setClipPath(card)
        p.drawPixmap(r, self.pixmap, QRectF(self.pixmap.rect()))
        p.restore()
        if self.badge:
            f = QFont(self.font())
            f.setPixelSize(11)
            f.setBold(True)
            p.setFont(f)
            tw = p.fontMetrics().horizontalAdvance(self.badge) + 14
            tag = QPainterPath()
            tag.addRoundedRect(QRectF(10, 10, tw, 20), 5, 5)
            p.fillPath(tag, QColor("#FDECEA"))
            p.setPen(QColor("#B4362B"))
            p.drawText(QRectF(10, 10, tw, 20), Qt.AlignCenter, self.badge)
        if self.margin_ratio:
            mx, my = self.margin_ratio
            inner = r.adjusted(r.width() * mx, r.height() * my, -r.width() * mx, -r.height() * my)
            pen = QPen(QColor("#4F7BEA"), 1, Qt.DashLine)
            p.setPen(pen)
            p.drawRoundedRect(inner, 2, 2)


def shadow(widget, blur=12, alpha=18, dy=1):
    eff = QGraphicsDropShadowEffect(widget)
    eff.setBlurRadius(blur)
    eff.setOffset(0, dy)
    eff.setColor(QColor(0, 0, 0, alpha))
    widget.setGraphicsEffect(eff)


class Switch(QAbstractButton):
    """켜고 끄는 토글 스위치."""

    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)

    def sizeHint(self):
        return QSize(44, 26)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        on = self.isChecked()
        track = QColor(style.ACCENT if on else "#C9CCC6")
        if not self.isEnabled():
            track.setAlpha(110)
        p.setPen(Qt.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(QRectF(0, 0, 44, 26), 13, 13)
        p.setBrush(QColor("#FFFFFF"))
        p.drawEllipse(QRectF(21 if on else 3, 3, 20, 20))
        if self.hasFocus():
            p.setPen(QPen(QColor(style.ACCENT), 1.5))
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(QRectF(0.75, 0.75, 42.5, 24.5), 12.5, 12.5)


class ComboDelegate(QStyledItemDelegate):
    """드롭다운 항목: 둥근 강조, 지금 고른 항목은 굵게 + 체크 표시. font_role 이 있으면 그 글꼴로 미리보기."""

    def __init__(self, combo, font_role=None):
        super().__init__(combo)
        self.combo = combo
        self.font_role = font_role

    def sizeHint(self, option, index):
        return QSize(option.rect.width(), 34)

    def paint(self, p, option, index):
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(option.rect).adjusted(2, 1, -2, -1)
        hovered = option.state & (QStyle.State_MouseOver | QStyle.State_Selected)
        current = index.data() == self.combo.currentText()
        if hovered or current:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(style.SELECTED if current else style.SUBTLE))
            if hovered and current:
                p.setBrush(QColor("#E2EAFF"))
            p.drawRoundedRect(r, 6, 6)
        f = QFont(option.font)
        f.setPixelSize(13)
        data = index.data(self.font_role) if self.font_role else None
        if data:
            family, style_name = data
            f.setFamily(family)
            f.setStyleName(style_name)
            f.setPixelSize(14)
        elif current:
            f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(QColor(style.ACCENT if current else style.INK))
        text_rect = r.adjusted(10, 0, -30, 0)
        p.drawText(text_rect, Qt.AlignVCenter | Qt.AlignLeft,
                   p.fontMetrics().elidedText(index.data() or "", Qt.ElideRight, int(text_rect.width())))
        if current:
            pen = QPen(QColor(style.ACCENT), 1.8)
            pen.setCapStyle(Qt.RoundCap)
            p.setPen(pen)
            cx, cy = r.right() - 16, r.center().y()
            p.drawPolyline([QPointF(cx - 5, cy), QPointF(cx - 1.5, cy + 3.5), QPointF(cx + 5, cy - 3.5)])
        p.restore()


class ComboBox(QComboBox):
    """앱 공통 드롭다운. 펼친 목록은 상자 오른쪽 끝에 맞춰 아래로 열리고, 지금 고른 항목으로 스크롤됨."""

    def __init__(self, popup_width=0, font_role=None, parent=None):
        super().__init__(parent)
        self.popup_width = popup_width
        self.setItemDelegate(ComboDelegate(self, font_role))
        self.setMaxVisibleItems(12)
        self.view().setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.view().setMouseTracking(True)
        self.setCursor(Qt.PointingHandCursor)

    def enable_search(self):
        """입력하면 이름 중간 글자로도 찾아 주는 자동완성 (예: "나눔" → NanumSquare…)"""
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.NoInsert)
        comp = QCompleter(self.model(), self)
        comp.setFilterMode(Qt.MatchContains)
        comp.setCaseSensitivity(Qt.CaseInsensitive)
        comp.setCompletionMode(QCompleter.PopupCompletion)
        comp.popup().setObjectName("completer")
        comp.popup().setItemDelegate(ComboDelegate(self))
        comp.popup().setMinimumWidth(max(self.popup_width, 240))
        self.setCompleter(comp)
        self.lineEdit().setCursor(Qt.IBeamCursor)

    def setCurrentText(self, text):
        super().setCurrentText(text)
        if self.isEditable():
            self.lineEdit().setCursorPosition(0)      # 긴 이름도 앞부분부터 보이게

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        if self.isEditable():
            self.lineEdit().setCursorPosition(0)

    def showPopup(self):
        i = self.findText(self.currentText())
        if i >= 0:
            self.view().setCurrentIndex(self.model().index(i, 0))
        super().showPopup()
        box = self.view().window()
        width = max(self.width(), self.popup_width)
        below = self.mapToGlobal(self.rect().bottomRight())
        x, y = below.x() - width + 1, below.y() + 4
        screen = QApplication.screenAt(below) or QApplication.primaryScreen()
        if screen is not None:
            area = screen.availableGeometry()
            x = max(area.left() + 4, min(x, area.right() - width - 4))
            if y + box.height() > area.bottom():
                y = self.mapToGlobal(self.rect().topLeft()).y() - box.height() - 4
        box.setGeometry(x, y, width, box.height())
        if i >= 0:
            self.view().scrollTo(self.model().index(i, 0), QAbstractItemView.PositionAtCenter)
