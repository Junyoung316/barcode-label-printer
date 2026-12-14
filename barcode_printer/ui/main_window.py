import copy
import os
import sys

from PySide6.QtCore import QEvent, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget, QWidget

from .. import APP_NAME, APP_TITLE, __version__, config, printer
from . import style
from .common import Task
from .home import HomePage
from .label_page import LabelPage
from .settings_page import SettingsPage

STATUS_INTERVAL_MS = 4000
DATA_EXTS = (".xlsx", ".xlsm", ".csv")
DRAG_EVENTS = (QEvent.DragEnter, QEvent.DragMove, QEvent.Drop)


def dropped_files(mime):
    """끌어다 놓은 것 중 PDF 와 데이터 파일 경로."""
    if not mime.hasUrls():
        return [], []
    paths = [u.toLocalFile() for u in mime.urls() if u.isLocalFile()]
    pdfs = [p for p in paths if p.lower().endswith(".pdf") and os.path.isfile(p)]
    data = [p for p in paths if p.lower().endswith(DATA_EXTS) and os.path.isfile(p)]
    return pdfs, data


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_TITLE} {__version__}")
        self.resize(1280, 820)
        self.setMinimumSize(1040, 700)
        self.s = config.load_settings()

        self.home = HomePage(self.s)
        self.labels = LabelPage(self.s)
        self.settings = SettingsPage(self.s, sample=self.labels.current_label)
        self.stack = QStackedWidget()
        for page in (self.home, self.labels, self.settings):
            self.stack.addWidget(page)
        self.setCentralWidget(self.stack)

        # 화면 이동. 설정은 연 곳으로 돌아감 (라벨 출력에서 열면 "< 라벨 출력")
        self.settings_return = self.home
        self.home.open_labels.connect(lambda: self.go(self.labels))
        self.home.open_settings.connect(lambda: self.open_settings(self.home))
        self.labels.back.connect(lambda: self.go(self.home))
        self.settings.back.connect(lambda: self.go(self.settings_return))
        self.labels.open_settings.connect(lambda: self.open_settings(self.labels))
        self.labels.data_changed.connect(self.refresh_home)

        # 파일 끌어다 놓기: 어느 화면, 어느 위치에 놓아도 라벨 출력 화면으로
        self.setAcceptDrops(True)
        QApplication.instance().installEventFilter(self)

        # 설정이 바뀌면 0.3초 뒤 한 번만 저장 + 미리보기 갱신 (연속 입력 대비)
        self.save_timer = QTimer(self, singleShot=True, interval=300)
        self.save_timer.timeout.connect(self.apply_settings)
        self.settings.changed.connect(self.save_timer.start)
        self.labels.settings_changed.connect(self.save_timer.start)

        # 프린터 연결 상태 확인
        self.status_task = None
        self.printer_ok = None
        self.status_timer = QTimer(self, interval=STATUS_INTERVAL_MS)
        self.status_timer.timeout.connect(self.check_printer)
        self.status_timer.start()
        self.check_printer()

        self.refresh_home()
        self.go(self.home)

    # ---------- 화면 ----------

    def go(self, page):
        self.stack.setCurrentWidget(page)
        if page is self.home:
            self.refresh_home()
        elif page is self.labels:
            self.labels.update_source_card()
            self.labels.update_preview()
            self.labels.load_if_needed()
        elif page is self.settings:
            self.settings.sync_from_settings()
            self.settings.update_preview()

    def open_settings(self, came_from):
        self.settings_return = came_from
        self.settings.header.set_back_text("라벨 출력" if came_from is self.labels else "처음으로")
        self.go(self.settings)

    def refresh_home(self):
        W, H = self.s.label_size_dots
        try:
            _, pm = self.labels.render_current()
        except ValueError:
            pm = None
        self.home.refresh(pm, W / H, self.labels.data_text())

    # ---------- 끌어다 놓기 ----------

    def eventFilter(self, obj, e):
        if e.type() in DRAG_EVENTS and isinstance(obj, QWidget) and obj.window() is self:
            pdfs, data = dropped_files(e.mimeData())
            if pdfs or data:
                e.acceptProposedAction()
                if e.type() == QEvent.Drop:
                    # 놓은 직후 처리 (드래그 이벤트 안에서 대화상자를 띄우지 않도록)
                    QTimer.singleShot(0, lambda: self.handle_files(pdfs, data))
                return True
        return super().eventFilter(obj, e)

    def handle_files(self, pdfs, data):
        if data:
            self.labels.auto_tried = self.s.default_sheet   # 끌어다 놓은 데이터가 기본 시트에 덮이지 않도록
        self.go(self.labels)
        if data:
            self.labels.set_source(data[0])
        if pdfs:
            if self.labels.busy():
                # 데이터를 다 불러온 뒤 PDF 추가 (시트 상품명으로 PDF 이름을 찾을 수 있게)
                self.labels.task.finished.connect(lambda: QTimer.singleShot(0, lambda: self.labels.add_pdfs(pdfs)))
            else:
                self.labels.add_pdfs(pdfs)

    # ---------- 설정 ----------

    def apply_settings(self):
        try:
            config.save_settings(self.s)
        except OSError as e:
            self.labels.flash(f"설정 저장 실패: {e}")
        if self.stack.currentWidget() is self.settings:
            self.settings.update_preview()
        self.labels.update_source_card()
        self.labels.update_preview()
        self.check_printer()

    # ---------- 프린터 상태 ----------

    def check_printer(self):
        if self.status_task is not None and self.status_task.isRunning():
            return
        s = copy.deepcopy(self.s)
        self.status_task = Task(lambda p, c: printer.check_connection(s), self)
        self.status_task.done.connect(self._show_status)
        self.status_task.start()

    def _show_status(self, result):
        if result is None:      # 출력 중이라 확인을 건너뜀
            return
        ok, title, detail = result
        if ok and self.printer_ok is False:
            # 프린터를 다시 연결함 → 다음 출력 때 정렬 테스트를 다시 물어봄
            self.s.tested_signature = ""
            self.save_timer.start()
        self.printer_ok = ok
        for pill in (self.home.status, self.labels.header.status, self.settings.header.status):
            pill.set_status(ok, title, detail)

    def closeEvent(self, e):
        self.save_timer.stop()
        self.status_timer.stop()
        try:
            config.save_settings(self.s)
        except OSError:
            pass
        QApplication.instance().removeEventFilter(self)
        tasks = [self.labels.task, self.status_task, *self.settings.tasks]
        for task in tasks:
            if task is not None and task.isRunning():
                task.cancel()
                task.wait(5000)
        super().closeEvent(e)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationDisplayName(APP_TITLE)
    style.apply_theme(app)
    app.setWindowIcon(QIcon(config.resource_path("assets", "icon.png")))
    w = MainWindow()
    w.show()
    sys.exit(app.exec())
