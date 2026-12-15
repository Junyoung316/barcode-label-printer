"""설정 값과 저장/불러오기.

설정 파일 위치
  - Windows: %APPDATA%/BarcodePrinter/settings.json
  - macOS:   ~/Library/Application Support/BarcodePrinter/settings.json
"""

import json
import os
import sys
from dataclasses import asdict, dataclass, field, fields

from . import APP_NAME


def resource_path(*parts):
    # PyInstaller 로 묶었을 때는 임시 압축해제 폴더(sys._MEIPASS), 아니면 프로젝트 루트 기준
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(base, *parts)


def config_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, APP_NAME)


def default_output_dir():
    return os.path.join(os.path.expanduser("~"), "Documents", "바코드")


@dataclass
class Settings:
    # ----- 데이터 -----
    default_sheet: str = ""             # 기본 구글 시트 URL (라벨 출력 화면에서 기본으로 불러옴)
    auto_load: bool = True              # 라벨 출력 화면을 열 때 기본 시트를 자동으로 불러오기
    source: str = ""                    # 지금 불러온 구글 시트 URL 또는 .xlsx/.csv 경로
    name_column: str = "상품명"
    barcode_column: str = "바코드"

    # ----- 라벨 모양 (mm 단위, 프린터 dot 으로 변환해 그림) -----
    label_w_mm: float = 70.0
    label_h_mm: float = 40.0
    dpi: int = 203                      # 203 또는 300
    title_font: str = "NanumSquare ExtraBold"   # "글꼴이름 굵기" 또는 폰트 파일 경로
    number_font: str = "NanumSquare Regular"
    title_font_mm: float = 3.0          # 상품명 글자 크기 (최대값, 넘치면 자동 축소)
    number_font_mm: float = 2.6
    subtitle_font: str = "NanumSquare ExtraBold"  # "/" 뒤 둘째 줄(옵션) 글꼴
    subtitle_font_mm: float = 3.0       # "/" 뒤 둘째 줄 글자 크기 (최대값, 넘치면 자동 축소)
    margin_mm: float = 3.0
    barcode_gap_mm: float = 1.2         # 바코드와 위아래 글자 사이
    barcode_width_mm: float = 65.0      # 0 이면 여백 안에서 최대
    line_spacing: float = 1.25
    title_max_lines: int = 2

    # ----- 파일 저장 (저장 대화상자에서 고른 값을 기억) -----
    output_dir: str = field(default_factory=default_output_dir)
    formats: list = field(default_factory=lambda: ["pdf", "svg"])
    merged_pdf: bool = True             # 전체 라벨 합본 PDF (all_barcodes.pdf)

    # ----- 프린터 -----
    connection: str = "system" if sys.platform == "win32" else "usb"   # "usb" | "system"
    vendor_id: str = "2d84"
    product_id: str = "b028"
    system_printer: str = ""
    gap_mm: float = 3.0
    direction: int = 1
    threshold: int = 160                # 막대가 흐리면 올리고, 번지면 낮춤
    offset_x_mm: float = 0.0            # + 오른쪽
    offset_y_mm: float = 0.0            # + 아래

    # ----- 출력 전 정렬 테스트 -----
    ask_test: bool = True               # 출력 버튼을 누르면 정렬 테스트 라벨을 먼저 뽑을지 묻기
    ask_test_only_changed: bool = True  # 프린터를 다시 연결했거나 라벨 크기를 바꿨을 때만 묻기
    tested_signature: str = ""          # 마지막으로 정렬을 확인한 프린터/라벨 조합

    def printer_signature(self):
        target = f"{self.vendor_id}:{self.product_id}" if self.connection == "usb" else self.system_printer
        return f"{self.connection}|{target}|{self.label_w_mm:g}x{self.label_h_mm:g}|{self.dpi}"

    def should_ask_test(self):
        if not self.ask_test:
            return False
        return not self.ask_test_only_changed or self.tested_signature != self.printer_signature()

    @property
    def dots_per_mm(self):
        # TSPL 기준: 203dpi = 8 dot/mm, 300dpi = 12 dot/mm
        return 8 if self.dpi < 250 else 12

    @property
    def label_size_dots(self):
        d = self.dots_per_mm
        return round(self.label_w_mm * d), round(self.label_h_mm * d)

    def mm(self, value):
        return round(value * self.dots_per_mm)


def display_path(path):
    """화면에 보여 줄 경로: 홈 폴더는 ~ 로 줄임 (사용자 이름이 그대로 보이지 않게)."""
    home = os.path.expanduser("~")
    return "~" + path[len(home):] if path.startswith(home + os.sep) else path


def settings_path():
    return os.path.join(config_dir(), "settings.json")


def load_settings():
    s = Settings()
    try:
        with open(settings_path(), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return s
    known = {f.name for f in fields(Settings)}
    for k, v in data.items():
        if k in known:
            setattr(s, k, v)
    # 예전 설정: 부제목 글꼴·크기는 상품명 것을 그대로 이어받음 (지금 라벨 모양 유지)
    if "subtitle_font" not in data:
        s.subtitle_font = s.title_font
    if "subtitle_font_mm" not in data:
        s.subtitle_font_mm = s.title_font_mm
    # 예전 설정: 불러온 구글 시트를 기본 시트로 이어받음
    if "default_sheet" not in data and s.source.startswith("http"):
        s.default_sheet = s.source
    return s


def save_settings(s):
    os.makedirs(config_dir(), exist_ok=True)
    tmp = settings_path() + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(asdict(s), f, ensure_ascii=False, indent=2)
    os.replace(tmp, settings_path())
