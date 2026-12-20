@echo off
REM Builds YouTubeMP3.exe in a clean virtual environment.
REM Needs Python 3.9+ (64-bit) from python.org, with "Add to PATH" ticked, and internet access.
cd /d "%~dp0"

echo === Python in use ===
py -c "import sys,struct,platform; print(sys.version); print('bits:', struct.calcsize('P')*8, platform.machine())"
if errorlevel 1 goto nopython

echo.
echo === Creating clean build environment ===
if exist .venv rmdir /s /q .venv
py -m venv .venv
if errorlevel 1 goto fail

set PY=.venv\Scripts\python.exe
"%PY%" -m pip install --upgrade pip
"%PY%" -m pip install --upgrade --force-reinstall yt-dlp yt-dlp-ejs pyinstaller imageio-ffmpeg pillow tkinterdnd2 pystray
if errorlevel 1 goto fail

echo.
echo === Remember bundled yt-dlp version ===
"%PY%" -c "import yt_dlp.version as v; open('bundled_version.txt','w').write(v.__version__)"
if errorlevel 1 goto fail

echo.
echo === Getting the JavaScript runtime YouTube needs (deno, ~40 MB, one time) ===
if not exist deno.exe (
  powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing 'https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip' -OutFile deno.zip; Expand-Archive -Force deno.zip -DestinationPath . ; Remove-Item deno.zip } catch { Write-Host 'Could not download deno:' $_.Exception.Message }"
)
set EXTRA=
if exist deno.exe (
  set EXTRA=--add-data "deno.exe;."
) else (
  echo WARNING: deno.exe not found. The exe will still build, but YouTube downloads may fail
  echo unless Deno or Node.js is installed on the PC that runs it.
)

echo.
echo === PyInstaller version ===
"%PY%" -m PyInstaller --version
if errorlevel 1 goto pyifail

echo.
echo === Building ===
"%PY%" -m PyInstaller --noconfirm --clean --onefile --windowed --noupx --name YouTubeMP3 ^
  --icon icon.ico ^
  --add-data "icon.ico;." --add-data "icon.png;." --add-data "logo_64.png;." --add-data "bundled_version.txt;." ^
  %EXTRA% ^
  --collect-all imageio_ffmpeg --collect-all yt_dlp --collect-all yt_dlp_ejs --collect-all tkinterdnd2 ^
   --hidden-import PIL.ImageTk --hidden-import pystray._win32 ^
  YouTubeMP3.py
if errorlevel 1 goto pyifail

echo.
echo Done. Your program is: %~dp0dist\YouTubeMP3.exe

echo.
echo === Installer (Hungarian) ===
set "ISCC="
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if defined ISCC goto haveiscc
echo Inno Setup not found - trying to install it with winget...
winget install -e --id JRSoftware.InnoSetup --silent --accept-package-agreements --accept-source-agreements
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not defined ISCC goto noinno
:haveiscc
"%ISCC%" installer_hu.iss
if errorlevel 1 echo Hungarian installer failed.
goto alldone
:noinno
echo Skipped the installers. Install Inno Setup 6 from jrsoftware.org and run this again.
echo The program itself still works: dist\YouTubeMP3.exe (Hungarian).
:alldone
echo.
echo === Results in %~dp0dist ===
dir /b dist\*.exe
pause
exit /b 0

:nopython
echo.
echo Python was not found or cannot run. Install 64-bit Python from python.org
echo (tick "Add python.exe to PATH"), then run this again.
pause
exit /b 1

:pyifail
echo.
echo PyInstaller could not run. Common causes:
echo  - antivirus/Windows Defender blocking files in .venv or build folders
echo    (try adding this folder as an exclusion, then run again)
echo  - 32-bit or ARM Python (see "bits" and machine above)
echo  - the folder is on a network drive or OneDrive-synced path
echo    (copy it to C:\YouTubeMP3 and try again)
pause
exit /b 1

:fail
echo.
echo Build failed - see the messages above.
pause
exit /b 1
