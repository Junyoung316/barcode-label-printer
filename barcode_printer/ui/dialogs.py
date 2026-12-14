"""대화상자: 데이터 불러오기 / 파일로 저장 / 출력 확인 / 테스트 라벨 확인."""

import os

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLineEdit, QPushButton,
    QVBoxLayout, QWidget,
)

from .. import barcode
from . import style
from .widgets import Segmented, label


class Dialog(QDialog):
    """머리말 / 본문 / 아래 버튼줄로 된 공통 대화상자."""

    def __init__(self, title, subtitle="", width=560, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(width)
        self.setStyleSheet(f"QDialog {{ background: {style.SURFACE}; }}")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        head = QVBoxLayout()
        head.setContentsMargins(24, 22, 24, 0)
        head.setSpacing(4)
        t = label(title)
        t.setStyleSheet("font-size: 20px; font-weight: 700;")
        head.addWidget(t)
        if subtitle:
            head.addWidget(label(subtitle, "muted13", wrap=True))
        outer.addLayout(head)
        self.body = QVBoxLayout()
        self.body.setContentsMargins(24, 20, 24, 20)
        self.body.setSpacing(18)
        outer.addLayout(self.body, 1)
        line = QWidget()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {style.DIVIDER};")
        outer.addWidget(line)
        self.foot = QHBoxLayout()
        self.foot.setContentsMargins(24, 14, 24, 14)
        self.foot.setSpacing(10)
        outer.addLayout(self.foot)

    def section(self, title, note=""):
        box = QVBoxLayout()
        box.setSpacing(8)
        h = label(f"{title}  <span style='font-weight:400; color:{style.MUTED}'>{note}</span>" if note else title)
        h.setTextFormat(Qt.RichText)
        h.setStyleSheet(f"font-size: 13px; font-weight: 600; color: {style.TEXT2};")
        box.addWidget(h)
        self.body.addLayout(box)
        return box


class ChoiceCard(QFrame):
    """눌러서 고르는 카드 (라디오/체크 공용)."""

    toggled = Signal(bool)

    def __init__(self, title, desc, art=None, radio=False):
        super().__init__()
        self.radio = radio
        self._on = False
        self.setObjectName("choice")
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 12, 48 if radio else 14, 12)
        lay.setSpacing(14)
        if art is not None:
            lay.addWidget(art)
        texts = QVBoxLayout()
        texts.setSpacing(3)
        t = label(title)
        t.setStyleSheet("font-size: 15px; font-weight: 700; background: transparent;")
        d = label(desc, "muted", wrap=True)
        d.setStyleSheet(d.styleSheet() + "background: transparent;")
        texts.addWidget(t)
        texts.addWidget(d)
        lay.addLayout(texts, 1)
        self.mark = QCheckBox() if not radio else None
        if self.mark is not None:
            self.mark.setFocusPolicy(Qt.NoFocus)
            self.mark.setAttribute(Qt.WA_TransparentForMouseEvents)
            lay.addWidget(self.mark, 0, Qt.AlignTop)
        self._apply()

    def is_on(self):
        return self._on

    def set_on(self, on):
        if on == self._on:
            return
        self._on = on
        self._apply()
        self.toggled.emit(on)

    def _apply(self):
        border, bg = (style.ACCENT, "#F4F7FF") if self._on else ("#E1E4DE", style.SURFACE)
        self.setStyleSheet(f"QFrame#choice {{ border: 1.5px solid {border}; border-radius: 12px; background: {bg}; }}")
        if self.mark is not None:
            self.mark.setChecked(self._on)
        self.update()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.set_on(True if self.radio else not self._on)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter):
            self.set_on(True if self.radio else not self._on)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.radio:
            p = QPainter(self)
            p.setRenderHint(QPainter.Antialiasing)
            x, y = self.width() - 34, self.height() / 2 - 10
            p.setPen(QPen(QColor(style.ACCENT if self._on else "#B9BDB6"), 2))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QRectF(x + 1, y + 1, 18, 18))
            if self._on:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(style.ACCENT))
                p.drawEllipse(QRectF(x + 5, y + 5, 10, 10))


class TestLabelArt(QWidget):
    """정렬 테스트 라벨 그림 (테두리 + 십자선)."""

    def __init__(self, w=84, h=48):
        super().__init__()
        self.setFixedSize(w, h)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(1, 1, self.width() - 2, self.height() - 2)
        p.setPen(QPen(QColor("#D5D8D2"), 1))
        p.setBrush(QColor("#FFFFFF"))
        p.drawRoundedRect(r, 4, 4)
        m = max(4, self.width() // 18)
        inner = r.adjusted(m, m, -m, -m)
        p.setPen(QPen(QColor(style.INK), 1.6))
        p.setBrush(Qt.NoBrush)
        p.drawRect(inner)
        p.setPen(QPen(QColor(style.INK), 1))
        p.drawLine(int(inner.center().x()), int(inner.top()), int(inner.center().x()), int(inner.bottom()))
        p.drawLine(int(inner.left()), int(inner.center().y()), int(inner.right()), int(inner.center().y()))


def _icon_art(name):
    w = label()
    w.setFixedSize(84, 48)
    w.setAlignment(Qt.AlignCenter)
    w.setPixmap(style.icon_pixmap(name, style.ACCENT, 26))
    w.setStyleSheet(f"background: {style.ACCENT_SOFT}; border-radius: 8px;")
    return w


# ---------- 데이터 불러오기 ----------

class SourceDialog(Dialog):
    def __init__(self, s, parent=None):
        super().__init__("데이터 불러오기", "구글 시트 URL이나 엑셀/CSV 파일을 고르세요.", 580, parent)
        self.s = s
        self.edit = QLineEdit(s.source or s.default_sheet)
        self.edit.setPlaceholderText("https://docs.google.com/spreadsheets/d/… 또는 파일 경로")
        browse = QPushButton("파일 선택…")
        browse.clicked.connect(self.browse)
        row = QHBoxLayout()
        row.addWidget(self.edit, 1)
        row.addWidget(browse)
        box = self.section("시트 또는 파일")
        box.addLayout(row)
        if s.default_sheet:
            use_default = QPushButton("기본 시트 사용")
            use_default.setObjectName("ghost")
            use_default.clicked.connect(lambda: self.edit.setText(s.default_sheet))
            box.addWidget(use_default, 0, Qt.AlignLeft)
        self.make_default = QCheckBox("이 구글 시트를 기본 시트로 정하기 (설정 › 데이터)")
        box.addWidget(self.make_default)
        self.edit.textChanged.connect(self._update)
        box.addWidget(label("구글 시트는 공유 설정을 '링크가 있는 모든 사용자 - 뷰어'로 바꾼 뒤 주소창의 URL을 붙여 넣으세요.",
                            "muted", wrap=True))
        cancel = QPushButton("취소")
        cancel.setObjectName("secondary")
        cancel.clicked.connect(self.reject)
        ok = QPushButton("불러오기")
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(self.accept)
        self.foot.addStretch(1)
        self.foot.addWidget(cancel)
        self.foot.addWidget(ok)
        self._update()

    def _update(self):
        url = self.edit.text().strip()
        is_new_sheet = url.startswith("http") and url != self.s.default_sheet
        self.make_default.setVisible(is_new_sheet)

    def browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "데이터 파일 선택", "", "엑셀/CSV (*.xlsx *.xlsm *.csv)")
        if path:
            self.edit.setText(path)

    def value(self):
        return self.edit.text().strip()

    def set_as_default(self):
        return self.make_default.isVisible() and self.make_default.isChecked()


# ---------- 파일로 저장 ----------

FORMATS = [("pdf", "PDF", "출력용 · 라벨 크기 그대로"),
           ("svg", "SVG", "일러스트레이터에서 편집"),
           ("png", "PNG", "이미지 · 메신저 공유용")]


class SaveDialog(Dialog):
    def __init__(self, s, checked_rows, all_rows, parent=None):
        super().__init__("라벨 파일로 저장", "고른 형식마다 폴더를 나눠 저장합니다. 이 설정은 다음에도 그대로 쓰입니다.",
                         580, parent)
        self.s = s
        self.sets = [checked_rows, all_rows]
        self.out_dir = s.output_dir

        box = self.section("저장할 라벨")
        self.target = Segmented([f"체크한 {len(checked_rows)}종", f"전체 {len(all_rows)}종"])
        for b in self.target.buttons:
            b.setMinimumHeight(38)
            b.setStyleSheet("font-size: 14px;")
        self.target.set_index(0 if checked_rows else 1)
        self.target.buttons[0].setEnabled(bool(checked_rows))
        self.target.changed.connect(lambda _: self._update())
        box.addWidget(self.target)

        box = self.section("파일 형식", "· 여러 개 고를 수 있어요")
        grid = QGridLayout()
        grid.setSpacing(10)
        self.cards = {}
        for i, (key, title, desc) in enumerate(FORMATS):
            c = ChoiceCard(title, desc)
            c.set_on(key in s.formats)
            c.toggled.connect(lambda _: self._update())
            grid.addWidget(c, 0, i)
            self.cards[key] = c
        box.addLayout(grid)
        self.merged = QCheckBox("전체 라벨을 한 PDF 파일로 합쳐서도 저장 (all_barcodes.pdf)")
        self.merged.setChecked(s.merged_pdf)
        self.merged.toggled.connect(lambda _: self._update())
        box.addWidget(self.merged)

        box = self.section("저장 위치")
        row = QHBoxLayout()
        self.dir_edit = QLineEdit(self.out_dir)
        self.dir_edit.setReadOnly(True)
        change = QPushButton("변경…")
        change.clicked.connect(self.choose_dir)
        row.addWidget(self.dir_edit, 1)
        row.addWidget(change)
        box.addLayout(row)
        self.tree = label("", wrap=True)
        self.tree.setFont(style.mono_font(12))
        self.tree.setStyleSheet("background: #F7F8F6; border-radius: 8px; padding: 10px 12px; color: #3A3F45;")
        box.addWidget(self.tree)

        self.count = label("", "body")
        self.count.setTextFormat(Qt.RichText)
        cancel = QPushButton("취소")
        cancel.setObjectName("secondary")
        cancel.clicked.connect(self.reject)
        self.ok = QPushButton("저장")
        self.ok.setObjectName("primary")
        self.ok.setDefault(True)
        self.ok.clicked.connect(self.accept)
        self.foot.addWidget(self.count, 1)
        self.foot.addWidget(cancel)
        self.foot.addWidget(self.ok)
        self._update()

    def formats(self):
        return [k for k, *_ in FORMATS if self.cards[k].is_on()]

    def rows(self):
        return self.sets[self.target.index()]

    def merged_on(self):
        return self.merged.isChecked() and "pdf" in self.formats()

    def choose_dir(self):
        d = QFileDialog.getExistingDirectory(self, "저장할 폴더 선택", self.out_dir)
        if d:
            self.out_dir = d
            self.dir_edit.setText(d)
            self._update()

    def _update(self):
        fmts = self.formats()
        self.merged.setEnabled("pdf" in fmts)
        total, lines = barcode.export_plan(self.rows(), fmts, self.merged_on())
        root = os.path.basename(self.out_dir.rstrip("/\\")) or self.out_dir
        text_lines = [f"{root}/{ln}" if not ln.startswith("※") else ln for ln in lines] or ["형식을 하나 이상 고르세요"]
        self.tree.setText("\n".join(text_lines))
        self.tree.setMinimumHeight(self.tree.fontMetrics().lineSpacing() * (len(text_lines) + 1) + 24)
        self.adjustSize()
        self.count.setText(f"파일 <b>{total}개</b> 저장")
        self.ok.setEnabled(bool(fmts) and bool(self.rows()))

    def accept(self):
        # 고른 값은 다음에도 쓰도록 설정에 기억
        self.s.formats = self.formats()
        self.s.merged_pdf = self.merged.isChecked()
        self.s.output_dir = self.out_dir
        super().accept()


# ---------- 출력 확인 ----------

class PrintConfirmDialog(Dialog):
    TEST, DIRECT = 1, 2
    open_settings = Signal()

    def __init__(self, s, total, summary, parent=None):
        super().__init__(f"{total}장을 출력할까요?", summary, 540, parent)
        self.s = s
        self.total = total
        self.go = QPushButton()
        box = self.section("라벨 위치를 먼저 확인할까요?")
        self.test = ChoiceCard("정렬 테스트 라벨 1장 먼저",
                               "테두리와 십자선만 있는 라벨로 위치를 확인한 뒤, 이어서 출력할지 다시 물어봅니다.",
                               TestLabelArt(), radio=True)
        self.direct = ChoiceCard("바로 출력", f"위치가 이미 맞으면 {total}장을 바로 보냅니다.",
                                 _icon_art("barcode"), radio=True)
        self.test.toggled.connect(lambda on: on and self.direct.set_on(False))
        self.direct.toggled.connect(lambda on: on and self.test.set_on(False))
        self.test.toggled.connect(lambda _: self._update())
        self.test.set_on(True)
        box.addWidget(self.test)
        box.addWidget(self.direct)
        self.only = QCheckBox("프린터를 다시 연결했거나 라벨 크기를 바꿨을 때만 묻기")
        self.only.setChecked(s.ask_test_only_changed)
        box.addWidget(self.only)
        note = label(f"이 질문은 <a href='#' style='color:{style.ACCENT}; font-weight:600; text-decoration:none'>"
                     "설정 › 프린터</a>에서 끌 수 있습니다.", "muted")
        note.setTextFormat(Qt.RichText)
        note.linkActivated.connect(lambda _: (self.open_settings.emit(), self.reject()))
        box.addWidget(note)

        cancel = QPushButton("취소")
        cancel.setObjectName("secondary")
        cancel.clicked.connect(self.reject)
        self.go.setObjectName("primary")
        self.go.setDefault(True)
        self.go.clicked.connect(self._go)
        self.foot.addStretch(1)
        self.foot.addWidget(cancel)
        self.foot.addWidget(self.go)
        self._update()

    def _update(self):
        self.go.setText("테스트 라벨 출력" if self.test.is_on() else f"{self.total}장 출력")

    def _go(self):
        self.s.ask_test_only_changed = self.only.isChecked()
        self.done(self.TEST if self.test.is_on() else self.DIRECT)


class TestCheckDialog(Dialog):
    PRINT, AGAIN, SETTINGS = 1, 2, 3

    def __init__(self, total, parent=None):
        super().__init__("테스트 라벨을 확인하세요",
                         "테두리 네 변의 간격이 같고 십자선이 가운데 있으면 위치가 맞습니다.", 540, parent)
        row = QHBoxLayout()
        row.setSpacing(20)
        row.addWidget(TestLabelArt(210, 120))
        tips = label("• 한쪽으로 치우쳤으면 설정의 <b>위치 보정</b>을 바꾸세요<br>"
                     "• 선이 흐리면 <b>진하기</b>를 올리세요", "body", wrap=True)
        tips.setTextFormat(Qt.RichText)
        row.addWidget(tips, 1)
        self.body.addLayout(row)

        to_settings = QPushButton("위치 보정하러 가기")
        to_settings.setObjectName("ghost")
        to_settings.clicked.connect(lambda: self.done(self.SETTINGS))
        again = QPushButton("한 장 더 테스트")
        again.setObjectName("secondary")
        again.clicked.connect(lambda: self.done(self.AGAIN))
        ok = QPushButton(f"맞아요, {total}장 출력")
        ok.setObjectName("primary")
        ok.setDefault(True)
        ok.clicked.connect(lambda: self.done(self.PRINT))
        self.foot.addWidget(to_settings)
        self.foot.addStretch(1)
        self.foot.addWidget(again)
        self.foot.addWidget(ok)
