#ifndef PackageDir
  #error PackageDir is required
#endif
#ifndef OutputBaseName
  #define OutputBaseName "VideoSubtitleExtractor-Raymond-2.3.0-GPU-Setup"
#endif
#ifndef OutputDir
  #error OutputDir is required
#endif
#ifndef AppVersionNumber
  #define AppVersionNumber "2.3.3"
#endif

[Setup]
#ifdef CpuPackage
AppId={{54FB6F98-8509-4EF0-B7FC-C849428C9865}
AppName=Video Subtitle Extractor Raymond CPU
DefaultDirName={localappdata}\Programs\Video Subtitle Extractor Raymond CPU
DefaultGroupName=Video Subtitle Extractor Raymond CPU
#else
AppId={{12D0A37A-358E-4579-A0B4-A842846BC592}
DefaultDirName={localappdata}\Programs\Video Subtitle Extractor Raymond
DefaultGroupName=Video Subtitle Extractor Raymond
#ifdef CorePackage
AppName=Video Subtitle Extractor Raymond Core
#else
AppName=Video Subtitle Extractor Raymond
#endif
#endif
AppVersion={#AppVersionNumber}
AppPublisher=Liu-Raymond
AppPublisherURL=https://github.com/Liu-Raymond/video-subtitle-extractor
AppSupportURL=https://github.com/Liu-Raymond/video-subtitle-extractor/issues
AppUpdatesURL=https://github.com/Liu-Raymond/video-subtitle-extractor/releases
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
OutputDir={#OutputDir}
OutputBaseFilename={#OutputBaseName}
SetupIconFile={#PackageDir}\app\design\vse.ico
UninstallDisplayIcon={app}\VideoSubtitleExtractor-Raymond.exe
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
LicenseFile={#PackageDir}\app\LICENSE

[Languages]
Name: "chinesesimp"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#PackageDir}\*"; DestDir: "{app}"; Excludes: "*.pyc,__pycache__\*,report.log,error.log,previous_video.inf"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
Type: filesandordirs; Name: "{app}\app\backend\models\V5"
Type: filesandordirs; Name: "{app}\app\backend\models\V6\PP-OCRv6_medium_det_infer"
Type: filesandordirs; Name: "{app}\app\backend\models\V6\PP-OCRv6_medium_rec_infer"

[Icons]
Name: "{group}\Video Subtitle Extractor Raymond"; Filename: "{app}\VideoSubtitleExtractor-Raymond.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Video Subtitle Extractor Raymond"; Filename: "{app}\VideoSubtitleExtractor-Raymond.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\VideoSubtitleExtractor-Raymond.exe"; Description: "{cm:LaunchProgram,Video Subtitle Extractor Raymond}"; Flags: nowait postinstall skipifsilent
