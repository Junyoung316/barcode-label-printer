"""시스템에 설치된 글꼴을 "글꼴이름 굵기" 로 찾기. 못 찾으면 내장 나눔고딕 사용."""

import os
import re
import sys

from PIL import ImageFont

from .config import resource_path

if sys.platform == "win32":
    FONT_DIRS = [
        os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "Windows", "Fonts"),
        os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts"),
    ]
elif sys.platform == "darwin":
    FONT_DIRS = [
        "~/Library/Fonts",
        "/Library/Fonts",
        "~/Library/Application Support/kr.co.sandoll.SandollCloud",  # 산돌구름
        "/System/Library/Fonts",
    ]
else:
    FONT_DIRS = ["~/.local/share/fonts", "~/.fonts", "/usr/share/fonts", "/usr/local/share/fonts"]

BUNDLED = {
    "regular": resource_path("assets", "fonts", "NanumGothic-Regular.ttf"),
    "bold": resource_path("assets", "fonts", "NanumGothic-ExtraBold.ttf"),
}
BOLD_WORDS = ("bold", "heavy", "black", "extrabold", "semibold")


def font_key(name):
    return re.sub(r"[\s_-]+", "", name).lower()


def iter_fonts():
    # ("글꼴이름 굵기", 경로, index). .ttc 는 안에 든 글꼴 모두
    seen = set()
    for d in FONT_DIRS:
        for root, _, files in os.walk(os.path.expanduser(d)):
            for f in sorted(files):
                if not f.lower().endswith((".ttf", ".otf", ".ttc")):
                    continue
                path = os.path.join(root, f)
                for index in range(64):
                    try:
                        family, style = ImageFont.truetype(path, 10, index=index).getname()
                    except OSError:
                        break
                    name = f"{family} {style}"
                    if name not in seen:
                        seen.add(name)
                        yield name, path, index
                    if not f.lower().endswith(".ttc"):
                        break


_cache = {}
_index = None


def _font_index():
    global _index
    if _index is None:
        _index = {font_key(n): (p, i) for n, p, i in iter_fonts()}
    return _index


def find_font(name):
    """(경로, index, 내장글꼴_대체여부)."""
    if name in _cache:
        return _cache[name]
    path = os.path.expanduser(name)
    if os.path.isfile(path):
        result = (path, 0, False)
    else:
        index, key = _font_index(), font_key(name)
        hit = index.get(key) or index.get(key + "regular") or index.get(key + "r")
        if hit:
            result = (*hit, False)
        else:
            bold = any(w in key for w in BOLD_WORDS)
            result = (BUNDLED["bold" if bold else "regular"], 0, True)
    _cache[name] = result
    return result


def missing_fonts(*names):
    return [n for n in names if find_font(n)[2]]


def load_font(name, size):
    path, index, _ = find_font(name)
    return ImageFont.truetype(path, max(1, int(size)), index=index)



def font_entries():
    """[(\"글꼴이름 굵기\", family, style)] — 설정 화면 목록에서 글꼴 모양 미리보기용."""
    out = []
    for n, path, index in iter_fonts():
        if n.startswith("."):
            continue
        try:
            family, style = ImageFont.truetype(path, 10, index=index).getname()
        except OSError:
            continue
        out.append((n, family, style))
    return sorted(out, key=lambda e: e[0].lower())
