; Windows 설치 파일 (Inno Setup 6)
;   먼저 pyinstaller BarcodePrinter.spec --noconfirm 으로 dist\BarcodePrinter\ 를 만든 뒤
;   iscc /DAppVersion=0.2.0 installer\BarcodePrinter.iss
;   → dist\BarcodePrinter-windows-setup.exe
;
; 기본은 관리자 권한 없이 현재 사용자에게 설치 (%LOCALAPPDATA%\Programs\BarcodePrinter).
; 설치 화면에서 "모든 사용자용 설치"를 고르면 Program Files 에 설치.
; 설정 파일(%APPDATA%\BarcodePrinter)은 제거해도 남겨 둠.

#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif
#define AppName "바코드 라벨 프린터"
#define AppExe "BarcodePrinter.exe"

[Setup]
; AppId 는 바꾸지 말 것: 같은 값이어야 새 버전이 기존 설치를 덮어씀
AppId={{45F70594-536D-401C-9187-2C62D3C97A61}
AppName={#AppName}
AppVersion={#AppVersion}
AppVerName={#AppName} {#AppVersion}
AppPublisher=Junyoung316
AppPublisherURL=https://github.com/Junyoung316/barcode-label-printer
AppSupportURL=https://github.com/Junyoung316/barcode-label-printer/issues
AppUpdatesURL=https://github.com/Junyoung316/barcode-label-printer/releases
DefaultDirName={autopf}\BarcodePrinter
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog commandline
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
SourceDir=..
OutputDir=dist
OutputBaseFilename=BarcodePrinter-windows-setup
SetupIconFile=assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
UninstallDisplayName={#AppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes

[Languages]
#if FileExists(CompilerPath + "Languages\Korean.isl")
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"
#else
Name: "english"; MessagesFile: "compiler:Default.isl"
#endif

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "dist\BarcodePrinter\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; 새 버전 설치 전에 이전 버전의 라이브러리 폴더를 지워서 남는 파일이 없게 함
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#AppExe}"; Description: "{cm:LaunchProgram,{#AppName}}"; Flags: nowait postinstall skipifsilent
