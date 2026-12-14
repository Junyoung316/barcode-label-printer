"""이미 만들어 둔 PDF 라벨을 프린터 해상도로 렌더링 (pypdfium2 — poppler 설치 불필요)."""

import pypdfium2 as pdfium
from PIL import Image

SS = 4  # 슈퍼샘플링 배수 (정수배여야 축소 후 막대 폭이 일정)



def render_page(path, index, size):
    """index: 0부터. size: (W, H) dot. 4배로 렌더링 후 4x4 평균(BOX)으로 축소."""
    W, H = size
    pdf = pdfium.PdfDocument(path)
    try:
        page = pdf[index]
        pw, ph = page.get_size()
        bitmap = page.render(scale=min(W * SS / pw, H * SS / ph), grayscale=True)
        img = bitmap.to_pil().convert("L")
        page.close()
    finally:
        pdf.close()
    if img.size != (W * SS, H * SS):
        img = img.resize((W * SS, H * SS), Image.LANCZOS)
    return img.resize((W, H), Image.BOX)




def _page_text(page):
    try:
        tp = page.get_textpage()
        text = tp.get_text_range()
        tp.close()
    except Exception:  # noqa: BLE001 — 글자 정보가 없는 PDF
        return []
    return [t.strip() for t in text.replace("\r", "").split("\n") if t.strip()]


def read_pages(path, size, lookup=None, cancelled=None):
    """PDF 각 페이지의 (상품명, 바코드, 라벨 크기 이미지) 목록.

    바코드: 이미지에서 직접 해독 (PDF 글자 정보는 글꼴에 따라 틀릴 수 있어서).
    상품명: PDF 글자 → lookup(바코드) (불러온 시트에서 찾기) → 파일 이름 순.
    """
    import os

    from .decode import decode_code128

    W, H = size
    stem = os.path.splitext(os.path.basename(path))[0]
    doc = pdfium.PdfDocument(path)
    pages = []
    try:
        for i in range(len(doc)):
            if cancelled and cancelled():
                break
            page = doc[i]
            pw, ph = page.get_size()
            hi = page.render(scale=2400 / pw, grayscale=True).to_pil().convert("L")
            lines = _page_text(page)
            page.close()
            code = decode_code128(hi) or ""
            name_lines = [t for t in lines if t != code and not (code and t.replace(" ", "") == code)]
            name = " / ".join(name_lines) if name_lines else ((lookup(code) if lookup and code else "") or stem)
            img = hi.resize((W * SS, H * SS), Image.LANCZOS).resize((W, H), Image.BOX)
            pages.append((name, code, img))
    finally:
        doc.close()
    return pages
