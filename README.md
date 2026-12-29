# 바코드 라벨 프린터

구글 시트·엑셀·CSV의 상품 목록으로 Code128 바코드 라벨을 만들어, TSPL 명령을 쓰는 감열 라벨 프린터(203/300dpi, 예: 4BARCODE 4B-2054N)로 바로 출력하는 데스크톱 프로그램입니다. 따로 만들어 둔 PDF 라벨도 같은 목록에 넣어 함께 출력할 수 있습니다.

Windows와 macOS를 지원합니다.

![라벨 출력 화면](docs/labels.png)

## 주요 기능

- **시트에서 바로 출력:** 구글 시트·엑셀·CSV에서 상품을 불러와 수량만 입력하면 라벨을 그려서 출력합니다. 기본 시트를 정해 두면 라벨 출력 화면을 열 때 자동으로 불러옵니다.
- **PDF 라벨도 같은 목록에:** 다른 곳에서 만든 PDF 라벨을 추가하면 페이지마다 한 행이 생깁니다.
  - 페이지 그림 속 바코드를 직접 읽어 상품명과 번호를 표시합니다.
  - 시트에 같은 바코드가 있으면 알려 줍니다.
- **정렬 테스트:** 출력 전에 테두리·십자선 테스트 라벨을 먼저 뽑을지 물어봅니다. 프린터를 다시 연결했거나 라벨 크기를 바꿨을 때만 묻게 할 수 있습니다.
- **파일로 저장:** PDF(출력용), SVG(일러스트레이터 편집용), PNG로 저장하고, 전체 라벨을 한 PDF로 합칠 수도 있습니다. PDF로 추가한 라벨은 SVG로는 저장되지 않습니다.
- **선명한 바코드:** 라벨을 프린터 점(dot) 단위로 바로 그려서, 막대 폭이 항상 정수 개의 점으로 맞춰집니다. 출력할 때 크기 변환 때문에 막대가 뭉개지지 않습니다.

| 첫 화면 | 출력 전 확인 |
|---|---|
| ![첫 화면](docs/home.png) | ![출력 확인](docs/print-confirm.png) |

## 설치

운영체제에 맞는 버튼을 누르면 최신 버전이 바로 내려받아집니다.

<p>
  <a href="https://github.com/Junyoung316/barcode-label-printer/releases/latest/download/BarcodePrinter-windows-setup.exe"><img src="https://img.shields.io/badge/Windows_10%2F11-%EB%8B%A4%EC%9A%B4%EB%A1%9C%EB%93%9C-1F4FD1?style=for-the-badge" alt="Windows 10/11 다운로드" height="36"></a>
  <a href="https://github.com/Junyoung316/barcode-label-printer/releases/latest/download/BarcodePrinter-macos-arm64.zip"><img src="https://img.shields.io/badge/Mac_Apple_Silicon-%EB%8B%A4%EC%9A%B4%EB%A1%9C%EB%93%9C-1F4FD1?style=for-the-badge&logo=apple" alt="Mac (Apple Silicon) 다운로드" height="36"></a>
  <a href="https://github.com/Junyoung316/barcode-label-printer/releases/latest/download/BarcodePrinter-macos-x86_64.zip"><img src="https://img.shields.io/badge/Mac_Intel-%EB%8B%A4%EC%9A%B4%EB%A1%9C%EB%93%9C-1F4FD1?style=for-the-badge&logo=apple" alt="Mac (Intel) 다운로드" height="36"></a>
</p>

<a href="https://github.com/Junyoung316/barcode-label-printer/releases"><img src="https://img.shields.io/github/v/release/Junyoung316/barcode-label-printer?style=flat-square&label=%EC%B5%9C%EC%8B%A0%20%EB%B2%84%EC%A0%84" alt="최신 버전"></a>

지난 버전과 변경 내역은 [Releases](https://github.com/Junyoung316/barcode-label-printer/releases)에서 볼 수 있습니다.

- **Windows:** 받은 `BarcodePrinter-windows-setup.exe`를 실행해 설치합니다. 관리자 권한 없이 현재 사용자 계정에 설치되고, 시작 메뉴에 **바코드 라벨 프린터**가 생깁니다. 새 버전도 같은 방법으로 설치하면 기존 설치를 덮어쓰고 설정은 그대로 남습니다. 지우려면 **설정 › 앱 › 설치된 앱**에서 제거하세요.
- **Mac:** 받은 zip 파일의 압축을 풀고, `BarcodePrinter.app`을 **응용 프로그램** 폴더로 옮긴 뒤 실행합니다.

> 어떤 Mac인지 모르겠다면 **🍎 메뉴 › 이 Mac에 관하여**를 여세요. **칩**이 "Apple M…"이면 Apple Silicon이고, **프로세서**가 "Intel"이면 Intel입니다.

이 앱은 코드 서명이 되어 있지 않아서, 처음 실행할 때 운영체제가 경고를 띄웁니다. 한 번만 허용하면 다음부터는 바로 열립니다.

> **macOS:** "Apple은 악성 코드가 없음을 확인할 수 없습니다" 경고가 뜨면 **완료**를 누르고, 아래 둘 중 하나를 하세요.
> - **시스템 설정 › 개인정보 보호 및 보안**의 **보안** 항목에서 "BarcodePrinter이(가) 차단되었습니다" 옆의 **그래도 열기**를 누르고 암호를 입력 (앱을 한 번 실행해 본 직후에만 버튼이 보입니다)
> - 또는 터미널에서 `xattr -dr com.apple.quarantine /Applications/BarcodePrinter.app`을 실행 (앱을 옮긴 위치에 맞게)
>
> "손상되었기 때문에 열 수 없습니다"라는 메시지가 뜰 때도 터미널 방법으로 해결됩니다.
>
> macOS 14 이하에서는 앱을 **우클릭 → 열기**로도 실행할 수 있습니다.
>
> **Windows:** 설치 파일을 실행할 때 "Windows의 PC 보호" 창이 뜨면 **추가 정보 → 실행**을 누르세요. 백신 프로그램이 처음 보는 실행 파일이라 검사하거나 막을 수 있는데, 그럴 때는 예외로 허용하세요.

## 사용 방법

1. **프린터 연결:** 설정 › 프린터에서 연결 방식을 고르고 **정렬 테스트 라벨 출력**으로 위치를 확인합니다. 아래 [프린터 연결](#프린터-연결)을 참고하세요.
2. **기본 시트 정하기:** 설정 › 데이터에 구글 시트 URL을 넣고 **연결 확인**을 누릅니다.
3. **라벨 출력:**
   1. 상품마다 수량을 입력합니다. 숫자를 눌러 직접 입력하거나 −/+ 버튼을 씁니다.
   2. 수량이 1 이상이면 자동으로 체크되고, 체크된 라벨만 출력됩니다.
   3. **N장 출력**을 누릅니다.
4. **PDF 라벨 추가:** **+ PDF 추가…**를 누르거나 PDF 파일을 창에 끌어다 놓습니다.
5. **파일로 저장:** **파일로 저장…**에서 대상(체크한 것/전체), 형식, 폴더를 고릅니다.

엑셀·CSV·PDF 파일은 어느 화면에서든 창에 끌어다 놓으면 라벨 출력 화면으로 들어갑니다.

### 데이터 형식

첫 행이 헤더이고, `상품명`과 `바코드` 열이 있으면 됩니다. 열 이름은 설정 › 데이터에서 바꿀 수 있습니다. 엑셀 파일은 첫 번째 시트만 읽습니다.

| 상품명 | 바코드 |
|---|---|
| 샘플 텀블러 / 화이트 350ml | 8801234567893 |
| 샘플 에코백 / 네이비 L | S0012345678901 |

- 상품명에 `/`가 있으면 앞부분은 첫 줄(상품명), 뒷부분은 둘째 줄(부제목)로 나눠 찍습니다. 부제목은 설정 › 글자에서 글꼴과 크기를 따로 정할 수 있습니다.
- 바코드가 비었거나 중복된 행은 건너뜁니다.
- **구글 시트**는 공유 설정을 "링크가 있는 모든 사용자 - 뷰어"로 바꾼 뒤, 주소창의 URL을 그대로 붙여 넣으세요.

## 프린터 연결

| 방식 | macOS | Windows |
|---|---|---|
| **USB 직접** | 별도 설치 없이 동작 (기본값) | [Zadig](https://zadig.akeo.ie/)로 프린터에 WinUSB 드라이버를 설치해야 함. 설치하면 제조사 드라이버로는 쓸 수 없게 됨 |
| **시스템 프린터** | 시스템 설정에 추가한 프린터로 RAW 전송 | 제조사 드라이버를 설치한 프린터로 RAW 전송 (기본값, 권장) |

- **프린터 고르기:** 설정 › 프린터에서 연결 방식을 고른 뒤 목록에서 프린터를 고릅니다. 화면 오른쪽 위에 연결 상태가 표시됩니다.
- **위치 보정:** 정렬 테스트 라벨의 테두리 네 변 간격이 다르면 **위치 보정**(가로/세로, mm)을 조정하세요.
- **진하기:** 막대가 흐리면 **진하기**를 올리고, 번지면 내리세요. 라벨 출력 화면 미리보기의 **출력 모양**은 진하기를 적용해 실제로 찍힐 흑백 모습입니다. **원본**은 저장 파일과 같은 모습입니다.

## 설정

![설정 화면](docs/settings.png)

- **데이터:** 기본 구글 시트 URL, 자동으로 불러오기, 상품명·바코드 열 이름. **연결 확인**으로 시트를 읽을 수 있는지 미리 확인할 수 있습니다.
- **라벨 모양:** 라벨 크기, 해상도, 글꼴, 여백, 바코드 폭을 바꾸면 오른쪽 미리보기에 바로 반영됩니다.
- **글꼴:** 상품명, 부제목(`/` 뒤 둘째 줄), 바코드 번호의 글꼴과 크기를 각각 정할 수 있습니다. 기본 글꼴은 `NanumSquare ExtraBold`(상품명·부제목)와 `NanumSquare Regular`(바코드 번호)입니다. 글자가 라벨 폭을 넘치면 줄마다 따로 크기를 줄여 맞춥니다. 목록에서 설치된 다른 글꼴을 고를 수 있고, 컴퓨터에 없는 글꼴이면 앱에 들어 있는 나눔고딕으로 대신 출력합니다.
- **프린터:** 연결 방식, 진하기, 위치 보정, 라벨 간격, 출력 방향, 출력 전 정렬 테스트 질문 켜기/끄기.
- **설정 파일 위치:** 설정은 자동으로 저장됩니다.
  - Windows: `%APPDATA%\BarcodePrinter\settings.json`
  - macOS: `~/Library/Application Support/BarcodePrinter/settings.json`

## 개발

Python 3.10 이상이 필요합니다.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

`python app.py --selftest`는 창을 띄우지 않고 글꼴·libusb·pdfium이 제대로 동작하는지 점검합니다. 결과는 `selftest.log`에 남습니다.

### 실행 파일 빌드

```bash
pip install pyinstaller
pyinstaller BarcodePrinter.spec --noconfirm
# Windows: dist/BarcodePrinter/BarcodePrinter.exe   macOS: dist/BarcodePrinter.app
```

Windows 설치 파일은 [Inno Setup 6](https://jrsoftware.org/isinfo.php)으로 만듭니다.

```bat
iscc /DAppVersion=0.2.1 installer\BarcodePrinter.iss
:: dist\BarcodePrinter-windows-setup.exe
```

GitHub Actions(`.github/workflows/build.yml`)가 push할 때마다 Windows, macOS(Apple Silicon), macOS(Intel)용으로 빌드하고, 빌드한 실행 파일로 `--selftest`를 돌립니다. Windows는 설치 파일까지 만든 뒤 실제로 설치해서 설치된 앱으로도 `--selftest`를 돌립니다.

`v`로 시작하는 태그를 push하면 Releases에 자동으로 올라갑니다. 새 버전을 낼 때는 `barcode_printer/__init__.py`의 `__version__`을 먼저 올리고 커밋하세요.

```bash
git tag v0.2.1
git push origin v0.2.1
```

정식으로 내기 전에 시험해 볼 파일이 필요하면 태그에 `-`를 붙이세요(예: `v0.2.1-rc1`). Releases에 **시험판(Pre-release)**으로 올라가서 로그인 없이 받을 수 있고, **Latest**가 되지 않아 README의 다운로드 버튼은 바뀌지 않습니다.

### 구조

```
app.py                       실행 진입점 (--selftest 지원)
barcode_printer/
  barcode.py                 Code128 인코딩, 라벨 배치, PNG/PDF/SVG 렌더링, 파일 저장
  decode.py                  라벨 이미지에서 Code128 바코드 읽기
  pdf.py                     PDF 페이지 렌더링, 상품명·바코드 읽기 (pypdfium2)
  source.py                  구글 시트 / 엑셀 / CSV 읽기
  printer.py                 TSPL 명령 생성, USB·시스템 프린터 전송, 연결 상태 확인
  fonts.py                   설치된 글꼴 찾기, 없으면 내장 글꼴 사용
  config.py                  설정 저장/불러오기
  ui/
    main_window.py           화면 전환, 끌어다 놓기, 프린터 상태 확인
    home.py                  첫 화면
    label_page.py            라벨 출력 화면
    settings_page.py         설정 화면
    dialogs.py               데이터 불러오기 / 파일로 저장 / 출력 확인 / 테스트 확인
    widgets.py, style.py     공통 위젯, 색·글꼴·스타일
    common.py                백그라운드 작업, 이미지 변환
assets/                      아이콘, 내장 글꼴 (나눔고딕)
docs/                        README 화면 캡처
BarcodePrinter.spec          PyInstaller 빌드 설정
installer/BarcodePrinter.iss Windows 설치 파일 설정 (Inno Setup)
```

## 면책 안내

이 프로그램은 무료로, **있는 그대로** 제공됩니다. 작성자는 프로그램이 오류 없이 동작하거나 특정 용도에 맞는다고 보증하지 않습니다.

- 출력하거나 저장한 바코드는 **실제로 쓰기 전에 반드시 스캐너로 확인**하세요. 특히 새 라벨 용지, 새 프린터, 설정을 바꾼 뒤에는 꼭 확인하세요.
- 프로그램 사용으로 생긴 손해에 대해 작성자는 책임지지 않습니다. 예: 잘못된 라벨 출력, 재고·입고·배송 오류, 판매 채널의 바코드 반려, 라벨 용지 낭비, 프린터 등 장비 문제, 데이터 손실.
- 구글 시트에서 데이터를 불러오려면 시트를 "링크가 있는 모든 사용자"에게 공개해야 합니다. 공개해도 되는 정보만 시트에 두세요.

자세한 법적 조건은 [LICENSE](LICENSE)의 영문 원문이 우선합니다.

## 라이선스

[MIT + Commons Clause](LICENSE)

- 누구나 자유롭게 쓰고, 고치고, 다시 배포할 수 있습니다. 회사나 가게의 업무용으로 써도 됩니다.
- **이 프로그램을 판매하는 것은 금지합니다.** 이 프로그램이나, 이 프로그램이 핵심인 유료 서비스(설치·호스팅·지원 대행 포함)로 돈을 받을 수 없습니다.
- 배포할 때는 LICENSE 파일의 저작권 및 Commons Clause 문구를 함께 포함해야 합니다.

함께 들어 있는 구성 요소는 각자의 라이선스를 따릅니다.
- PySide6(Qt): LGPL-3.0
- 내장 글꼴 나눔고딕: [SIL Open Font License 1.1](assets/fonts/OFL.txt)
- 그 밖의 라이브러리 목록: [LICENSE](LICENSE) 아래쪽
