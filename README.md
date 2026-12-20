# YouTube MP3 letöltő

Egyszerű Windows program, ami YouTube-hangot tölt le MP3-ként (yt-dlp + beépített ffmpeg és Deno).
A kimásolt YouTube linket magától letölti; a letöltési lista az egész felület. Magyar nyelvű.

A simple Windows app that downloads YouTube audio as MP3 (yt-dlp, bundled ffmpeg and Deno).
Copy a link and it downloads by itself; the download list is the whole UI. Hungarian interface.

## Építés / Build (Windows)
64 bites Python 3.9+ kell a python.org-ról ("Add to PATH"), és internet.

1. Klónozd a repót / clone the repo
2. Dupla katt a `build_exe.bat` fájlra / double-click `build_exe.bat`

Eredmény a `dist\` mappában / output in `dist\`:
- `YouTubeMP3.exe` – hordozható / portable
- `YouTubeMP3_Setup_Hungarian.exe` – telepítő / installer (Inno Setup 6; winget-tel települ, ha hiányzik)

## Kiadás / Releases
A kész exe-ket ne commitold; tedd őket GitHub Release-be. Ha a `YouTubeMP3.py`-ban a `REPO = "tulaj/repo"` be van
állítva, a program szól az újabb kiadásról (növeld a `VERSION`-t minden kiadásnál).
Don't commit the exes; attach them to a GitHub Release. The Windows SmartScreen may warn about unsigned builds.

## Megjegyzések / Notes
- Csak olyan tartalmat tölts le, amihez jogod van. / Only download content you have the rights to.
- A harmadik féltől származó részek saját licencet használnak: yt-dlp, ffmpeg, Deno, Pillow, mutagen, pystray, tkinterdnd2.
  A repóhoz még nincs licencfájl, válassz egyet. / No license file yet; add one of your choice.
- Linuxon tesztelve; a Windows build, tálca, automatikus indítás, Lomtár és valódi YouTube letöltés nincs kipróbálva.
