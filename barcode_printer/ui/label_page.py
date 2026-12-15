"""라벨 출력: 시트 상품과 PDF 라벨을 한 목록에서 골라 출력하거나 파일로 저장."""

import copy
import os

from PySide6.QtCore import QTimer, QUrl, Qt, Signal
from PySide6.QtGui import QColor, QDesktopServices, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QHeaderView, QLineEdit, QMenu,
    QMessageBox, QProgressBar, QPushButton, QSplitter, QStackedWidget, QStyle, QStyledItemDelegate,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from .. import barcode, fonts, pdf, printer, source
from . import style
from .common import Task, pil_to_pixmap, printed_look
from .dialogs import PrintConfirmDialog, SaveDialog, SourceDialog, TestCheckDialog
from .widgets import HeaderBar, LabelView, Segmented, Stepper, card, icon_tile, label

COL_CHECK, COL_NAME, COL_CODE, COL_QTY = range(4)
SHEET, PDF, MANUAL = "sheet", "pdf", "manual"
VIEW_ALL, VIEW_CHECKED, VIEW_PDF = range(3)
UNREAD = "(읽지 못함)"


def split_title(text):
    name, sep, option = (t.strip() for t in text.partition("/"))
    return (name, option) if sep else (text.strip(), "")


def describe_source(src):
    if not src:
        return "구글 시트나 엑셀을 불러오세요", "설정 › 데이터에서 기본 시트를 정해 두면 자동으로 불러옵니다"
    if src.startswith("http"):
        return "구글 시트", "docs.google.com/spreadsheets/…"
    folder = os.path.basename(os.path.dirname(src))
    return os.path.basename(src), f"…/{folder}" if folder else ""


def _tag(painter, x, cy, text, fg, bg, size=11):
    f = style.app_font(size)
    f.setBold(True)
    painter.setFont(f)
    w = painter.fontMetrics().horizontalAdvance(text) + 10
    painter.setPen(Qt.NoPen)
    painter.setBrush(QColor(bg))
    painter.drawRoundedRect(x, cy - 9, w, 18, 4, 4)
    painter.setPen(QColor(fg))
    painter.drawText(x, cy - 9, w, 18, Qt.AlignCenter, text)
    return w


class NameDelegate(QStyledItemDelegate):
    """상품명(굵게) + 둘째 줄(옵션 · PDF 파일). PDF 표시와 '시트와 같은 바코드' 경고도 그림."""

    def __init__(self, page):
        super().__init__(page.table)
        self.page = page

    def paint(self, p, option, index):
        table = self.page.table
        r = index.row()
        info = self.page.row_info(r)
        if option.state & QStyle.State_Selected:
            p.fillRect(option.rect, QColor(style.SELECTED))
        name, opt = split_title(index.data() or "")
        checked = table.item(r, COL_CHECK).checkState() == Qt.Checked
        rect = option.rect.adjusted(8, 0, -8, 0)
        top = rect.adjusted(0, 7, 0, -rect.height() // 2)
        bottom = rect.adjusted(0, rect.height() // 2 + 1, 0, 0)
        p.save()
        p.setRenderHint(p.RenderHint.Antialiasing)
        x = top.left()
        if info["kind"] == PDF:
            x += _tag(p, x, top.center().y() + 2, "PDF", "#B4362B", "#FDECEA") + 6
        f = style.app_font(14)
        f.setWeight(f.Weight.DemiBold)
        p.setFont(f)
        p.setPen(QColor(style.INK if checked else style.MUTED))
        text = name or "(상품명 없음)"
        p.drawText(top.adjusted(x - top.left(), 0, 0, 0), Qt.AlignLeft | Qt.AlignBottom,
                   p.fontMetrics().elidedText(text, Qt.ElideRight, top.right() - x))
        sub = opt
        if info["kind"] == PDF:
            fname = os.path.basename(info["path"])
            sub = " · ".join(filter(None, [opt, fname + (f" {info['page'] + 1}p" if info["pages"] > 1 else "")]))
        p.setFont(style.app_font(12))
        p.setPen(QColor(style.MUTED))
        fm = p.fontMetrics()
        dup = info["kind"] == PDF and table.item(r, COL_CODE).text() in self.page.sheet_codes
        sub_text = fm.elidedText(sub, Qt.ElideRight, bottom.width() - (130 if dup else 0))
        p.drawText(bottom, Qt.AlignLeft | Qt.AlignTop, sub_text)
        if dup:
            sx = bottom.left() + fm.horizontalAdvance(sub_text) + (8 if sub_text else 0)
            _tag(p, sx, bottom.top() + 9, "시트와 같은 바코드", "#8A4B00", "#FFF1DB")
        p.restore()


class LabelPage(QWidget):
    back = Signal()
    open_settings = Signal()
    settings_changed = Signal()
    data_changed = Signal()

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.s = settings
        self.task = None
        self.sheet_count = 0
        self.sheet_codes = set()
        self.pdf_images = {}          # (경로, 페이지) → 라벨 크기 이미지
        self.auto_tried = None        # 마지막으로 자동 불러오기를 시도한 기본 시트 URL
        self.setObjectName("page")

        self.header = HeaderBar("라벨 출력")
        self.header.back.connect(self.back)

        # ----- 데이터 카드: 왼쪽 시트 / 오른쪽 PDF -----
        src_card = QFrame()
        src_card.setObjectName("card")
        sc = QHBoxLayout(src_card)
        sc.setContentsMargins(0, 0, 0, 0)
        sc.setSpacing(0)

        sheet_half = QWidget()
        sh = QHBoxLayout(sheet_half)
        sh.setContentsMargins(16, 14, 16, 14)
        sh.setSpacing(14)
        sh.addWidget(icon_tile("sheet", "#1B7A43", "#E6F4EA"))
        texts = QVBoxLayout()
        texts.setSpacing(2)
        title_row = QHBoxLayout()
        title_row.setSpacing(6)
        self.src_title = label("", "strong")
        self.default_tag = label("기본 시트")
        self.default_tag.setStyleSheet(f"background: {style.ACCENT_SOFT}; color: {style.ACCENT}; border-radius: 4px;"
                                       "padding: 1px 6px; font-size: 11px; font-weight: 700;")
        title_row.addWidget(self.src_title)
        title_row.addWidget(self.default_tag)
        title_row.addStretch(1)
        self.src_sub = label("", "muted")
        texts.addLayout(title_row)
        texts.addWidget(self.src_sub)
        sh.addLayout(texts, 1)
        self.reload_btn = QPushButton("다시 불러오기")
        self.reload_btn.clicked.connect(lambda: self.load(self.s.source))
        self.change_btn = QPushButton("바꾸기…")
        self.change_btn.clicked.connect(self.choose_source)
        sh.addWidget(self.reload_btn)
        sh.addWidget(self.change_btn)

        divider = QWidget()
        divider.setFixedWidth(1)
        divider.setStyleSheet(f"background: {style.DIVIDER};")

        pdf_half = QWidget()
        ph = QHBoxLayout(pdf_half)
        ph.setContentsMargins(16, 14, 16, 14)
        ph.setSpacing(14)
        ph.addWidget(icon_tile("pdf", "#B4362B", "#FDECEA"))
        texts = QVBoxLayout()
        texts.setSpacing(2)
        self.pdf_title = label("", "strong")
        self.pdf_sub = label("", "muted")
        texts.addWidget(self.pdf_title)
        texts.addWidget(self.pdf_sub)
        ph.addLayout(texts, 1)
        self.pdf_clear_btn = QPushButton("비우기")
        self.pdf_clear_btn.clicked.connect(self.clear_pdfs)
        self.pdf_add_btn = QPushButton("+ PDF 추가…")
        self.pdf_add_btn.clicked.connect(self.browse_pdfs)
        ph.addWidget(self.pdf_clear_btn)
        ph.addWidget(self.pdf_add_btn)

        sc.addWidget(sheet_half, 1)
        sc.addWidget(divider)
        sc.addWidget(pdf_half, 1)

        # ----- 출력 목록 -----
        list_card, ll = card(margins=(0, 0, 0, 0), spacing=0)
        tools = QHBoxLayout()
        tools.setContentsMargins(16, 12, 16, 12)
        tools.setSpacing(10)
        self.search = QLineEdit()
        self.search.setObjectName("search")
        self.search.setPlaceholderText("상품명이나 바코드로 검색")
        self.search.setClearButtonEnabled(True)
        self.search.addAction(style.icon("search", style.MUTED, 16), QLineEdit.LeadingPosition)
        self.search.textChanged.connect(self.apply_filter)
        self.view_seg = Segmented(["전체 0", "선택 0", "PDF 0"])
        self.view_seg.changed.connect(lambda _: self.apply_filter())
        add_btn = QPushButton("+ 행 추가")
        add_btn.setObjectName("ghost")
        add_btn.clicked.connect(self.add_empty_row)
        self.del_btn = QPushButton("선택 행 삭제")
        self.del_btn.setObjectName("danger")
        self.del_btn.setToolTip("목록에서 고른 행을 지웁니다 (Delete 키). 원본 시트/파일은 바뀌지 않습니다.")
        self.del_btn.setEnabled(False)
        self.del_btn.clicked.connect(self.delete_selected)
        tools.addWidget(self.search, 1)
        tools.addWidget(self.view_seg)
        tools.addWidget(add_btn)
        tools.addWidget(self.del_btn)
        ll.addLayout(tools)
        line = QWidget()
        line.setFixedHeight(1)
        line.setStyleSheet(f"background: {style.DIVIDER};")
        ll.addWidget(line)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["", "상품명", "바코드", "수량"])
        for col, align in ((COL_NAME, Qt.AlignLeft), (COL_CODE, Qt.AlignLeft), (COL_QTY, Qt.AlignRight)):
            self.table.horizontalHeaderItem(col).setTextAlignment(align | Qt.AlignVCenter)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(COL_CHECK, QHeaderView.Fixed)
        hh.setSectionResizeMode(COL_NAME, QHeaderView.Stretch)
        hh.setSectionResizeMode(COL_CODE, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(COL_QTY, QHeaderView.Fixed)
        hh.setHighlightSections(False)
        self.table.setColumnWidth(COL_CHECK, 44)
        self.table.setColumnWidth(COL_QTY, 146)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(54)
        self.table.setShowGrid(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        self.table.setItemDelegateForColumn(COL_NAME, NameDelegate(self))
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.table_menu)
        self.table.currentCellChanged.connect(lambda *_: self.update_preview())
        self.table.itemSelectionChanged.connect(self._selection_changed)
        self.table.itemChanged.connect(self._item_changed)
        QShortcut(QKeySequence.Delete, self.table, self.delete_selected)
        QShortcut(QKeySequence(Qt.Key_Backspace), self.table, self.delete_selected)
        ll.addWidget(self.table, 1)

        # ----- 미리보기 -----
        prev_card, pl = card(spacing=14)
        prev_card.setMinimumWidth(320)
        head = QHBoxLayout()
        head.addWidget(label("미리보기", "h2"))
        head.addStretch(1)
        self.look_seg = Segmented(["출력 모양", "원본"])
        self.look_seg.changed.connect(lambda _: self.update_preview())
        head.addWidget(self.look_seg)
        pl.addLayout(head)
        self.preview = LabelView(min_height=200)
        pl.addWidget(self.preview, 1)
        info = QGridLayout()
        info.setHorizontalSpacing(16)
        info.setVerticalSpacing(8)
        self.info = {}
        for i, key in enumerate(("출처", "출력 방식", "라벨")):
            info.addWidget(label(key, "muted13"), i, 0)
            v = label("", wrap=True)
            info.addWidget(v, i, 1)
            self.info[key] = v
        info.setColumnStretch(1, 1)
        pl.addLayout(info)
        to_settings = QPushButton("라벨 모양 바꾸기 →")
        to_settings.setObjectName("ghost")
        to_settings.clicked.connect(self.open_settings)
        pl.addWidget(to_settings, 0, Qt.AlignLeft)

        split = QSplitter()
        split.setChildrenCollapsible(False)
        split.setHandleWidth(20)
        split.setStyleSheet("QSplitter::handle { background: transparent; }")
        split.addWidget(list_card)
        split.addWidget(prev_card)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 1)
        split.setSizes([720, 360])

        # ----- 하단 실행 바 -----
        bar, bl = card(margins=(16, 12, 16, 12), spacing=12, horizontal=True)
        self.bottom_stack = QStackedWidget()
        self.summary = label("", "summary")
        self.summary.setTextFormat(Qt.RichText)
        prog = QWidget()
        pgl = QHBoxLayout(prog)
        pgl.setContentsMargins(0, 0, 0, 0)
        self.progress_text = label("", "summary")
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        pgl.addWidget(self.progress_text)
        pgl.addWidget(self.progress, 1)
        self.bottom_stack.addWidget(self.summary)
        self.bottom_stack.addWidget(prog)
        self.cancel_btn = QPushButton("중지")
        self.cancel_btn.setObjectName("secondary")
        self.cancel_btn.clicked.connect(lambda: self.task and self.task.cancel())
        self.cancel_btn.hide()
        self.export_btn = QPushButton("파일로 저장…")
        self.export_btn.setObjectName("secondary")
        self.export_btn.clicked.connect(self.export)
        self.print_btn = QPushButton("출력")
        self.print_btn.setObjectName("primary")
        self.print_btn.clicked.connect(self.print_labels)
        bl.addWidget(self.bottom_stack, 1)
        bl.addWidget(self.cancel_btn)
        bl.addWidget(self.export_btn)
        bl.addWidget(self.print_btn)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(32, 28, 32, 28)
        lay.setSpacing(20)
        lay.addWidget(self.header)
        lay.addWidget(src_card)
        lay.addWidget(split, 1)
        lay.addWidget(bar)

        self.flash_timer = QTimer(self, singleShot=True, interval=6000)
        self.flash_timer.timeout.connect(self.update_summary)
        self.update_source_card()
        self.update_summary()
        self.update_preview()

    # ---------- 행 정보 ----------

    def row_info(self, r):
        return self.table.item(r, COL_CHECK).data(Qt.UserRole)

    def rows_of(self, kind):
        return [r for r in range(self.table.rowCount()) if self.row_info(r)["kind"] == kind]

    def pdf_files(self):
        files = []
        for r in self.rows_of(PDF):
            path = self.row_info(r)["path"]
            if path not in files:
                files.append(path)
        return files

    # ---------- 데이터 카드 ----------

    def update_source_card(self):
        src = self.s.source if self.sheet_count else ""
        title, sub = describe_source(src)
        if self.sheet_count:
            sub = f"{sub} · {self.sheet_count}개 불러옴"
        self.src_title.setText(title)
        self.src_sub.setText(sub)
        self.default_tag.setVisible(bool(src) and src == self.s.default_sheet)
        self.reload_btn.setVisible(bool(src))
        self.change_btn.setText("바꾸기…" if src else "불러오기…")

        files = self.pdf_files()
        pages = len(self.rows_of(PDF))
        if files:
            self.pdf_title.setText(f"PDF 라벨 {len(files)}개" + (f" · {pages}페이지" if pages != len(files) else ""))
            names = ", ".join(os.path.basename(f) for f in files)
            self.pdf_sub.setText(names if len(names) < 70 else names[:68] + "…")
        else:
            self.pdf_title.setText("PDF 라벨")
            self.pdf_sub.setText("따로 만든 PDF 라벨도 같은 목록에 넣어 출력할 수 있습니다")
        self.pdf_clear_btn.setVisible(bool(files))

    def data_text(self):
        parts = []
        if self.sheet_count:
            parts.append(f"{describe_source(self.s.source)[0]} {self.sheet_count}개")
        if self.pdf_files():
            parts.append(f"PDF {len(self.pdf_files())}개")
        if parts:
            return "최근 데이터 · " + " · ".join(parts)
        return "엑셀·CSV·PDF 파일을 창에 끌어다 놓아도 됩니다"

    def choose_source(self):
        dlg = SourceDialog(self.s, self)
        if dlg.exec() and dlg.value():
            if dlg.set_as_default():
                self.s.default_sheet = dlg.value()
                self.settings_changed.emit()
            self.load(dlg.value())

    def set_source(self, src):
        self.load(src)

    def load_if_needed(self):
        """화면에 들어올 때 기본 시트를 자동으로 불러옴.

        - 아직 시도하지 않은 기본 시트 URL 이면 불러옴 (설정에서 새로 넣거나 바꾼 경우 포함)
        - 이미 다른 시트/엑셀을 직접 불러와 쓰는 중이면 덮어쓰지 않음
        """
        url = self.s.default_sheet
        if self.busy() or not (self.s.auto_load and url) or url == self.auto_tried:
            return
        using_other = self.rows_of(SHEET) and self.s.source not in (url, self.auto_tried)
        self.auto_tried = url
        if not using_other:
            self.load(url)

    def load(self, src):
        if self.busy() or not src:
            return
        name_col, code_col = self.s.name_column, self.s.barcode_column

        def done(rows):
            self.s.source = src
            self.settings_changed.emit()
            self.populate_sheet(rows)

        self.start_task(lambda p, c: source.fetch_rows(src, name_col, code_col), done, "데이터를 불러오는 중…")

    def populate_sheet(self, rows):
        """시트 행만 새것으로 바꿈. PDF 와 직접 추가한 행은 그대로."""
        self.table.blockSignals(True)
        for r in reversed(self.rows_of(SHEET)):
            self.table.removeRow(r)
        for i, (name, code) in enumerate(rows):
            self._insert_row(i, name, code, {"kind": SHEET})
        self.table.blockSignals(False)
        self.sheet_count = len(rows)
        self.after_rows_changed()
        if rows:
            self.table.setCurrentCell(0, COL_NAME)
        self.flash(f"{len(rows)}개 상품을 불러왔습니다.")

    # ---------- PDF ----------

    def browse_pdfs(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "PDF 라벨 추가", "", "PDF (*.pdf)")
        if paths:
            self.add_pdfs(paths)

    def add_pdfs(self, paths):
        if self.busy():
            QMessageBox.information(self, "작업 중", "지금 작업이 끝난 뒤에 다시 추가하세요.")
            return
        known = {os.path.abspath(p) for p in self.pdf_files()}
        paths = [p for p in paths if os.path.abspath(p) not in known]
        if not paths:
            self.flash("이미 목록에 있는 PDF 입니다.")
            return
        size = self.s.label_size_dots
        names = {}
        for r in self.rows_of(SHEET):
            names.setdefault(self.table.item(r, COL_CODE).text().strip(), self.table.item(r, COL_NAME).text())

        def work(progress, cancelled):
            result, errors = [], []
            for n, path in enumerate(paths, 1):
                if cancelled():
                    break
                progress(n - 1, len(paths), f"{os.path.basename(path)} 읽는 중…")
                try:
                    result.append((path, pdf.read_pages(path, size, names.get, cancelled)))
                except Exception as e:  # noqa: BLE001
                    errors.append(f"{os.path.basename(path)}: {e}")
            return result, errors

        self.start_task(work, self._pdfs_read, "PDF 를 읽는 중…", cancellable=True)

    def _pdfs_read(self, payload):
        result, errors = payload
        self.table.blockSignals(True)
        first_new = self.table.rowCount()
        unread = 0
        for path, pages in result:
            for i, (name, code, img) in enumerate(pages):
                self.pdf_images[(path, i)] = img
                unread += not code
                self._insert_row(self.table.rowCount(), name, code,
                                 {"kind": PDF, "path": path, "page": i, "pages": len(pages)})
        self.table.blockSignals(False)
        added = self.table.rowCount() - first_new
        if added:
            self.view_seg.set_index(VIEW_ALL)
        self.after_rows_changed()
        if added:
            self.table.setCurrentCell(first_new, COL_NAME)
            self.table.scrollToItem(self.table.item(first_new, COL_NAME))
        msg = f"PDF {len(result)}개에서 라벨 {added}장을 추가했습니다."
        if unread:
            msg += f" ({unread}장은 바코드를 읽지 못했습니다)"
        self.flash(msg)
        if errors:
            QMessageBox.warning(self, "PDF 오류", "열 수 없는 PDF 가 있습니다.\n" + "\n".join(errors))

    def clear_pdfs(self):
        if self.busy():
            return
        for r in reversed(self.rows_of(PDF)):
            self.table.removeRow(r)
        self.pdf_images.clear()
        self.after_rows_changed()

    # ---------- 목록 ----------

    def _insert_row(self, r, name, code, info, qty=0, checked=False):
        self.table.insertRow(r)
        check = QTableWidgetItem()
        check.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
        check.setCheckState(Qt.Checked if checked else Qt.Unchecked)
        check.setData(Qt.UserRole, info)
        code_item = QTableWidgetItem(code)
        code_item.setFont(style.mono_font(13))
        if info["kind"] == PDF:
            # PDF 라벨은 그림 그대로 출력하므로 바코드는 고칠 수 없음
            code_item.setFlags(code_item.flags() & ~Qt.ItemIsEditable)
            if not code:
                code_item.setText(UNREAD)
                code_item.setForeground(QColor(style.MUTED))
        self.table.setItem(r, COL_CHECK, check)
        self.table.setItem(r, COL_NAME, QTableWidgetItem(name))
        self.table.setItem(r, COL_CODE, code_item)
        self.table.setItem(r, COL_QTY, QTableWidgetItem())
        stepper = Stepper(qty)
        cell = QWidget()
        cl = QHBoxLayout(cell)
        cl.setContentsMargins(0, 0, 12, 0)
        cl.addStretch(1)
        cl.addWidget(stepper)
        stepper.changed.connect(lambda v, it=check: self._qty_changed(it, v))
        self.table.setCellWidget(r, COL_QTY, cell)

    def _stepper(self, r):
        return self.table.cellWidget(r, COL_QTY).findChild(Stepper)

    def _qty_changed(self, check_item, value):
        # 수량이 생기면 체크, 0 이 되면 체크 해제 (체크 = 이번에 출력할 라벨)
        want = Qt.Checked if value > 0 else Qt.Unchecked
        if check_item.checkState() != want:
            check_item.setCheckState(want)      # itemChanged → update_summary
        else:
            self.update_summary()

    def add_empty_row(self):
        self.search.clear()
        self.view_seg.set_index(VIEW_ALL)
        self.table.blockSignals(True)
        r = len(self.rows_of(SHEET)) + len(self.rows_of(MANUAL))
        self._insert_row(r, "", "", {"kind": MANUAL})
        self.table.blockSignals(False)
        self.after_rows_changed()
        self.table.setCurrentCell(r, COL_NAME)
        self.table.editItem(self.table.item(r, COL_NAME))

    def selected_rows(self):
        return sorted({i.row() for i in self.table.selectedIndexes() if not self.table.isRowHidden(i.row())})

    def _selection_changed(self):
        n = len(self.selected_rows())
        self.del_btn.setEnabled(n > 0 and not self.busy())
        self.del_btn.setText(f"{n}개 행 삭제" if n > 1 else "선택 행 삭제")

    def delete_selected(self):
        rows = self.selected_rows()
        if not rows or self.busy():
            return
        if len(rows) > 1 and QMessageBox.question(
                self, "행 삭제", f"{len(rows)}개 행을 목록에서 지울까요?\n(원본 시트/파일은 바뀌지 않습니다)") != QMessageBox.Yes:
            return
        for r in reversed(rows):
            if self.row_info(r)["kind"] == SHEET:
                self.sheet_count -= 1
            self.table.removeRow(r)
        self.after_rows_changed()
        self._selection_changed()
        self.flash(f"{len(rows)}개 행을 지웠습니다.")

    def table_menu(self, pos):
        menu = QMenu(self)
        menu.addAction("보이는 행 모두 체크", lambda: self.set_all_checked(True))
        menu.addAction("보이는 행 모두 체크 해제", lambda: self.set_all_checked(False))
        menu.addSeparator()
        menu.addAction("선택 행 삭제", self.delete_selected)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def set_all_checked(self, checked):
        self.table.blockSignals(True)
        for r in range(self.table.rowCount()):
            if not self.table.isRowHidden(r):
                self.table.item(r, COL_CHECK).setCheckState(Qt.Checked if checked else Qt.Unchecked)
        self.table.blockSignals(False)
        self.table.viewport().update()
        self.update_summary()

    def apply_filter(self):
        q = self.search.text().strip().lower()
        view = self.view_seg.index()
        for r in range(self.table.rowCount()):
            info = self.row_info(r)
            text = f"{self.table.item(r, COL_NAME).text()} {self.table.item(r, COL_CODE).text()}".lower()
            if info["kind"] == PDF:
                text += " " + os.path.basename(info["path"]).lower()
            hidden = (bool(q) and q not in text) \
                or (view == VIEW_CHECKED and self.table.item(r, COL_CHECK).checkState() != Qt.Checked) \
                or (view == VIEW_PDF and info["kind"] != PDF)
            self.table.setRowHidden(r, hidden)

    def after_rows_changed(self):
        self.update_source_card()
        self.apply_filter()
        self.update_summary()
        self.update_preview()
        self.data_changed.emit()

    def _item_changed(self, item):
        self.update_summary()
        if item.column() == COL_CHECK:
            self.table.viewport().update()
        if item.row() == self.table.currentRow():
            self.update_preview()

    def row_data(self, r):
        """(상품명, 바코드, 장수, PDF이미지 또는 None)"""
        info = self.row_info(r)
        img = self.pdf_images.get((info["path"], info["page"])) if info["kind"] == PDF else None
        code = self.table.item(r, COL_CODE).text().strip()
        if info["kind"] == PDF and code == UNREAD:
            code = ""
        return self.table.item(r, COL_NAME).text().strip(), code, self._stepper(r).value(), img

    def _usable(self, r):
        return self.row_info(r)["kind"] == PDF or bool(self.table.item(r, COL_CODE).text().strip())

    def checked_rows(self):
        return [self.row_data(r) for r in range(self.table.rowCount())
                if self.table.item(r, COL_CHECK).checkState() == Qt.Checked and self._usable(r)]

    def all_rows(self):
        return [self.row_data(r) for r in range(self.table.rowCount()) if self._usable(r)]

    def update_summary(self):
        self.sheet_codes = {self.table.item(r, COL_CODE).text().strip() for r in self.rows_of(SHEET)}
        rows = self.checked_rows()
        total = sum(q for _, _, q, _ in rows)
        pdf_n = sum(1 for *_, img in rows if img is not None)
        self.view_seg.set_text(VIEW_ALL, f"전체 {self.table.rowCount()}")
        self.view_seg.set_text(VIEW_CHECKED, f"선택 {len(rows)}")
        self.view_seg.set_text(VIEW_PDF, f"PDF {len(self.rows_of(PDF))}")
        if not self.flash_timer.isActive():
            extra = f" <span style='color:{style.MUTED}'>· PDF {pdf_n}종 포함</span>" if pdf_n else ""
            self.summary.setText(f"<b>{len(rows)}종</b> 선택 · 총 <b>{total}장</b>{extra}")
        self.print_btn.setText(f"{total}장 출력" if total else "출력")
        self.print_btn.setEnabled(total > 0 and not self.busy())
        self.export_btn.setEnabled(self.table.rowCount() > 0 and not self.busy())

    def flash(self, msg):
        self.summary.setText(msg)
        self.flash_timer.start()

    # ---------- 미리보기 ----------

    def current_label(self):
        """(상품명, 바코드) — 설정 화면 미리보기와 첫 화면에서 사용."""
        r = self.table.currentRow()
        if r >= 0 and self.row_info(r)["kind"] != PDF:
            name, code, _, _ = self.row_data(r)
            if code:
                return name, code
        for r in self.rows_of(SHEET):
            name, code, _, _ = self.row_data(r)
            if code:
                return name, code
        return "상품명 / 옵션", "8800000000000"

    def render_current(self, printed=True):
        name, code = self.current_label()
        layout = barcode.layout_label(name, code, self.s)
        img = barcode.render_label(layout)
        return layout, pil_to_pixmap(printed_look(img, self.s.threshold) if printed else img)

    def update_preview(self):
        s = self.s
        W, H = s.label_size_dots
        printed = self.look_seg.index() == 0
        r = self.table.currentRow()
        self.preview.badge = ""
        if r < 0:
            self.preview.set_message("목록에서 상품을 고르면 라벨이 여기에 표시됩니다.")
            for v in self.info.values():
                v.setText("-")
            return
        info = self.row_info(r)
        name, code, _, img = self.row_data(r)
        if info["kind"] == PDF:
            self.info["출처"].setText(f"{os.path.basename(info['path'])} · {info['page'] + 1}페이지")
            self.info["출력 방식"].setText("PDF 페이지를 그대로 출력")
            self.info["라벨"].setText(f"{s.label_w_mm:g} × {s.label_h_mm:g}mm 에 맞춰 출력")
            self.preview.badge = "PDF 원본"
            if img is None:
                self.preview.set_message("PDF 미리보기가 없습니다.")
            else:
                self.preview.set_label(pil_to_pixmap(printed_look(img, s.threshold) if printed else img), W / H)
            return
        if info["kind"] == MANUAL:
            self.info["출처"].setText("직접 입력")
        else:
            title = describe_source(s.source)[0]
            self.info["출처"].setText(title + (" (기본 시트)" if s.source == s.default_sheet else ""))
        missing = fonts.missing_fonts(s.title_font, s.subtitle_font, s.number_font)
        self.info["출력 방식"].setText("라벨을 새로 그려서 출력" + (" (글꼴 없음 → 내장 나눔고딕)" if missing else ""))
        if not code:
            self.preview.set_message("바코드를 입력하세요.")
            self.info["라벨"].setText("-")
            return
        try:
            layout = barcode.layout_label(name, code, s)
        except ValueError as e:
            self.preview.set_message(str(e))
            self.info["라벨"].setText("-")
            return
        out = barcode.render_label(layout)
        self.preview.set_label(pil_to_pixmap(printed_look(out, s.threshold) if printed else out), W / H)
        mw = layout["module_w"]
        self.info["라벨"].setText(f"{s.label_w_mm:g} × {s.label_h_mm:g}mm · 막대 최소 폭 {mw} dot "
                                 f"({'인식 양호' if mw >= 2 else '너무 가늘 수 있음'})")

    # ---------- 저장 ----------

    def busy(self):
        return self.task is not None and self.task.isRunning()

    def export(self):
        if self.busy():
            return
        checked = [(n, c, img) for n, c, _, img in self.checked_rows()]
        everything = [(n, c, img) for n, c, _, img in self.all_rows()]
        dlg = SaveDialog(self.s, checked, everything, self)
        if not dlg.exec():
            return
        rows, fmts, merged, out = dlg.rows(), dlg.formats(), dlg.merged_on(), dlg.out_dir
        self.settings_changed.emit()
        s = copy.deepcopy(self.s)

        def done(count):
            self.flash(f"{count}개 라벨을 저장했습니다.")
            box = QMessageBox(QMessageBox.Information, "저장 완료", f"{count}개 라벨을 저장했습니다.\n{out}", parent=self)
            open_btn = box.addButton("폴더 열기", QMessageBox.AcceptRole)
            box.addButton("닫기", QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is open_btn:
                QDesktopServices.openUrl(QUrl.fromLocalFile(out))

        self.start_task(lambda p, c: barcode.export_labels(rows, s, out, p, c, fmts, merged), done, "저장 중…",
                        cancellable=True)

    # ---------- 출력 ----------

    def print_labels(self):
        rows = [r for r in self.checked_rows() if r[2] > 0]
        if self.busy() or not rows:
            return
        if not self.s.should_ask_test():
            self.do_print(rows)
            return
        total = sum(q for _, _, q, _ in rows)
        pdf_n = sum(1 for *_, img in rows if img is not None)
        target = (f"USB {self.s.vendor_id}:{self.s.product_id}" if self.s.connection == "usb"
                  else self.s.system_printer or "시스템 프린터")
        summary = f"{len(rows)}종 선택" + (f" · PDF {pdf_n}종 포함" if pdf_n else "") + \
            f" · {target} · {self.s.label_w_mm:g}×{self.s.label_h_mm:g}mm"
        dlg = PrintConfirmDialog(self.s, total, summary, self)
        dlg.open_settings.connect(self.open_settings)
        result = dlg.exec()
        self.settings_changed.emit()        # "바뀌었을 때만 묻기" 체크 저장
        if result == PrintConfirmDialog.TEST:
            self.run_test(rows)
        elif result == PrintConfirmDialog.DIRECT:
            self.mark_tested()
            self.do_print(rows)

    def mark_tested(self):
        self.s.tested_signature = self.s.printer_signature()
        self.settings_changed.emit()

    def run_test(self, rows):
        total = sum(q for _, _, q, _ in rows)
        s = copy.deepcopy(self.s)

        def after(_):
            result = TestCheckDialog(total, self).exec()
            if result == TestCheckDialog.PRINT:
                self.mark_tested()
                QTimer.singleShot(0, lambda: self.do_print(rows))
            elif result == TestCheckDialog.AGAIN:
                QTimer.singleShot(0, lambda: self.run_test(rows))
            elif result == TestCheckDialog.SETTINGS:
                self.open_settings.emit()

        self.start_task(lambda p, c: printer.print_test_frame(s), after, "정렬 테스트 라벨 출력 중…")

    def do_print(self, rows):
        if self.busy():
            return
        s = copy.deepcopy(self.s)
        jobs = [((lambda img=img: img) if img is not None else (lambda n=n, c=c: barcode.make_label(n, c, s)), q)
                for n, c, q, img in rows]
        self.start_task(lambda p, c: printer.print_images(jobs, s, p, c),
                        lambda n: self.flash(f"{n}종류 전송 완료 — 프린터가 마지막 장을 뽑을 때까지 기다리세요."),
                        "출력 중…", cancellable=True)

    # ---------- 작업 실행 ----------

    def start_task(self, fn, on_done, message, cancellable=False):
        self.task = Task(fn, self)
        self.task.progress.connect(self._on_progress)
        self.task.done.connect(on_done)
        self.task.failed.connect(lambda msg: QMessageBox.warning(self, "오류", msg))
        self.task.finished.connect(lambda: self._set_running(False))
        self.progress_text.setText(message)
        self.progress.setRange(0, 0)
        self.cancel_btn.setVisible(cancellable)
        self._set_running(True)
        self.task.start()

    def _on_progress(self, n, total, msg):
        self.progress.setRange(0, total)
        self.progress.setValue(n)
        self.progress_text.setText(msg)

    def _set_running(self, running):
        self.bottom_stack.setCurrentIndex(1 if running else 0)
        for b in (self.reload_btn, self.change_btn, self.pdf_add_btn, self.pdf_clear_btn):
            b.setEnabled(not running)
        if not running:
            self.cancel_btn.hide()
        self._selection_changed()
        self.update_summary()
