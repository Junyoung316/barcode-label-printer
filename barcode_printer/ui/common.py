import traceback

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QImage, QPixmap


class Task(QThread):
    """fn(progress, cancelled) 를 백그라운드에서 실행.

    progress(n, total, 메시지), cancelled() → bool
    """

    progress = Signal(int, int, str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self.fn = fn
        self._cancel = False

    def cancel(self):
        self._cancel = True

    def run(self):
        try:
            result = self.fn(lambda n, total, msg="": self.progress.emit(n, total, msg),
                             lambda: self._cancel)
        except Exception as e:  # noqa: BLE001 — UI 에 메시지로 보여줌
            traceback.print_exc()
            self.failed.emit(str(e) or e.__class__.__name__)
        else:
            self.done.emit(result)


def pil_to_pixmap(img):
    img = img.convert("L")
    w, h = img.size
    qimg = QImage(img.tobytes(), w, h, w, QImage.Format_Grayscale8).copy()
    return QPixmap.fromImage(qimg)


def printed_look(img, threshold):
    # 프린터는 흑백 2단계로만 찍으므로 미리보기도 같은 기준으로 변환
    return img.convert("L").point(lambda p: 255 if p > threshold else 0)
