"""Code128 인코딩, 라벨 배치, 래스터/SVG/PDF 렌더링.

배치는 프린터 dot 단위(203dpi = 8 dot/mm)로 계산한다. 바코드 모듈 폭이 정수 dot 이라
출력할 때 크기 변환이 없고 막대 폭이 항상 일정하다.
"""

import os
import re
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw

from .fonts import load_font

# Code128 심볼 패턴 (막대/공백 폭, 값 0~106). 106 = STOP
CODE128_PATTERNS = [
    "212222", "222122", "222221", "121223", "121322", "131222", "122213", "122312",
    "132212", "221213", "221312", "231212", "112232", "122132", "122231", "113222",
    "123122", "123221", "223211", "221132", "221231", "213212", "223112", "312131",
    "311222", "321122", "321221", "312212", "322112", "322211", "212123", "212321",
    "232121", "111323", "131123", "131321", "112313", "132113", "132311", "211313",
    "231113", "231311", "112133", "112331", "132131", "113123", "113321", "133121",
    "313121", "211331", "231131", "213113", "213311", "213131", "311123", "311321",
    "331121", "312113", "312311", "332111", "314111", "221411", "431111", "111224",
    "111422", "121124", "121421", "141122", "141221", "112214", "112412", "122114",
    "122411", "142112", "142211", "241211", "221114", "413111", "241112", "134111",
    "111242", "121142", "121241", "114212", "124112", "124211", "411212", "421112",
    "421211", "212141", "214121", "412121", "111143", "111341", "131141", "114113",
    "114311", "411113", "411311", "113141", "114131", "311141", "411131", "211412",
    "211214", "211232", "2331112",
]
CODE_C, CODE_B = 99, 100
START_B, START_C, STOP = 104, 105, 106


def code128_values(data):
    # 숫자가 4개 이상 연속되면 Code C(2자리씩), 나머지는 Code B 로 인코딩해 바코드 폭을 줄임
    # 숫자 개수가 홀수면 첫 자리는 Code B 로 넣고 나머지를 Code C 로
    if not data:
        raise ValueError("바코드 값이 비어 있습니다.")

    def digit_run(i):
        n = 0
        while i + n < len(data) and data[i + n].isdigit():
            n += 1
        return n

    values, mode, i = [], None, 0
    while i < len(data):
        run = digit_run(i)
        if run % 2 == 0 and (run >= 4 or (run >= 2 and mode is None and run == len(data))):
            if mode != "C":
                values.append(START_C if mode is None else CODE_C)
                mode = "C"
            for j in range(i, i + run, 2):
                values.append(int(data[j:j + 2]))
            i += run
        else:
            if mode != "B":
                values.append(START_B if mode is None else CODE_B)
                mode = "B"
            code = ord(data[i]) - 32
            if not 0 <= code <= 95:
                raise ValueError(f"Code128 로 표현할 수 없는 문자: {data[i]!r}")
            values.append(code)
            i += 1

    checksum = (values[0] + sum(v * n for n, v in enumerate(values[1:], 1))) % 103
    return values + [checksum, STOP]


def code128_modules(data):
    # 1 = 막대, 0 = 공백 (모듈 단위)
    modules = []
    for v in code128_values(data):
        for k, w in enumerate(CODE128_PATTERNS[v]):
            modules += [1 - k % 2] * int(w)
    return modules


def _wrap_words(draw, text, font, max_w, max_lines):
    lines, line = [], ""
    for word in text.split():
        test = f"{line} {word}".strip()
        if draw.textlength(test, font=font) <= max_w:
            line = test
        elif line:
            lines.append(line)
            line = word
        else:
            return None
    lines.append(line)
    return lines if len(lines) <= max_lines else None


def _fit_line(draw, text, font_name, start_mm, max_w, s):
    # 한 줄이 폭에 들어갈 때까지 글자 크기를 줄임
    font = None
    for size in range(max(s.mm(start_mm), 6), 5, -1):
        font = load_font(font_name, size)
        if draw.textlength(text, font=font) <= max_w:
            break
    return font


def _fit_title(draw, text, max_w, s):
    """[(줄, 글꼴), ...]
    "/" 가 있으면: 첫 줄 "/" 앞(상품명 글꼴), 둘째 줄 "/" 뒤(부제목 글꼴). 각 줄이 들어갈 때까지 따로 글자 크기를 줄임
    "/" 가 없으면: 한 줄 우선 → 단어 단위 줄바꿈 → 그래도 안 되면 글자 크기를 줄여가며 맞춤"""
    name, sep, option = (t.strip() for t in text.partition("/"))
    if sep and name and option and s.title_max_lines >= 2:
        return [(name, _fit_line(draw, name, s.title_font, s.title_font_mm, max_w, s)),
                (option, _fit_line(draw, option, s.subtitle_font, s.subtitle_font_mm, max_w, s))]
    start, smallest = max(s.mm(s.title_font_mm), 6), 6
    font = None
    for size in range(start, smallest - 1, -1):
        font = load_font(s.title_font, size)
        if draw.textlength(text, font=font) <= max_w:
            return [(text, font)]
        lines = _wrap_words(draw, text, font, max_w, s.title_max_lines)
        if lines:
            return [(line, font) for line in lines]
    return [(text, font)]


def layout_label(title, code, s):
    """상품명 / 바코드 막대 / 바코드 번호의 위치 (dot 단위). PNG·PDF·SVG·출력이 같은 배치 사용."""
    W, H = s.label_size_dots
    margin = s.mm(s.margin_mm)
    gap = s.mm(s.barcode_gap_mm)
    content_w = W - margin * 2
    draw = ImageDraw.Draw(Image.new("L", (1, 1)))

    title_lines, title_bottom = [], margin   # [(줄, y, 글꼴), ...]
    if title.strip():
        for line, font in _fit_title(draw, title.strip(), content_w, s):
            title_lines.append((line, title_bottom, font))
            title_bottom += round(font.size * s.line_spacing)

    num_font = load_font(s.number_font, s.mm(s.number_font_mm))
    num_y = H - margin
    num_top = num_y + num_font.getbbox(code, anchor="md")[1]

    modules = code128_modules(code)
    target_w = min(s.mm(s.barcode_width_mm) or content_w, content_w)
    module_w = target_w // len(modules)
    if module_w < 1:
        raise ValueError(f"바코드가 너무 깁니다. 라벨 폭 {content_w} dot 에 {len(modules)} 모듈이 들어가지 않습니다.")
    bar_x = (W - module_w * len(modules)) // 2
    bars, i = [], 0
    while i < len(modules):
        if modules[i]:
            j = i
            while j < len(modules) and modules[j]:
                j += 1
            bars.append((bar_x + i * module_w, (j - i) * module_w))
            i = j
        else:
            i += 1

    bar_top, bar_bottom = title_bottom + gap, num_top - gap
    if bar_bottom - bar_top < s.dots_per_mm * 3:
        raise ValueError("바코드 높이가 3mm 보다 작습니다. 글자 크기나 여백을 줄이세요.")

    return {
        "size": (W, H), "code": code, "module_w": module_w,
        "title_lines": title_lines,
        "num_font": num_font, "num_y": num_y,
        "bars": bars, "bar_top": bar_top, "bar_bottom": bar_bottom,
    }


def render_label(layout):
    """그레이스케일(L) 이미지, 프린터 dot 해상도."""
    W, H = layout["size"]
    img = Image.new("L", (W, H), 255)
    draw = ImageDraw.Draw(img)
    for line, y, font in layout["title_lines"]:
        draw.text((W / 2, y), line, font=font, fill=0, anchor="mt")
    draw.text((W / 2, layout["num_y"]), layout["code"], font=layout["num_font"], fill=0, anchor="md")
    for x, w in layout["bars"]:
        draw.rectangle([x, layout["bar_top"], x + w - 1, layout["bar_bottom"] - 1], fill=0)
    return img


def make_label(title, code, s):
    return render_label(layout_label(title, code, s))


FONT_WEIGHTS = {"UltraLight": 100, "Thin": 200, "Light": 300, "Regular": 400, "Medium": 500,
                "SemiBold": 600, "Bold": 700, "ExtraBold": 800, "Heavy": 900}


def _svg_text_attrs(font):
    # 일러스트레이터는 PostScript 이름(AppleSDGothicNeo-Bold), 브라우저는 family + weight 로 글꼴을 찾음
    family, style = font.getname()
    ps_name = f"{family.replace(' ', '')}-{style}"
    return (f'font-family="{ps_name}, \'{family}\', sans-serif" '
            f'font-weight="{FONT_WEIGHTS.get(style, 400)}" font-size="{font.size}" text-anchor="middle"')


def make_svg(layout, s):
    """벡터. 상품명(title) / 바코드 막대(bars) / 바코드 번호(number) 그룹이 분리돼 일러스트에서 따로 편집 가능."""
    W, H = layout["size"]
    nf = layout["num_font"]
    bar_h = layout["bar_bottom"] - layout["bar_top"]
    title_group = ""
    if layout["title_lines"]:
        lines = "\n".join(f'    <text x="{W / 2}" y="{y + f.getmetrics()[0]}" {_svg_text_attrs(f)}>{escape(line)}</text>'
                          for line, y, f in layout["title_lines"])
        title_group = f'  <g id="title" fill="#000">\n{lines}\n  </g>\n'
    bars = "\n".join(f'    <rect x="{x}" y="{layout["bar_top"]}" width="{w}" height="{bar_h}"/>'
                     for x, w in layout["bars"])
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="{s.label_w_mm}mm" height="{s.label_h_mm}mm" viewBox="0 0 {W} {H}">
  <rect id="background" width="{W}" height="{H}" fill="#fff"/>
{title_group}  <g id="bars" fill="#000">
{bars}
  </g>
  <g id="number" fill="#000" {_svg_text_attrs(nf)}>
    <text x="{W / 2}" y="{layout["num_y"] - nf.getmetrics()[1]}">{escape(layout["code"])}</text>
  </g>
</svg>
"""


def pdf_resolution(s):
    # PDF 페이지가 정확히 라벨 크기(mm)가 되도록
    return s.dots_per_mm * 25.4


def safe_filename(text):
    # 파일명에 못 쓰는 문자는 "_" 로 ("샘플 텀블러 / 화이트 350ml" → "샘플 텀블러_화이트 350ml")
    return re.sub(r'\s*[\\/:*?"<>|\x00-\x1f]+\s*', "_", text).strip("_ .")


def label_name(title, code, used):
    name = safe_filename(title) or safe_filename(code)
    if name in used:
        name = f"{name}_{safe_filename(code)}"
    used.add(name)
    return name


MERGED_PDF = "all_barcodes.pdf"


def export_plan(rows, formats, merged):
    """저장될 파일 수와 폴더별 요약. rows: [(상품명, 바코드, PDF이미지 또는 None)]"""
    pdf_rows = sum(1 for r in rows if len(r) > 2 and r[2] is not None)
    lines, total = [], 0
    for fmt in formats:
        n = len(rows) - (pdf_rows if fmt == "svg" else 0)
        total += n
        extra = " + all_barcodes.pdf" if fmt == "pdf" and merged and rows else ""
        lines.append(f"{fmt}/  {n}개 (상품명.{fmt}){extra}")
    if merged and "pdf" in formats and rows:
        total += 1
    if "svg" in formats and pdf_rows:
        lines.append(f"※ PDF로 추가한 {pdf_rows}개는 SVG로 만들 수 없어 svg/ 에서 빠집니다")
    return total, lines


def export_labels(rows, s, out_dir, progress=None, cancelled=None, formats=None, merged=None):
    """rows: [(상품명, 바코드)] 또는 [(상품명, 바코드, 이미지)].

    이미지가 있으면(PDF 로 추가한 라벨) 새로 그리지 않고 그 이미지를 저장하고, SVG 는 건너뜀.
    형식별 하위 폴더(pdf/, svg/, png/)에 저장. 저장한 라벨 수 반환.
    """
    formats = list(s.formats if formats is None else formats)
    merged = s.merged_pdf if merged is None else merged
    if not formats:
        raise ValueError("저장할 형식을 하나 이상 고르세요.")
    dirs = {fmt: os.path.join(out_dir, fmt) for fmt in formats}
    for d in dirs.values():
        os.makedirs(d, exist_ok=True)
    res = pdf_resolution(s)
    images, used = [], set()
    for n, row in enumerate(rows, 1):
        if cancelled and cancelled():
            break
        title, code = row[0], row[1]
        given = row[2] if len(row) > 2 else None
        layout = None if given is not None else layout_label(title, code, s)
        img = given if given is not None else render_label(layout)
        name = label_name(title, code, used)
        for fmt, d in dirs.items():
            path = os.path.join(d, f"{name}.{fmt}")
            if fmt == "pdf":
                img.save(path, resolution=res)
            elif fmt == "png":
                img.save(path, dpi=(res, res))
            elif fmt == "svg" and layout is not None:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(make_svg(layout, s))
        images.append(img)
        if progress:
            progress(n, len(rows), f"{code}  {title}")
    if images and merged and "pdf" in dirs:
        images[0].save(os.path.join(dirs["pdf"], MERGED_PDF), save_all=True,
                       append_images=images[1:], resolution=res)
    return len(images)
