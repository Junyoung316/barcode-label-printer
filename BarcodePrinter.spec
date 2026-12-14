# PyInstaller 빌드 설정
#   Windows: dist/BarcodePrinter.exe (파일 하나)
#   macOS:   dist/BarcodePrinter.app
# 실행: pyinstaller BarcodePrinter.spec --noconfirm

import sys

from PyInstaller.utils.hooks import collect_data_files, collect_dynamic_libs

APP = "BarcodePrinter"
IS_WIN = sys.platform == "win32"
IS_MAC = sys.platform == "darwin"

datas = [("assets/fonts", "assets/fonts"), ("assets/icon.png", "assets"), ("assets/check.svg", "assets"), ("assets/chevron.svg", "assets")]
datas += collect_data_files("certifi")
binaries = collect_dynamic_libs("libusb_package")
binaries += collect_dynamic_libs("pypdfium2_raw")
datas += collect_data_files("pypdfium2_raw") + collect_data_files("pypdfium2")
hiddenimports = ["usb.backend.libusb1"]
if IS_WIN:
    hiddenimports += ["win32print"]

# 쓰지 않는 Qt 모듈 제외 (용량 절약)
excludes = [
    "tkinter", "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtQml",
    "PySide6.QtQuick", "PySide6.Qt3DCore", "PySide6.QtMultimedia", "PySide6.QtPdf",
    "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtNetwork",
]

a = Analysis(
    ["app.py"],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    excludes=excludes,
)
pyz = PYZ(a.pure)
icon = "assets/icon.ico" if IS_WIN else "assets/icon.icns"

if IS_WIN:
    exe = EXE(
        pyz, a.scripts, a.binaries, a.datas, [],
        name=APP,
        console=False,
        icon=icon,
        upx=False,
    )
else:
    exe = EXE(
        pyz, a.scripts, [],
        exclude_binaries=True,
        name=APP,
        console=False,
        icon=icon,
        upx=False,
    )
    coll = COLLECT(exe, a.binaries, a.datas, name=APP, upx=False)
    if IS_MAC:
        from barcode_printer import __version__
        app = BUNDLE(
            coll,
            name=f"{APP}.app",
            icon=icon,
            bundle_identifier="io.github.barcodeprinter",
            info_plist={
                "CFBundleDisplayName": "바코드 라벨 프린터",
                "CFBundleShortVersionString": __version__,
                "NSHighResolutionCapable": True,
            },
        )
