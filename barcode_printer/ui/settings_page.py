"""설정: 라벨 / 글자 / 여백·바코드 / 프린터 / 데이터·저장 카드 + 오른쪽 실시간 미리보기."""

import copy
import sys

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIntValidator
from PySide6.QtWidgets import (
    QCheckBox, QDoubleSpinBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLineEdit,
    QMessageBox, QPushButton, QScrollArea, QSlider, QSpinBox, QVBoxLayout, QWidget,
)

from .. import barcode, config, fonts, printer, source
from . import style
from .common import Task, pil_to_pixmap, printed_look
from .widgets import ComboBox, HeaderBar, LabelView, QtyEdit, Segmented, Switch, card, label

FONT_ROLE = Qt.UserRole + 1
LABEL_SHAPE = ("label_w_mm", "label_h_mm", "title_font_mm", "subtitle_font_mm", "number_font_mm", "margin_mm",
               "barcode_gap_mm", "barcode_width_mm", "line_spacing", "title_max_lines")


class SettingsPage(QWidget):
    back = Signal()
    changed = Signal()

    def __init__(self, settings, sample=None, parent=None):
        super().__init__(parent)
        self.s = settings
        self.sample = sample or (lambda: ("샘플 텀블러 / 화이트 350ml", "8801234567893"))
        self.tasks = []
        self.w = {}
        self.setObjectName("page")

        self.header = HeaderBar("설정", "바꾸면 바로 저장되고 오른쪽 미리보기에 반영됩니다")
        self.header.back.connect(self.back)

        # ----- 왼쪽: 설정 카드 -----
        cards = QWidget()
        grid = QGridLayout(cards)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(16)
        grid.addWidget(self._data_card(), 0, 0, 1, 2)
        grid.addWidget(self._label_card(), 1, 0)
        grid.addWidget(self._text_card(), 1, 1)
        grid.addWidget(self._space_card(), 2, 0)
        grid.addWidget(self._printer_card(), 2, 1, 2, 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        grid.setRowStretch(4, 1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(cards)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        # ----- 오른쪽: 미리보기 -----
        prev, pl = card(spacing=14)
        prev.setFixedWidth(340)
        pl.addWidget(label("미리보기", "h2"))
        self.preview = LabelView(min_height=190)
        self.preview.setMaximumHeight(240)
        pl.addWidget(self.preview)
        pl.addWidget(label('점선은 가장자리 여백입니다. 상품명에 "/"가 있으면 앞은 첫 줄, 뒤는 둘째 줄로 나눕니다.',
                           "muted", wrap=True))
        info = QGridLayout()
        info.setHorizontalSpacing(16)
        info.setVerticalSpacing(8)
        self.info = {}
        for i, key in enumerate(("라벨", "막대 최소 폭", "글꼴")):
            info.addWidget(label(key, "muted13"), i, 0)
            v = label("", wrap=True)
            info.addWidget(v, i, 1)
            self.info[key] = v
        info.setColumnStretch(1, 1)
        pl.addLayout(info)
        pl.addStretch(1)
        reset = QPushButton("라벨 모양 기본값으로")
        reset.setObjectName("ghost")
        reset.clicked.connect(self.reset_label)
        pl.addWidget(reset, 0, Qt.AlignLeft)
        path = label(f"설정 파일: {config.display_path(config.settings_path())}", "muted", wrap=True)
        path.setTextInteractionFlags(Qt.TextSelectableByMouse)
        pl.addWidget(path)

        body = QHBoxLayout()
        body.setSpacing(20)
        body.addWidget(scroll, 1)
        body.addWidget(prev, 0, Qt.AlignTop)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(32, 28, 32, 28)
        lay.setSpacing(20)
        lay.addWidget(self.header)
        lay.addLayout(body, 1)

        self.load_font_list()
        self.refresh_devices()
        self.update_preview()

    # ---------- 위젯 도우미 ----------

    def _set(self, name, value):
        setattr(self.s, name, value)
        self.changed.emit()

    def _row(self, text, *widgets, unit=None):
        row = QHBoxLayout()
        row.setSpacing(10)
        t = label(text)
        t.setMinimumHeight(40)
        row.addWidget(t, 1)
        for w in widgets:
            row.addWidget(w)
        if unit is not None:
            u = label(unit, "muted13")
            u.setFixedWidth(26)
            row.addWidget(u)
        return row

    def _num(self, name, lo, hi, step=0.1, decimals=1, width=72, special=None):
        w = QDoubleSpinBox()
        w.setRange(lo, hi)
        w.setSingleStep(step)
        w.setDecimals(decimals)
        w.setButtonSymbols(QDoubleSpinBox.NoButtons)
        w.setAlignment(Qt.AlignRight)
        w.setFixedWidth(width)
        if special:
            w.setSpecialValueText(special)
        w.setValue(getattr(self.s, name))
        w.valueChanged.connect(lambda v: self._set(name, v))
        self.w[name] = w
        return w

    def _int(self, name, lo, hi, width=72):
        w = QSpinBox()
        w.setRange(lo, hi)
        w.setButtonSymbols(QSpinBox.NoButtons)
        w.setAlignment(Qt.AlignRight)
        w.setFixedWidth(width)
        w.setValue(getattr(self.s, name))
        w.valueChanged.connect(lambda v: self._set(name, v))
        self.w[name] = w
        return w

    def _text(self, name, width=150):
        w = QLineEdit(str(getattr(self.s, name)))
        w.setFixedWidth(width)
        w.textChanged.connect(lambda v: self._set(name, v.strip()))
        self.w[name] = w
        return w

    def _font(self, name):
        combo = ComboBox(popup_width=360, font_role=FONT_ROLE)   # 펼친 목록은 넓게, 글꼴 모양으로 미리보기
        combo.enable_search()
        combo.setFixedWidth(210)
        combo.lineEdit().setPlaceholderText("글꼴 이름 입력해서 찾기")
        combo.setCurrentText(getattr(self.s, name))
        combo.currentTextChanged.connect(lambda v: self._set(name, v.strip()) if v.strip() else None)
        combo.setToolTip("설치된 글꼴 이름, 또는 … 버튼으로 폰트 파일 지정")
        self.w[name] = combo
        pick = QPushButton("…")
        pick.setFixedWidth(36)
        pick.setToolTip("폰트 파일(.ttf/.otf/.ttc) 직접 지정")

        def choose():
            path, _ = QFileDialog.getOpenFileName(self, "폰트 파일", "", "폰트 (*.ttf *.otf *.ttc)")
            if path:
                combo.setCurrentText(path)
        pick.clicked.connect(choose)
        return combo, pick

    @staticmethod
    def _card(title):
        c, lay = card(spacing=6)
        h = label(title, "h2")
        h.setContentsMargins(0, 0, 0, 6)
        lay.addWidget(h)
        return c, lay

    # ---------- 카드 ----------

    def _label_card(self):
        c, lay = self._card("라벨")
        lay.addLayout(self._row("가로", self._num("label_w_mm", 10, 200, 1), unit="mm"))
        lay.addLayout(self._row("세로", self._num("label_h_mm", 10, 200, 1), unit="mm"))
        dpi = Segmented(["203dpi", "300dpi"])
        dpi.set_index(0 if self.s.dpi < 250 else 1)
        dpi.changed.connect(lambda i: self._set("dpi", 203 if i == 0 else 300))
        self.w["dpi"] = dpi
        lay.addLayout(self._row("프린터 해상도", dpi))
        lay.addStretch(1)
        return c

    def _text_card(self):
        c, lay = self._card("글자")
        lay.addLayout(self._row("상품명 글꼴", *self._font("title_font")))
        lay.addLayout(self._row("상품명 크기 (최대)", self._num("title_font_mm", 1, 20), unit="mm"))
        lay.addLayout(self._row("부제목 글꼴 ( / 뒤)", *self._font("subtitle_font")))
        lay.addLayout(self._row("부제목 크기 (최대)", self._num("subtitle_font_mm", 1, 20), unit="mm"))
        lay.addLayout(self._row("번호 글꼴", *self._font("number_font")))
        lay.addLayout(self._row("번호 크기", self._num("number_font_mm", 1, 20), unit="mm"))
        lay.addLayout(self._row("상품명 최대 줄 수", self._int("title_max_lines", 1, 5), unit="줄"))
        lay.addLayout(self._row("줄 간격", self._num("line_spacing", 0.8, 3, 0.05, 2), unit="배"))
        return c

    def _space_card(self):
        c, lay = self._card("여백 · 바코드")
        lay.addLayout(self._row("가장자리 여백", self._num("margin_mm", 0, 20), unit="mm"))
        lay.addLayout(self._row("바코드-글자 간격", self._num("barcode_gap_mm", 0, 20), unit="mm"))
        lay.addLayout(self._row("바코드 좌우 폭", self._num("barcode_width_mm", 0, 200, 1, 1, special="자동"),
                                unit="mm"))
        lay.addStretch(1)
        return c

    def _printer_card(self):
        c, lay = self._card("프린터")
        conn = Segmented(["USB 직접", "시스템 프린터"])
        conn.set_index(0 if self.s.connection == "usb" else 1)
        for b in conn.buttons:
            b.setMinimumHeight(34)
        conn.changed.connect(self._conn_changed)
        lay.addWidget(conn)
        lay.addSpacing(4)

        self.device_label = label("")
        self.device_label.setMinimumHeight(40)
        self.device = ComboBox(popup_width=300)
        self.device.setFixedWidth(200)
        self.device.activated.connect(self._device_picked)
        refresh = QPushButton()
        refresh.setIcon(style.icon("refresh", style.INK, 16))
        refresh.setFixedWidth(38)
        refresh.setToolTip("다시 찾기")
        refresh.clicked.connect(self.refresh_devices)
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(self.device_label, 1)
        row.addWidget(self.device)
        row.addWidget(refresh)
        lay.addLayout(row)

        slider = QSlider(Qt.Horizontal)
        slider.setRange(1, 254)
        slider.setValue(self.s.threshold)
        slider.setFixedWidth(140)
        # 숫자칸: 클릭해서 직접 입력 (Enter/다른 곳 클릭으로 적용, ↑↓ 키로 1씩, Esc 취소)
        value = QtyEdit(str(self.s.threshold))
        value.setObjectName("qty")
        value.setFixedWidth(52)
        value.setAlignment(Qt.AlignCenter)
        value.setValidator(QIntValidator(1, 254, value))
        value.setToolTip("숫자를 눌러 직접 입력할 수 있습니다 (1~254)")
        value.setAccessibleName("진하기")

        def typed():
            txt = value.text().strip()
            if txt.isdigit():
                slider.setValue(max(1, min(254, int(txt))))
            value.setText(str(slider.value()))

        def keys(e):
            if e.key() in (Qt.Key_Up, Qt.Key_Down):
                typed()
                slider.setValue(slider.value() + (1 if e.key() == Qt.Key_Up else -1))
                value.selectAll()
            elif e.key() == Qt.Key_Escape:
                value.setText(str(slider.value()))
                value.clearFocus()
            elif e.key() in (Qt.Key_Return, Qt.Key_Enter):
                typed()                   # 범위 밖(예: 999)이나 빈칸도 여기서 1~254 로 맞춤
                value.selectAll()
            else:
                QtyEdit.keyPressEvent(value, e)

        def focus_out(e):
            QtyEdit.focusOutEvent(value, e)
            typed()

        value.keyPressEvent = keys
        value.focusOutEvent = focus_out
        value.editingFinished.connect(typed)
        slider.valueChanged.connect(lambda v: (value.setText(str(v)), self._set("threshold", v)))
        slider.setToolTip("막대가 흐리면 올리고, 번지면 낮추세요")
        lay.addLayout(self._row("진하기 (흑백 기준)", slider, value))

        off_x, off_y = self._num("offset_x_mm", -20, 20, width=60), self._num("offset_y_mm", -20, 20, width=60)
        off_x.setToolTip("+ 면 오른쪽")
        off_y.setToolTip("+ 면 아래")
        lay.addLayout(self._row("위치 보정", label("가로", "muted13"), off_x, label("세로", "muted13"), off_y))
        lay.addLayout(self._row("라벨 사이 간격 (GAP)", self._num("gap_mm", 0, 20), unit="mm"))
        direction = ComboBox()
        direction.addItem("기본", 1)
        direction.addItem("180° 회전", 0)
        direction.setCurrentIndex(0 if self.s.direction == 1 else 1)
        direction.setFixedWidth(120)
        direction.currentIndexChanged.connect(lambda i: self._set("direction", direction.itemData(i)))
        lay.addLayout(self._row("출력 방향", direction))

        lay.addSpacing(6)
        ask_box = QFrame()
        ask_box.setObjectName("askBox")
        ask_box.setStyleSheet("QFrame#askBox { background: #F7F8F6; border-radius: 10px; }")
        al = QVBoxLayout(ask_box)
        al.setContentsMargins(12, 10, 12, 10)
        al.setSpacing(6)
        top = QHBoxLayout()
        texts = QVBoxLayout()
        texts.setSpacing(1)
        t1 = label("출력 전에 정렬 테스트 물어보기")
        t1.setStyleSheet("font-weight: 600; background: transparent;")
        t2 = label("출력 버튼을 누르면 테스트 라벨을 먼저 뽑을지 묻습니다", "muted")
        texts.addWidget(t1)
        texts.addWidget(t2)
        top.addLayout(texts, 1)
        self.ask_switch = Switch(self.s.ask_test)
        self.ask_switch.setAccessibleName("출력 전에 정렬 테스트 물어보기")
        top.addWidget(self.ask_switch, 0, Qt.AlignVCenter)
        al.addLayout(top)
        self.ask_only = QCheckBox("프린터를 다시 연결했거나 라벨 크기를 바꿨을 때만")
        self.ask_only.setChecked(self.s.ask_test_only_changed)
        self.ask_only.setEnabled(self.s.ask_test)
        self.ask_only.toggled.connect(lambda on: self._set("ask_test_only_changed", on))
        self.ask_switch.toggled.connect(lambda on: (self._set("ask_test", on), self.ask_only.setEnabled(on)))
        al.addWidget(self.ask_only)
        lay.addWidget(ask_box)
        test = QPushButton("정렬 테스트 라벨 출력")
        test.setObjectName("secondary")
        test.setToolTip("가장자리 2mm 안쪽 테두리 + 십자선. 네 변 간격이 같으면 정렬 OK")
        test.clicked.connect(self.print_test)
        lay.addWidget(test)
        hint = ("Windows 는 제조사 드라이버를 설치한 뒤 '시스템 프린터'를 권장합니다. "
                "'USB 직접'은 Zadig 로 WinUSB 드라이버를 설치해야 합니다."
                if sys.platform == "win32" else
                "macOS 는 'USB 직접'이 별도 설치 없이 동작합니다. "
                "'시스템 프린터'는 CUPS 에 등록된 프린터로 RAW 전송합니다.")
        lay.addWidget(label(hint, "muted", wrap=True))
        lay.addStretch(1)
        return c

    def _data_card(self):
        c, lay = card(spacing=10)
        head = QHBoxLayout()
        head.setSpacing(10)
        head.addWidget(label("데이터", "h2"))
        head.addWidget(label("라벨 출력 화면을 열면 이 시트를 기본으로 불러옵니다", "muted"), 0, Qt.AlignBottom)
        head.addStretch(1)
        lay.addLayout(head)
        lay.addWidget(label("기본 구글 시트 URL"))
        row = QHBoxLayout()
        row.setSpacing(10)
        self.sheet_edit = QLineEdit(self.s.default_sheet)
        self.sheet_edit.setPlaceholderText("https://docs.google.com/spreadsheets/d/…")
        self.sheet_edit.setClearButtonEnabled(True)
        self.sheet_edit.textChanged.connect(self._sheet_changed)
        self.check_btn = QPushButton("연결 확인")
        self.check_btn.clicked.connect(self.check_sheet)
        row.addWidget(self.sheet_edit, 1)
        row.addWidget(self.check_btn)
        lay.addLayout(row)
        self.sheet_status = label("", wrap=True)
        lay.addWidget(self.sheet_status)
        opts = QHBoxLayout()
        opts.setSpacing(12)
        auto = QCheckBox("앱을 열 때 자동으로 불러오기")
        auto.setChecked(self.s.auto_load)
        auto.toggled.connect(lambda on: self._set("auto_load", on))
        opts.addWidget(auto)
        opts.addStretch(1)
        opts.addWidget(label("상품명 열", "muted13"))
        opts.addWidget(self._text("name_column", 100))
        opts.addSpacing(8)
        opts.addWidget(label("바코드 열", "muted13"))
        opts.addWidget(self._text("barcode_column", 100))
        lay.addLayout(opts)
        lay.addWidget(label("시트 공유 설정을 '링크가 있는 모든 사용자 - 뷰어'로 바꾼 뒤 주소창의 URL을 그대로 붙여 넣으세요. "
                            "라벨 출력 화면에서 다른 시트나 엑셀을 열어도 이 기본값은 바뀌지 않습니다.", "muted", wrap=True))
        self._show_sheet_status(None, "")
        return c

    def _sheet_changed(self, text):
        self._set("default_sheet", text.strip())
        self._show_sheet_status(None, "")

    def _show_sheet_status(self, ok, text):
        if ok is None and not text:
            text = ("연결 확인을 누르면 시트를 읽을 수 있는지 확인합니다." if self.s.default_sheet
                    else "기본 시트가 없습니다. 라벨 출력 화면에서 매번 데이터를 골라야 합니다.")
        colors = {True: ("#E9F6EF", "#17603C", style.OK), False: ("#FDEDE7", "#9A3412", style.BAD),
                  None: (style.SUBTLE, style.TEXT2, "#A3A8A0")}[ok]
        bg, fg, dot = colors
        self.sheet_status.setText(f"<span style='color:{dot}'>●</span>&nbsp; {text}")
        self.sheet_status.setTextFormat(Qt.RichText)
        self.sheet_status.setStyleSheet(f"background: {bg}; color: {fg}; border-radius: 8px; padding: 8px 12px;")

    def check_sheet(self):
        url = self.s.default_sheet
        if not url:
            self._show_sheet_status(False, "구글 시트 URL 을 넣으세요.")
            return
        if not url.startswith("http"):
            self._show_sheet_status(False, "구글 시트 URL 이 아닙니다. (https://docs.google.com/spreadsheets/… )")
            return
        name_col, code_col = self.s.name_column, self.s.barcode_column
        self.check_btn.setEnabled(False)
        self.check_btn.setText("확인 중…")
        self._show_sheet_status(None, "시트를 확인하는 중…")

        def done(rows):
            self._show_sheet_status(True, f"연결됨 · 상품 {len(rows)}개 · 열: {name_col}, {code_col}")

        def failed(msg):
            self._show_sheet_status(False, msg.replace("\n", " "))

        def finished():
            self.check_btn.setEnabled(True)
            self.check_btn.setText("연결 확인")

        task = self._run(lambda: source.fetch_rows(url, name_col, code_col), done, failed)
        task.finished.connect(finished)

    def sync_from_settings(self):
        """다른 화면에서 바뀐 값(기본 시트, 테스트 질문)을 화면에 반영."""
        for w, setter, value in ((self.sheet_edit, "setText", self.s.default_sheet),
                                 (self.ask_switch, "setChecked", self.s.ask_test),
                                 (self.ask_only, "setChecked", self.s.ask_test_only_changed)):
            w.blockSignals(True)
            getattr(w, setter)(value)
            w.blockSignals(False)
        self.ask_switch.update()
        self.ask_only.setEnabled(self.s.ask_test)
        self._show_sheet_status(None, "")

    # ---------- 프린터 장치 ----------

    def _conn_changed(self, i):
        self._set("connection", "usb" if i == 0 else "system")
        self.refresh_devices()

    def refresh_devices(self):
        usb = self.s.connection == "usb"
        self.device_label.setText("USB 장치" if usb else "프린터 이름")
        self.device.clear()
        if usb:
            self.device.addItem(f"{self.s.vendor_id}:{self.s.product_id}  (찾는 중…)",
                                (self.s.vendor_id, self.s.product_id))
        else:
            self.device.addItem(self.s.system_printer or "(찾는 중…)", self.s.system_printer)
        fn = printer.list_usb_devices if usb else printer.list_system_printers
        self._run(fn, lambda found, u=usb: self._devices_found(u, found), lambda msg: self._devices_found(usb, []))

    def _devices_found(self, usb, found):
        if usb != (self.s.connection == "usb"):
            return
        self.device.clear()
        if usb:
            current = (self.s.vendor_id.lower(), self.s.product_id.lower())
            items = [(f"{v:04x}:{p:04x}  {d}".strip(), (f"{v:04x}", f"{p:04x}")) for v, p, d in found]
            if current not in [data for _, data in items]:
                items.insert(0, (f"{current[0]}:{current[1]}  (연결 안 됨)", current))
            for text, data in items:
                self.device.addItem(text, data)
            self.device.setCurrentIndex([d for _, d in items].index(current))
        else:
            names = list(found)
            if self.s.system_printer and self.s.system_printer not in names:
                names.insert(0, self.s.system_printer)
            for n in names:
                self.device.addItem(n, n)
            if not names:
                self.device.addItem("(등록된 프린터 없음)", "")
            elif self.s.system_printer:
                self.device.setCurrentIndex(names.index(self.s.system_printer))
            else:
                self._set("system_printer", names[0])

    def _device_picked(self, i):
        data = self.device.itemData(i)
        if self.s.connection == "usb":
            self.s.vendor_id, self.s.product_id = data
            self.changed.emit()
        else:
            self._set("system_printer", data)

    # ---------- 동작 ----------

    def _run(self, fn, on_done, on_fail=None):
        task = Task(lambda p, c: fn(), self)
        task.done.connect(on_done)
        task.failed.connect(on_fail or (lambda msg: QMessageBox.warning(self, "오류", msg)))
        task.finished.connect(lambda: self.tasks.remove(task) if task in self.tasks else None)
        self.tasks.append(task)
        task.start()
        return task

    def load_font_list(self):
        def done(entries):
            for key in ("title_font", "subtitle_font", "number_font"):
                combo = self.w[key]
                current = combo.currentText()
                combo.blockSignals(True)
                combo.clear()
                for name, family, style_name in entries:
                    combo.addItem(name)
                    combo.setItemData(combo.count() - 1, (family, style_name), FONT_ROLE)
                combo.setCurrentText(current)
                combo.blockSignals(False)
        self._run(fonts.font_entries, done, lambda msg: None)

    def print_test(self):
        s = copy.deepcopy(self.s)
        self._run(lambda: printer.print_test_frame(s),
                  lambda _: QMessageBox.information(self, "정렬 테스트", "테스트 라벨을 보냈습니다.\n"
                                                    "테두리 네 변의 간격이 같은지 확인하고 위치 보정 값을 맞추세요."),
                  lambda msg: QMessageBox.warning(self, "출력 오류", msg))

    def reset_label(self):
        d = config.Settings()
        for name in LABEL_SHAPE:
            self.w[name].setValue(getattr(d, name))
        self.w["title_font"].setCurrentText(d.title_font)
        self.w["subtitle_font"].setCurrentText(d.subtitle_font)
        self.w["number_font"].setCurrentText(d.number_font)
        self.w["dpi"].set_index(0)
        self._set("dpi", d.dpi)

    def update_preview(self):
        s = self.s
        W, H = s.label_size_dots
        self.info["라벨"].setText(f"{W} × {H} dot")
        missing = fonts.missing_fonts(s.title_font, s.subtitle_font, s.number_font)
        self.info["글꼴"].setText("내장 나눔고딕 (설정한 글꼴 없음)" if missing else "설치된 글꼴 사용")
        name, code = self.sample()
        try:
            layout = barcode.layout_label(name, code, s)
        except ValueError as e:
            self.preview.set_message(str(e))
            self.info["막대 최소 폭"].setText("-")
            return
        img = printed_look(barcode.render_label(layout), s.threshold)
        self.preview.set_label(pil_to_pixmap(img), W / H,
                               (s.margin_mm / s.label_w_mm, s.margin_mm / s.label_h_mm))
        mw = layout["module_w"]
        self.info["막대 최소 폭"].setText(f"{mw} dot ({mw / s.dots_per_mm:.3g}mm)")
