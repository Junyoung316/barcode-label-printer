"""TSPL 라벨 프린터 출력.

연결 방식
  - usb:    pyusb + libusb 로 프린터에 직접 전송 (macOS 권장. Windows 는 Zadig 로 WinUSB 드라이버 필요)
  - system: OS 에 등록된 프린터로 RAW 전송 (Windows 권장: 제조사 드라이버 설치 후 프린터 이름 선택,
            macOS 는 CUPS 의 `lp -o raw`)
"""

import subprocess
import sys
import threading
import time

from PIL import Image


# ---------- TSPL 명령 ----------

def header_cmd(s):
    return (f"SIZE {s.label_w_mm:g} mm,{s.label_h_mm:g} mm\n"
            f"GAP {s.gap_mm:g} mm,0\nDIRECTION {s.direction}\n").encode()


def image_to_cmd(img, s, qty=1):
    """라벨 크기 이미지 → BITMAP + PRINT 명령. 비트맵은 한 번만 보내고 PRINT qty 로 반복 출력."""
    W, H = s.label_size_dots
    if img.size != (W, H):
        img = img.resize((W, H), Image.BOX)
    img = img.convert("L").point(lambda p: 255 if p > s.threshold else 0, "1")
    # 정렬 보정 + 가로 dot 수를 8의 배수로 맞춤 (BITMAP 은 바이트 단위)
    width_bytes = (W + 7) // 8
    canvas = Image.new("1", (width_bytes * 8, H), 1)
    canvas.paste(img, (s.mm(s.offset_x_mm), s.mm(s.offset_y_mm)))
    return (b"CLS\n"
            + f"BITMAP 0,0,{width_bytes},{H},0,".encode()
            + canvas.tobytes()
            + b"\n"
            + f"PRINT {int(qty)}\n".encode())


def test_frame_cmd(s):
    # 라벨 가장자리에서 2mm 안쪽 테두리 + 가운데 십자선: 네 변 간격이 같으면 정렬 OK
    W, H = s.label_size_dots
    m = s.mm(2)
    dx, dy = s.mm(s.offset_x_mm), s.mm(s.offset_y_mm)
    return (b"CLS\n"
            + f"BOX {m + dx},{m + dy},{W - m + dx},{H - m + dy},2\n".encode()
            + f"BAR {W // 2 + dx},{m + dy},1,{H - 2 * m}\n".encode()
            + f"BAR {m + dx},{H // 2 + dy},{W - 2 * m},1\n".encode()
            + b"PRINT 1\n")


# ---------- 전송 ----------

class PrinterError(Exception):
    pass


def _usb_backend():
    try:
        import libusb_package
        return libusb_package.get_libusb1_backend()
    except ImportError:
        return None


def _parse_hex(v, what):
    try:
        return int(str(v).strip().lower().removeprefix("0x"), 16)
    except ValueError:
        raise PrinterError(f"{what} 값이 16진수가 아닙니다: {v!r}") from None


class UsbTransport:
    def __init__(self, s):
        import usb.core
        import usb.util
        self._usb = usb
        vid, pid = _parse_hex(s.vendor_id, "Vendor ID"), _parse_hex(s.product_id, "Product ID")
        try:
            dev = usb.core.find(idVendor=vid, idProduct=pid, backend=_usb_backend())
        except usb.core.NoBackendError:
            raise PrinterError("libusb 를 찾을 수 없습니다.") from None
        if dev is None:
            raise PrinterError(f"USB 프린터({vid:04x}:{pid:04x})를 찾을 수 없습니다. 연결과 전원을 확인하세요.")
        self.dev = dev
        try:
            if sys.platform != "win32":
                try:
                    if dev.is_kernel_driver_active(0):
                        dev.detach_kernel_driver(0)
                except (NotImplementedError, usb.core.USBError):
                    pass
            dev.set_configuration()
            cfg = dev.get_active_configuration()
            self.ep = usb.util.find_descriptor(
                cfg[(0, 0)],
                custom_match=lambda e: usb.util.endpoint_direction(e.bEndpointAddress) == usb.util.ENDPOINT_OUT,
            )
        except usb.core.USBError as e:
            hint = (" Windows 에서는 Zadig 로 WinUSB 드라이버를 설치하거나 '시스템 프린터' 연결을 사용하세요."
                    if sys.platform == "win32" else "")
            raise PrinterError(f"USB 프린터를 열 수 없습니다: {e}.{hint}") from None
        if self.ep is None:
            raise PrinterError("프린터의 출력 엔드포인트를 찾을 수 없습니다.")

    def write(self, data):
        try:
            self.ep.write(data, timeout=20000)
        except self._usb.core.USBError as e:
            raise PrinterError(f"USB 전송 오류: {e}") from None
        time.sleep(0.3)  # 프린터 버퍼가 넘치지 않도록

    def close(self):
        self._usb.util.dispose_resources(self.dev)


class SystemTransport:
    """OS 프린터 대기열로 RAW 전송. 모은 뒤 close() 때 한 작업으로 보냄."""

    def __init__(self, s):
        if not s.system_printer:
            raise PrinterError("설정 탭에서 프린터를 선택하세요.")
        self.name = s.system_printer
        self.buf = bytearray()

    def write(self, data):
        self.buf += data

    def close(self):
        if not self.buf:
            return
        if sys.platform == "win32":
            import win32print
            h = win32print.OpenPrinter(self.name)
            try:
                win32print.StartDocPrinter(h, 1, ("Barcode label", None, "RAW"))
                try:
                    win32print.StartPagePrinter(h)
                    win32print.WritePrinter(h, bytes(self.buf))
                    win32print.EndPagePrinter(h)
                finally:
                    win32print.EndDocPrinter(h)
            finally:
                win32print.ClosePrinter(h)
        else:
            r = subprocess.run(["lp", "-d", self.name, "-o", "raw"], input=bytes(self.buf),
                               capture_output=True)
            if r.returncode:
                raise PrinterError(f"lp 오류: {r.stderr.decode(errors='replace').strip()}")


def open_transport(s):
    return UsbTransport(s) if s.connection == "usb" else SystemTransport(s)


def list_system_printers():
    if sys.platform == "win32":
        import win32print
        flags = win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
        return [p[2] for p in win32print.EnumPrinters(flags)]
    try:
        out = subprocess.run(["lpstat", "-e"], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.TimeoutExpired):
        return []
    return [line.strip() for line in out.splitlines() if line.strip()]


def list_usb_devices():
    """[(vid, pid, 설명)] — 설정 탭에서 프린터 찾기용."""
    import usb.core
    import usb.util
    result = []
    try:
        devices = list(usb.core.find(find_all=True, backend=_usb_backend()))
    except usb.core.NoBackendError:
        raise PrinterError("libusb 를 찾을 수 없습니다.") from None
    for d in devices:
        desc = ""
        try:
            desc = " ".join(filter(None, [usb.util.get_string(d, d.iManufacturer) if d.iManufacturer else "",
                                          usb.util.get_string(d, d.iProduct) if d.iProduct else ""]))
        except (usb.core.USBError, ValueError, NotImplementedError):
            pass
        result.append((d.idVendor, d.idProduct, desc))
    return result


# ---------- 출력 작업 ----------

_lock = threading.Lock()  # 여러 탭에서 동시에 출력해도 순서대로 전송

def print_images(jobs, s, progress=None, cancelled=None):
    """jobs: [(이미지 또는 이미지를 만드는 함수, 장수)]. 보낸 라벨 종류 수 반환."""
    jobs = [(img, q) for img, q in jobs if q > 0]
    if not jobs:
        raise PrinterError("출력할 라벨이 없습니다. (수량 확인)")
    with _lock:
        return _print_images(jobs, s, progress, cancelled)


def _print_images(jobs, s, progress, cancelled):
    t = open_transport(s)
    sent = 0
    try:
        header = header_cmd(s)
        for n, (img, q) in enumerate(jobs, 1):
            if cancelled and cancelled():
                break
            if callable(img):
                img = img()
            t.write(header + image_to_cmd(img, s, q))
            sent += 1
            if progress:
                progress(n, len(jobs), f"{n}/{len(jobs)} 전송 ({q}장)")
    finally:
        t.close()
    return sent


def check_connection(s):
    """(연결됨?, 제목, 설명). 출력 중이면 None (USB 를 건드리지 않음)."""
    if _lock.locked():
        return None
    size = f"{s.label_w_mm:g}×{s.label_h_mm:g}mm"
    try:
        if s.connection == "usb":
            import usb.core
            vid, pid = _parse_hex(s.vendor_id, "Vendor ID"), _parse_hex(s.product_id, "Product ID")
            found = usb.core.find(idVendor=vid, idProduct=pid, backend=_usb_backend()) is not None
            return (True, "프린터 연결됨", f"USB · {size}") if found else (False, "프린터 없음", "USB 연결 확인")
        if not s.system_printer:
            return False, "프린터 선택 안 됨", "설정에서 선택"
        found = s.system_printer in list_system_printers()
        return (True, "프린터 준비됨", f"{s.system_printer} · {size}") if found else \
            (False, "프린터 없음", s.system_printer)
    except Exception:  # noqa: BLE001 — 상태 표시만 하므로 실패는 '확인 불가'로
        return False, "프린터 확인 불가", ""


def print_test_frame(s):
    with _lock:
        t = open_transport(s)
        try:
            t.write(header_cmd(s) + test_frame_cmd(s))
        finally:
            t.close()
