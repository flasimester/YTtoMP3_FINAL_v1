; Hungarian installer (magyar telepítő). build_exe.bat runs this automatically.
[Setup]
AppId={{A94D6B21-7E3C-4F85-B2A9-1C5E8D07F663}
AppName=YouTube MP3 letöltő
AppVersion=1.0
AppPublisher=YouTube MP3 letöltő
DefaultDirName={autopf}\YouTubeMP3_HU
DefaultGroupName=YouTube MP3 letöltő
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=YouTubeMP3_Setup_Hungarian
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\YouTubeMP3.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Languages]
#if FileExists(CompilerPath + "Languages\Hungarian.isl")
Name: "hu"; MessagesFile: "compiler:Languages\Hungarian.isl"
#else
Name: "en"; MessagesFile: "compiler:Default.isl"
#endif

[Tasks]
Name: "desktopicon"; Description: "Asztali parancsikon létrehozása"; Flags: unchecked

[Files]
Source: "dist\YouTubeMP3.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "lang_hu.txt"; DestDir: "{app}"; DestName: "lang.txt"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\YouTube MP3 letöltő"; Filename: "{app}\YouTubeMP3.exe"
Name: "{autodesktop}\YouTube MP3 letöltő"; Filename: "{app}\YouTubeMP3.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\YouTubeMP3.exe"; Description: "A YouTube MP3 letöltő indítása"; Flags: nowait postinstall skipifsilent
