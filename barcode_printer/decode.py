"""라벨 이미지에서 Code128 바코드 읽기 (외부 라이브러리 없이).

바코드가 있을 만한 여러 가로줄을 훑어 막대/공백 폭을 재고, Code128 패턴과 체크섬이 맞는 첫 결과를 돌려준다.
"""

from .barcode import CODE128_PATTERNS

PATTERNS = {p: v for v, p in enumerate(CODE128_PATTERNS)}
STOP_PATTERN = CODE128_PATTERNS[106]
START_A, START_B, START_C = 103, 104, 105
CODE_A, CODE_B, CODE_C = 101, 100, 99
SHIFT = 98


def _runs(row):
    """0/1 목록 → 첫 막대부터 마지막 막대까지의 연속 폭."""
    try:
        first = row.index(1)
        last = len(row) - 1 - row[::-1].index(1)
    except ValueError:
        return []
    runs, prev, n = [], 1, 0
    for v in row[first:last + 1]:
        if v == prev:
            n += 1
        else:
            runs.append(n)
            prev, n = v, 1
    runs.append(n)
    return runs


def _symbol(widths, modules):
    """막대/공백 폭 묶음을 모듈 수(정수)로 바꿔 패턴 문자열로."""
    total = sum(widths)
    if total <= 0:
        return None
    scaled = [w * modules / total for w in widths]
    digits = [max(1, min(4, round(x))) for x in scaled]
    # 반올림 합이 안 맞으면 오차가 가장 큰 칸을 보정
    diff = modules - sum(digits)
    while diff:
        step = 1 if diff > 0 else -1
        order = sorted(range(len(digits)), key=lambda i: (scaled[i] - digits[i]) * step, reverse=True)
        for i in order:
            if 1 <= digits[i] + step <= 4:
                digits[i] += step
                break
        else:
            return None
        diff -= step
    return "".join(map(str, digits))


def _decode_values(values):
    """심볼 값 목록(시작~체크섬) → 문자열. 체크섬이 틀리면 None."""
    if len(values) < 3 or values[0] not in (START_A, START_B, START_C):
        return None
    *body, check = values
    if (body[0] + sum(v * i for i, v in enumerate(body[1:], 1))) % 103 != check:
        return None
    mode = {START_A: "A", START_B: "B", START_C: "C"}[body[0]]
    out, shift = [], False
    for v in body[1:]:
        cur = ("B" if mode == "A" else "A") if shift else mode
        shift = False
        if cur == "C":
            if v < 100:
                out.append(f"{v:02d}")
            elif v == CODE_B:
                mode = "B"
            elif v == CODE_A:
                mode = "A"
            continue
        if v == SHIFT:
            shift = True
        elif v == CODE_C:
            mode = "C"
        elif v == CODE_B:
            mode = "B"
        elif v == CODE_A:
            mode = "A"
        elif v < 96:
            if cur == "B":
                out.append(chr(v + 32))
            else:
                out.append(chr(v + 32) if v < 64 else chr(v - 64))
        # 96~ 의 FNC 문자는 무시
    return "".join(out)


def _decode_runs(runs):
    if len(runs) < 6 * 3 + 7 or (len(runs) - 7) % 6:
        return None
    n = (len(runs) - 7) // 6
    values = []
    for i in range(n):
        pattern = _symbol(runs[i * 6:i * 6 + 6], 11)
        if pattern not in PATTERNS:
            return None
        values.append(PATTERNS[pattern])
    if _symbol(runs[-7:], 13) != STOP_PATTERN:
        return None
    return _decode_values(values)


def decode_code128(img):
    """PIL 이미지에서 Code128 값을 찾아 반환. 못 찾으면 None. 해상도가 높을수록 정확."""
    gray = img.convert("L")
    w, h = gray.size
    px = gray.load()
    seen = set()
    # 가운데부터 위아래로 번갈아 가며 훑음 (바코드는 보통 라벨 가운데)
    for k in range(40):
        frac = 0.5 + (k // 2 + 1) * 0.02 * (1 if k % 2 else -1) if k else 0.5
        y = int(h * frac)
        if not 0 <= y < h or y in seen:
            continue
        seen.add(y)
        row = [1 if px[x, y] < 128 else 0 for x in range(w)]
        result = _decode_runs(_runs(row))
        if result:
            return result
        # 줄 양끝에 글자 조각이 걸린 경우: 가장 긴 공백 기준으로 잘라서 다시 시도
        runs = _runs(row)
        for cut in range(1, 4):
            if len(runs) > 2 * cut + 20:
                result = _decode_runs(runs[2 * cut:]) or _decode_runs(runs[:-2 * cut]) \
                    or _decode_runs(runs[2 * cut:-2 * cut])
                if result:
                    return result
    return None
