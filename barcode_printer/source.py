"""구글 시트 / 엑셀 / CSV 에서 (상품명, 바코드) 목록 읽기."""

import csv
import io
import re
import ssl
import urllib.error
import urllib.request


def _ssl_context():
    # PyInstaller 로 묶인 macOS 앱은 시스템 인증서를 못 찾는 경우가 있어 certifi 사용
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


def _read_google_sheet(url):
    m = re.search(r"/d/([\w-]+)", url)
    if not m:
        raise ValueError("구글 시트 URL 에서 시트 ID 를 찾을 수 없습니다.")
    gid = re.search(r"gid=(\d+)", url)
    export = (f"https://docs.google.com/spreadsheets/d/{m.group(1)}/export"
              f"?format=csv&gid={gid.group(1) if gid else 0}")
    try:
        with urllib.request.urlopen(export, timeout=30, context=_ssl_context()) as res:
            body = res.read()
            ctype = res.headers.get("Content-Type", "")
    except urllib.error.HTTPError as e:
        raise ValueError(f"구글 시트를 읽지 못했습니다 (HTTP {e.code}). "
                         "공유 설정이 '링크가 있는 모든 사용자 - 뷰어' 인지 확인하세요.") from e
    except urllib.error.URLError as e:
        raise ValueError(f"구글 시트에 연결하지 못했습니다: {e.reason}") from e
    if "text/html" in ctype:
        raise ValueError("구글 시트가 공개되어 있지 않습니다. "
                         "공유 설정을 '링크가 있는 모든 사용자 - 뷰어' 로 바꾸세요.")
    return list(csv.reader(io.StringIO(body.decode("utf-8-sig"))))


def read_table(source):
    source = source.strip()
    if not source:
        raise ValueError("구글 시트 URL 이나 엑셀/CSV 파일을 지정하세요.")
    if source.startswith("http"):
        return _read_google_sheet(source)
    if source.lower().endswith(".csv"):
        with open(source, encoding="utf-8-sig", newline="") as f:
            return list(csv.reader(f))
    if source.lower().endswith((".xlsx", ".xlsm")):
        import openpyxl
        wb = openpyxl.load_workbook(source, read_only=True, data_only=True)
        try:
            ws = wb.worksheets[0]
            return [["" if v is None else str(v) for v in row] for row in ws.iter_rows(values_only=True)]
        finally:
            wb.close()
    raise ValueError("지원하는 형식: 구글 시트 URL, .xlsx, .csv")


def _cell(v):
    v = v.strip()
    # 엑셀에서 숫자로 저장된 바코드가 "8801234567890.0" 처럼 읽히는 경우
    return v[:-2] if re.fullmatch(r"\d+\.0", v) else v


def fetch_rows(source, name_column, barcode_column):
    """[(상품명, 바코드)]. 바코드가 비었거나 중복된 행은 건너뜀."""
    table = read_table(source)
    if not table:
        raise ValueError("데이터가 비어 있습니다.")
    header = [h.strip() for h in table[0]]
    for col in (name_column, barcode_column):
        if col not in header:
            raise ValueError(f"'{col}' 열이 없습니다. (현재 열: {', '.join(h for h in header if h)})\n"
                             "설정 탭에서 열 이름을 바꿀 수 있습니다.")
    ni, bi = header.index(name_column), header.index(barcode_column)

    rows, seen = [], set()
    for r in table[1:]:
        name = _cell(r[ni]) if ni < len(r) else ""
        code = _cell(r[bi]) if bi < len(r) else ""
        if not code or code in seen:
            continue
        seen.add(code)
        rows.append((name, code))
    return rows
