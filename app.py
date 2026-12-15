"""바코드 라벨 프린터 실행: python app.py

python app.py --selftest  → 창을 띄우지 않고 내장 라이브러리(글꼴, libusb, pdfium)를 점검 (CI 빌드 확인용)
                            결과는 현재 폴더의 selftest.log 에 기록, 실패하면 종료 코드 1
"""

import sys


def selftest():
    import os
    import tempfile

    from barcode_printer import barcode, pdf, printer
    from barcode_printer.config import Settings

    s = Settings(title_font="없는글꼴 Bold", subtitle_font="없는글꼴 Bold", number_font="없는글꼴 Regular")  # 내장 글꼴 강제 사용
    img = barcode.make_label("테스트 상품 / 옵션", "S0038159167729", s)
    assert img.size == s.label_size_dots, img.size
    printer.image_to_cmd(img, s, 1)
    printer.list_usb_devices()  # libusb 로드 확인 (장치가 없어도 목록은 비어서 정상)
    with tempfile.TemporaryDirectory() as d:
        assert barcode.export_labels([("테스트", "ABC-123")], s, d) == 1
        page = pdf.render_page(os.path.join(d, "pdf", "테스트.pdf"), 0, s.label_size_dots)
        assert page.size == s.label_size_dots


def run_selftest():
    # 창 모드 exe 는 콘솔(stdout)이 없으므로 결과를 파일로 남김
    import traceback
    try:
        selftest()
        msg, code = "selftest OK\n", 0
    except Exception:  # noqa: BLE001
        msg, code = traceback.format_exc(), 1
    with open("selftest.log", "w", encoding="utf-8") as f:
        f.write(msg)
    if sys.stdout:
        sys.stdout.write(msg)
    sys.exit(code)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        run_selftest()
    else:
        from barcode_printer.ui.main_window import main
        main()
