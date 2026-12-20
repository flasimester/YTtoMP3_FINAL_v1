"""YouTube to MP3 - a small dark downloader (Tkinter + yt-dlp + bundled ffmpeg)."""
import io
import json
import math
import queue
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
import zipfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

# --windowed exes have no stdout/stderr; libraries may try to write to them
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w")

LITE = True
APP = "YouTubeMP3"
FROZEN = getattr(sys, "frozen", False)


def res(name):
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


# ------------------------------------------------------------------ language
def detect_lang():
    """'hu' or 'en': --lang=xx, YTMP3_LANG, lang.txt next to the exe, Windows UI language."""
    ok = ("en", "hu")
    if LITE:                       # the Lite edition is Hungarian only
        return "hu"
    argv = sys.argv[1:]
    for i, a in enumerate(argv):
        if a.startswith("--lang="):
            v = a.split("=", 1)[1].strip().lower()
        elif a == "--lang" and i + 1 < len(argv):
            v = argv[i + 1].strip().lower()
        else:
            continue
        if v in ok:
            return v
    v = (os.environ.get("YTMP3_LANG") or "").strip().lower()
    if v in ok:
        return v
    here = os.path.dirname(sys.executable if FROZEN else os.path.abspath(__file__))
    for path in (os.path.join(here, "lang.txt"), res("lang.txt")):
        try:
            v = open(path, encoding="utf-8").read().strip().lower()
            if v in ok:
                return v
        except OSError:
            pass
    try:
        import ctypes
        if (ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF) == 0x0E:
            return "hu"
    except Exception:
        pass
    return "hu" if (os.environ.get("LANG") or "").lower().startswith("hu") else "en"


LANG = detect_lang()

HU = {
    'YouTube to MP3': 'YouTube MP3 letöltő',
    'Paste a link. Get the audio.': 'Illessz be egy linket, és kapd meg a hangot.',
    'Update engine': 'Motor frissítése',
    'Test setup': 'Beállítás tesztelése',
    'Download': 'Letöltés',
    'History': 'Előzmények',
    'Settings': 'Beállítások',
    'Paste': 'Beillesztés',
    'Add': 'Hozzáadás',
    'Paste one or many links. ': 'Illessz be egy vagy több linket. ',
    'You can also drop links or a .txt file here.': 'Linkeket vagy .txt fájlt is ide húzhatsz.',
    'Download all': 'Összes letöltése',
    'Cancel': 'Mégse',
    'Ready': 'Készen áll',
    'Nothing selected': 'Nincs kijelölve semmi',
    'Add a link to see its title and thumbnail.': 'Adj hozzá egy linket a cím és a bélyegkép megtekintéséhez.',
    'Queue': 'Sor',
    'Length': 'Hossz',
    'Status': 'Állapot',
    'Remove': 'Eltávolítás',
    'Clear finished': 'Kész elemek törlése',
    'Clear all': 'Összes törlése',
    'Edit tags': 'Címkék szerkesztése',
    'Save to': 'Mentés ide',
    'Browse': 'Tallózás',
    'Open folder': 'Mappa megnyitása',
    'Format': 'Formátum',
    'Quality (kbps)': 'Minőség (kbps)',
    'Max height': 'Max. magasság',
    'Trim from': 'Vágás innen',
    'to': 'eddig',
    '(mm:ss, optional)': '(p:mp)',
    'Whole playlist': 'Teljes lejátszási lista',
    'Clean names': 'Tiszta nevek',
    'Lowercase': 'Kisbetűs',
    'Cover art': 'Borítókép',
    'Skip existing': 'Meglévők kihagyása',
    'Normalize volume': 'Hangerő normalizálása',
    'Title': 'Cím',
    'Artist': 'Előadó',
    'Album': 'Album',
    'Downloaded': 'Letöltve',
    'Show file': 'Fájl megjelenítése',
    'Download again': 'Letöltés újra',
    'Remove from list': 'Eltávolítás a listáról',
    'Clear history': 'Előzmények törlése',
    'A download is running. Quit anyway?': 'Letöltés van folyamatban. Mégis kilépsz?',
    'No link found on the clipboard.': 'Nincs link a vágólapon.',
    'Paste a YouTube link first.': 'Előbb illessz be egy YouTube-linket.',
    'Already in the queue.': 'Már a sorban van.',
    'Looking up {n} link(s)…': '{n} link keresése…',
    'Searching…': 'Keresés…',
    'Copy a YouTube link and it shows up here.': 'Másolj ki egy YouTube-linket, és itt jelenik meg.',
    'Downloads start by themselves.': 'A letöltés magától elindul.',
    'More': 'Több',
    'Speed limit': 'Sebességkorlát',
    'Quality': 'Minőség',
    'Unlimited': 'Korlátlan',
    'Theme': 'Téma',
    'Automatic': 'Automatikus',
    'Light': 'Világos',
    'Dark': 'Sötét',
    'Open log file': 'Naplófájl megnyitása',
    'The program restarts to change the theme.': 'A téma váltásához az app újraindul.',
    'Search history': 'Keresés',
    'Copy file': 'Fájl másolása',
    'Copied.': 'Másolva.',
    'Open music folder': 'Zenemappa megnyitása',
    'Artist folders': 'Előadó mappák',
    'Playlist {n}/{total}: {title}': 'Lista {n}/{total}: {title}',
    'low source quality': 'alacsony forrásminőség',
    'New version: {v}': 'Új verzió: {v}',
    'Edit tags…': 'Címkék szerkesztése…',
    'Trim and download again…': 'Vágás és újraletöltés…',
    'Trim and download': 'Vágás és letöltés',
    'Trim song': 'Dal vágása',
    'Delete file': 'Fájl törlése',
    'The new file replaces the old one.': 'Az új fájl felváltja a réginél.',
    'Finished songs are downloaded again with the new tags.': 'A kész dalok az új címkékkel újra letöltődnek.',
    'The file is already gone.': 'A fájl már nincs meg.',
    'Enter a start or an end time.': 'Adj meg kezdő vagy záró időt.',
    'Pause link watching': 'Linkfigyelés szüneteltetése',
    'Start with Windows': 'Indítás a Windowszal',
    'Move to the Recycle Bin?\n{names}': 'Áthelyezed a Lomtárba?\n{names}',
    "Couldn't move to the Recycle Bin.": 'Nem sikerült a Lomtárba helyezni.',
    'Skipped, a similar file exists: {name}': 'Kihagyva, hasonló fájl van már: {name}',
    'Connection problem, trying again in {sec} s…': 'Kapcsolati hiba, újrapróbálom {sec} mp múlva…',
    'Remember this artist for this channel': 'Jegyezd meg ezt az előadót ennél a csatornánál',
    '{n} added.': '{n} hozzáadva.',
    'Nothing new to add.': 'Nincs mit hozzáadni.',
    '{n} in queue': '{n} a sorban',
    ' (+{n} more selected)': ' (+{n} további kijelölve)',
    'saves as: {name}': 'mentés ezen a néven: {name}',
    "Added. Press Download again once it's listed.": 'Hozzáadva. Nyomd meg újra a Letöltést, ha megjelent a listában.',
    'The queue is empty. Add a link first.': 'A sor üres. Előbb adj hozzá egy linket.',
    'The trim end must be after the start.': 'A vágás végének a kezdet után kell lennie.',
    "Can't use that folder:\n{e}": 'Ez a mappa nem használható:\n{e}',
    "Can't read the time '{s}'. Use seconds or mm:ss.": "Nem értem az időt: '{s}'. Használj másodpercet vagy p:mp formátumot.",
    'Cancelling…': 'Megszakítás…',
    'Cancelled.': 'Megszakítva.',
    'Cancelled': 'Megszakítva',
    'Unexpected error: {e}': 'Váratlan hiba: {e}',
    'ffmpeg is missing: {e}': 'Az ffmpeg hiányzik: {e}',
    '{n} of {total}: {title}': '{n}/{total}: {title}',
    'Queued': 'Sorban',
    'Reading info…': 'Adatok olvasása…',
    'Downloading {p}%': 'Letöltés {p}%',
    'Downloading…': 'Letöltés…',
    'Converting…': 'Átalakítás…',
    'Done': 'Kész',
    'Skipped (already there)': 'Kihagyva (már megvan)',
    '{n} done': '{n} kész',
    '{n} skipped': '{n} kihagyva',
    '{n} failed': '{n} sikertelen',
    'That file is no longer there.': 'Ez a fájl már nincs meg.',
    'Clear the whole history list?\n(Files stay on disk.)': 'Törlöd a teljes előzménylistát?\n(A fájlok megmaradnak a lemezen.)',
    'Checking for a newer yt-dlp…': 'Újabb yt-dlp keresése…',
    'yt-dlp {cur} (up to date)': 'yt-dlp {cur} (naprakész)',
    'yt-dlp {cur} → {latest} (restart the app to use it)': 'yt-dlp {cur} → {latest} (indítsd újra az alkalmazást a használathoz)',
    'Downloaded yt-dlp {latest} (you have {cur}).\nClose and reopen the app to use it.': 'Letöltöttem a yt-dlp {latest} verziót (neked {cur} van).\nZárd be, majd nyisd meg újra az alkalmazást.',
    'Update failed': 'A frissítés nem sikerült',
    "Couldn't update:\n{e}": 'Nem sikerült frissíteni:\n{e}',
    'Update the download engine automatically on start': 'A letöltő motor automatikus frissítése induláskor',
    'YouTube changes often. This keeps downloads working without rebuilding the app.': 'A YouTube gyakran változik. Így a letöltések az alkalmazás újraépítése nélkül is működnek.',
    'Download YouTube links I copy automatically': 'A kimásolt YouTube-linkek automatikus letöltése',
    'Copy a link anywhere and it is queued and downloaded. Links already on the clipboard are ignored.': 'Másolj ki egy linket bárhol, és sorba kerül, majd letöltődik. A vágólapon már lévő linkeket figyelmen kívül hagyja.',
    "Only add copied links to the queue (don't start)": 'A kimásolt linkek csak a sorba kerüljenek (ne induljon el)',
    'Use this if you want to press Download all yourself.': 'Ezt válaszd, ha magad szeretnéd megnyomni az Összes letöltése gombot.',
    'Keep running in the tray when I close the window': 'Fusson tovább a tálcán, ha bezárom az ablakot',
    'Downloads continue in the background. Use the tray icon to show or quit the app.': 'A letöltések a háttérben folytatódnak. A tálcaikonnal megjelenítheted vagy bezárhatod az alkalmazást.',
    'Play a sound when downloads finish': 'Hang lejátszása, ha a letöltések befejeződtek',
    "Tray support isn't available in this build.": 'A tálcaikon-támogatás nem érhető el ebben a verzióban.',
    'Settings and history are stored in {path}': 'A beállítások és az előzmények itt vannak: {path}',
    'Open settings folder': 'Beállítások mappa megnyitása',
    'Show': 'Megjelenítés',
    'Quit': 'Kilépés',
    'Select a queue item to edit its tags.': 'Jelölj ki egy elemet a címkék szerkesztéséhez.',
    'Applies artist and album to {n} items; each keeps its own title.': 'Az előadót és az albumot {n} elemre alkalmazza; mindegyik megtartja a saját címét.',
    'Used for the file name and the tags inside the file.': 'A fájlnévhez és a fájlon belüli címkékhez használatos.',
    'Save': 'Mentés',
    'Setup check': 'Beállítás-ellenőrzés',
    'Checks ffmpeg, the JavaScript runtime and a real YouTube lookup.': 'Ellenőrzi az ffmpeg-et, a JavaScript-futtatót és egy valódi YouTube-lekérdezést.',
    'Copy report': 'Jelentés másolása',
    'Close': 'Bezárás',
    'yt-dlp {v} loaded from {path}': 'yt-dlp {v} betöltve innen: {path}',
    'ffmpeg works: {out}': 'az ffmpeg működik: {out}',
    'ffmpeg did not run: {e}': 'az ffmpeg nem indult el: {e}',
    'JavaScript runtime: {name} ({v})': 'JavaScript-futtató: {name} ({v})',
    '{name} found at {path} but did not run: {e}': '{name} megtalálva itt: {path}, de nem indult el: {e}',
    'No JavaScript runtime (Deno/Node) found. YouTube downloads may fail. Rebuild with build_exe.bat (it bundles Deno) or install Deno or Node.js.': 'Nincs JavaScript-futtató (Deno/Node). A YouTube-letöltések hibázhatnak. Építsd újra a build_exe.bat-tal (az beleteszi a Denót), vagy telepíts Denót vagy Node.js-t.',
    'YouTube is reachable': 'A YouTube elérhető',
    "Can't reach YouTube: {e}": 'A YouTube nem érhető el: {e}',
    'Can write to {folder}': 'Írható: {folder}',
    "Can't write to {folder}: {e}": 'Nem írható: {folder}: {e}',
    "Test lookup worked: '{title}', {n} formats, audio pick: {fid} ({ext})": "A tesztlekérdezés sikerült: '{title}', {n} formátum, kiválasztott hang: {fid} ({ext})",
    'Test lookup failed: {msg}': 'A tesztlekérdezés nem sikerült: {msg}',
    "Done. Use 'Copy report' if you need to send this to someone.": "Kész. A 'Jelentés másolása' gombbal elküldheted valakinek.",
    'This video is private.': 'Ez a videó privát.',
    'This video is age-restricted and needs a login.': 'Ez a videó korhatáros, bejelentkezés kell hozzá.',
    'YouTube wants a human check right now. Try again later.': 'A YouTube most emberi ellenőrzést kér. Próbáld később.',
    'This is a members-only video.': 'Ez egy csak tagoknak szóló videó.',
    'This video is blocked in your country.': 'Ez a videó nem elérhető az országodban.',
    "YouTube changed something. Use 'Update engine' and try again.": "A YouTube változtatott valamit. Használd a 'Motor frissítése' gombot, és próbáld újra.",
    'This video is unavailable or was removed.': 'Ez a videó nem elérhető, vagy eltávolították.',
    "No internet connection (or YouTube can't be reached).": 'Nincs internetkapcsolat (vagy a YouTube nem érhető el).',
    'YouTube is rate-limiting you. Wait a few minutes and retry.': 'A YouTube korlátoz. Várj néhány percet, és próbáld újra.',
    "That link isn't supported.": 'Ez a link nem támogatott.',
    "This is a live stream or a premiere that hasn't ended yet.": 'Ez élő adás vagy még le nem zárult premier.',
    'Audio conversion failed (ffmpeg problem).': 'A hang átalakítása nem sikerült (ffmpeg-hiba).',
    'Unknown error.': 'Ismeretlen hiba.',
}


def tr(s, **kw):
    """Translate an English UI string (Hungarian build) and fill its {placeholders}."""
    out = HU.get(s, s) if LANG == "hu" else s
    return out.format(**kw) if kw else out


DATA_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), APP)
os.makedirs(DATA_DIR, exist_ok=True)
VERSION = "1.0.0"
REPO = ""            # "owner/repo" on GitHub: when set, the app quietly tells you about newer releases
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
ARTIST_FILE = os.path.join(DATA_DIR, "artist_rules.json")
HISTORY_FILE = os.path.join(DATA_DIR, "history.json")
ENGINE_DIR = os.path.join(DATA_DIR, "engine")
ENGINE_NEW = ENGINE_DIR + ".new"   # staged update, swapped in at the next start


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", str(v))[:3])


# ---- yt-dlp "engine": an updated copy in %APPDATA% wins over the bundled one ----
def _prepare_engine():
    # an update downloaded last session becomes active now (never swap mid-session:
    # yt-dlp imports its extractors lazily and would mix old and new files)
    if os.path.isdir(ENGINE_NEW):
        shutil.rmtree(ENGINE_DIR, ignore_errors=True)
        try:
            os.rename(ENGINE_NEW, ENGINE_DIR)
        except OSError:
            shutil.rmtree(ENGINE_NEW, ignore_errors=True)
    ver_file = os.path.join(ENGINE_DIR, "VERSION")
    if not os.path.isfile(ver_file):
        return
    try:
        engine_v = open(ver_file).read().strip()
        bundled_file = res("bundled_version.txt")
        bundled_v = open(bundled_file).read().strip() if os.path.exists(bundled_file) else "0"
        if vtuple(engine_v) <= vtuple(bundled_v):
            shutil.rmtree(ENGINE_DIR, ignore_errors=True)  # exe is newer than the update
            return
        sys.path.insert(0, ENGINE_DIR)
    except Exception:
        pass


_prepare_engine()
try:
    import yt_dlp
except Exception:  # broken update: fall back to the bundled copy
    if ENGINE_DIR in sys.path:
        sys.path.remove(ENGINE_DIR)
    for _m in [m for m in sys.modules if m.split(".")[0] == "yt_dlp"]:
        del sys.modules[_m]
    shutil.rmtree(ENGINE_DIR, ignore_errors=True)
    import yt_dlp
from yt_dlp.utils import download_range_func, sanitize_filename

try:
    from PIL import Image, ImageTk
except Exception:  # thumbnails are optional
    Image = ImageTk = None

try:  # system tray is optional
    import pystray
except Exception:
    pystray = None

try:  # drag & drop is optional
    from tkinterdnd2 import DND_FILES, DND_TEXT, TkinterDnD
    BaseTk = TkinterDnD.Tk
    HAVE_DND = True
except Exception:
    BaseTk = tk.Tk
    HAVE_DND = False

# ------------------------------------------------------------------ theme
PALETTES = {
    # full edition: near-black with a mint accent
    "dark": dict(BG="#0d0e11", PANEL="#15171c", PANEL2="#1c1f26", LINE="#272b34", FG="#e8eaf0",
                 MUTED="#8a90a0", ACC="#34f0b4", ACC_D="#22c593", BAD="#ff6b6b",
                 ACC_TXT="#34f0b4", GOOD="#34f0b4", WARN="#ffcc66", DIS="#5a5f6b",
                 HOVER="#272b35", SEL="#243038", STRIPE="#15171c", SB_HOT="#2b303b",
                 PRI_BG="#34f0b4", PRI_FG="#04120c", PRI_HOT="#22c593",
                 PRI_OFF_BG="#1c3b32", PRI_OFF_FG="#4b6b5f", BUSY="#ffa04d",
                 DNG_BG="#3a1d22", DNG_LINE="#4a252b", DNG_HOT="#4a252b",
                 CHIP_FG="#04120c", TITLEBAR_DARK=True),
    # Lite edition: warm paper, ink text, tangerine accent
    "lite_light": dict(BG="#f3f4f7", PANEL="#ffffff", PANEL2="#e9eaf0", LINE="#e1e3ea", FG="#16171c",
                       MUTED="#80848f", ACC="#5b5bf0", ACC_D="#4747d9", BAD="#d6394a",
                       ACC_TXT="#4747d9", GOOD="#16a05d", WARN="#b7791f", DIS="#b4b7c0",
                       HOVER="#dcdee8", SEL="#ececff", STRIPE="#f8f9fc", SB_HOT="#cfd2de", BUSY="#ee7a14",
                       PRI_BG="#16171c", PRI_FG="#ffffff", PRI_HOT="#34363f",
                       PRI_OFF_BG="#cdd0da", PRI_OFF_FG="#f3f4f7",
                       DNG_BG="#fdecee", DNG_LINE="#f3c6cb", DNG_HOT="#fadadd",
                       CHIP_FG="#ffffff", TITLEBAR_DARK=False),
    "lite_dark": dict(BG="#0e0f13", PANEL="#16171c", PANEL2="#1e2026", LINE="#272a32", FG="#eceef4",
                      MUTED="#8a8e9b", ACC="#7c7cff", ACC_D="#6a6af0", BAD="#ff7a85",
                      ACC_TXT="#9a9aff", GOOD="#3ecf8e", WARN="#ffcc66", DIS="#555965",
                      HOVER="#2a2d36", SEL="#24244a", STRIPE="#1a1b21", SB_HOT="#363944", BUSY="#ffa04d",
                      PRI_BG="#7c7cff", PRI_FG="#0e0f13", PRI_HOT="#9a9aff",
                      PRI_OFF_BG="#2a2a4a", PRI_OFF_FG="#6a6a90",
                      DNG_BG="#3a1d22", DNG_LINE="#4a252b", DNG_HOT="#4a252b",
                      CHIP_FG="#0e0f13", TITLEBAR_DARK=True),
}


def pick_palette():
    return "lite_dark" if LITE else "dark"


def apply_palette(name):
    globals().update(PALETTES[name])


apply_palette(pick_palette())
FONT = ("Segoe UI", 10)
THUMB = (128, 72) if LITE else (160, 90)

FORMATS = ["mp3", "m4a", "flac", "opus", "mp4"]
VQUALITIES = ["480", "720", "1080", "1440", "2160"]
QUALITIES = ["128", "192", "256", "320"]
DEFAULTS = {
    "folder": os.path.join(os.path.expanduser("~"), "Music"),
    "format": "mp3",
    "quality": "192",
    "playlist": False,
    "clean": True,
    "lowercase": True,
    "cover": True,
    "skip": True,
    "rate": 0,
    "artist_dirs": False,
    "sound": True,
    "start": "",
    "end": "",
    "vquality": "1080",
    "normalize": False,
    "watch": False,
    "queue_only": False,
    "tray": False,
    "auto_update": True,
    "geometry": "860x860",
}

# ------------------------------------------------------------------ helpers
URL_RE = re.compile(
    r"(?:https?://|www\.)\S+|(?:youtu\.be|(?:music\.)?youtube\.com)/\S+", re.I)
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_JUNK = (r"official|lyrics?|lyric\s*video|lyrical|audio|video|music\s*video|video\s*clip|videoclip|"
         r"clip\s*officiel|m/?v|hd|hq|4k|8k|1080p|720p|remaster(?:ed)?|visuali[sz]er|explicit|"
         r"full\s*album|out\s*now|with\s*lyrics|audio\s*only|lyrics?\s*on\s*screen|"
         r"hivatalos|vide[oó]kl?ip|vide[oó]|klip|dalsz[öo]veg(?:es)?|sz[öo]veg(?:es)?")
BRACKET_JUNK = re.compile(
    r"\s*[\(\[\{【][^\)\]\}】]*?\b(?:" + _JUNK + r")\b[^\)\]\}】]*[\)\]\}】]", re.I)
# "(Live)", "[Live at Wembley]", "(Acoustic Live)" -- only inside brackets, so "Live Forever" is safe
LIVE_BRACKET = re.compile(
    r"\s*[\(\[\{【]\s*(?:[a-z]{0,12}\s)?live(?:\s+(?:at|from|in|on|version|performance|session|"
    r"recording|acoustic|studio|tour|concert)\b[^\)\]\}】]*)?\s*[\)\]\}】]", re.I)
LIVE_TAIL = re.compile(r"\s*[-–—|]\s*live\s+(?:at|from|in|on)\b.*$", re.I)
OFFICIAL_RE = re.compile(
    r"\s*[-–—:|]?\s*\b(?:official|hivatalos)\b\s*(?:(?:music|lyrics?|lyric|hd|4k|full|new|zenei)\s+)*"
    r"(?:video|audio|lyrics?|visuali[sz]er|mv|m/v|clip|track|single|release|version|"
    r"vide[oó]kl?ip|vide[oó]|klip)?\b", re.I)
TAIL_RES = [
    re.compile(r"\s*[-–—|]\s*(?:music\s+|lyric\s+)?(?:video|audio|lyrics?|visuali[sz]er)\s*$", re.I),
    re.compile(r"\s+(?:with\s+)?lyrics?(?:\s+video)?\s*$", re.I),
    re.compile(r"\s+(?:hd|hq|4k)\s*$", re.I),
]


def clean_text(t):
    """Strip 'Official Video', '[HD]', 'Lyrics', '| channel' and similar noise."""
    t = (t or "").replace("｜", "|")
    for _ in range(3):  # several brackets can stack up
        t = BRACKET_JUNK.sub("", t)
        t = LIVE_BRACKET.sub("", t)
    t = LIVE_TAIL.sub("", t)
    t = OFFICIAL_RE.sub("", t)
    for _ in range(2):
        for r in TAIL_RES:
            t = r.sub("", t)
    if "|" in t:
        first = t.split("|")[0].strip()
        if first:
            t = first
    t = re.sub(r"\s[–—―]\s", " - ", t)
    t = re.sub(r"\(\s*\)|\[\s*\]|\{\s*\}", "", t)
    for q in '"“”„«»':
        t = t.replace(q, "")
    return re.sub(r"\s{2,}", " ", t).strip(" -–—_|:/")


def clean_artist(a):
    a = (a or "").strip()
    vevo = bool(re.search(r"(?i)vevo$", a))
    a = re.sub(r"(?i)\s*-\s*topic$", "", a)
    a = re.sub(r"(?i)\s*vevo$", "", a)
    a = re.sub(r"(?i)\s+(official|music|records|channel)$", "", a)
    if vevo and " " not in a:
        a = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", a)
    return a.strip(" -–—_|")


def _has_marker(s):
    return bool(BRACKET_JUNK.search(s) or LIVE_BRACKET.search(s))


def _flip_title(raw_title, info):
    """True for 'Song (Live) - Artist' style titles where the order is reversed."""
    seg = raw_title.replace("｜", "|").split("|")[0]
    seg = re.sub(r"\s[–—―]\s", " - ", seg)
    m = re.match(r"^(.+?)\s+-\s+(.+)$", seg)
    if not m:
        return False
    left, right = m.group(1), m.group(2)
    lm, rm = _has_marker(left), _has_marker(right)
    if lm != rm:
        return lm          # "(Live)" / "(Official Video)" belongs after the song, not the artist
    up = clean_artist(str(info.get("uploader") or info.get("channel") or "")).lower()
    if up:
        l, r = clean_text(left).lower(), clean_text(right).lower()
        if r == up and l != up:
            return True
    return False


def smart_parts(info):
    """Return (artist, song) for a video: junk removed, split like 'artist - song'."""
    raw_title = info.get("title") or info.get("id") or "audio"
    track = info.get("track")
    artist_meta = info.get("artist") or info.get("creator")
    if isinstance(artist_meta, (list, tuple)):
        artist_meta = ", ".join(artist_meta)
    if info.get("_manual_artist"):
        artist, song = clean_artist(artist_meta), clean_text(track or raw_title)
    elif track and artist_meta:
        artist, song = clean_artist(str(artist_meta)), clean_text(track)
    else:
        t = clean_text(raw_title)
        m = re.match(r"^(.+?)\s+-\s+(.+)$", t)
        if m:
            if _flip_title(raw_title, info):
                artist, song = clean_artist(m.group(2)), m.group(1)
            else:
                artist, song = clean_artist(m.group(1)), m.group(2)
        else:
            if LITE and not artist_meta:
                # Lite never guesses the channel name as the artist, unless you taught it:
                # a channel -> artist rule is saved when you edit tags
                key = str(info.get("uploader") or info.get("channel") or "").strip().lower()
                up = ARTIST_RULES.get(key, "")
            else:
                up = artist_meta or info.get("uploader") or info.get("channel") or ""
            artist, song = clean_artist(str(up)), t
    song = clean_text(song) or clean_text(raw_title) or raw_title
    if artist and song.lower().startswith(artist.lower() + " "):
        song = song[len(artist) + 1:].strip(" -–—") or song
    return artist, song


ARTIST_RULES = {}


def apply_meta(info, meta):
    """Overlay the user's manual tag edits on a copy of the video info."""
    if not meta:
        return info
    info = dict(info)
    if meta.get("title"):
        info["title"] = info["track"] = meta["title"]
    if meta.get("artist"):
        info["artist"] = meta["artist"]
        info["_manual_artist"] = True
    if meta.get("album"):
        info["album"] = meta["album"]
    return info


def build_name(info, clean=True, lower=True):
    """File name (no extension) plus the cleaned (artist, song) for tagging."""
    if clean or info.get("_manual_artist"):  # hand-edited tags always show in the name
        artist, song = smart_parts(info)
        name = f"{artist} - {song}" if artist else song
    else:
        artist, song = "", ""
        name = info.get("track") or info.get("title") or info.get("id") or "audio"
    name = re.sub(r"\s*[/\\]\s*", "-", name)          # AC/DC -> AC-DC (not a look-alike slash)
    name = re.sub(r"\s*:\s*", " - ", name) if ":" in name else name
    name = re.sub(r"[<>\"?*|\x00-\x1f]", "", name)
    name = sanitize_filename(name, restricted=False)
    name = re.sub(r"\s{2,}", " ", name).strip()[:150].strip().rstrip(". ")
    if re.match(r"(?i)^(con|prn|aux|nul|com\d|lpt\d)(\..*)?$", name):  # reserved on Windows
        name += "_"
    if lower:
        name = name.lower()
    return (name or "audio"), artist, song


def extract_urls(text):
    out = []
    for u in URL_RE.findall(text or ""):
        u = u.strip().rstrip(".,;)'\"")
        if not u.lower().startswith("http"):
            u = "https://" + u
        if u not in out:
            out.append(u)
    return out


def parse_time(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        secs = 0.0
        for p in s.split(":"):
            secs = secs * 60 + float(p)
        if not math.isfinite(secs) or secs < 0:
            raise ValueError
        return secs
    except ValueError:
        raise ValueError(tr("Can't read the time '{s}'. Use seconds or mm:ss.", s=s)) from None


def fmt_dur(sec):
    if not sec:
        return ""
    sec = int(sec)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


FRIENDLY = [
    (r"private video", "This video is private."),
    (r"confirm your age|age-restricted|inappropriate for some users", "This video is age-restricted and needs a login."),
    (r"not a bot", "YouTube wants a human check right now. Try again later."),
    (r"members-only|join this channel", "This is a members-only video."),
    (r"not available in your country|blocked it in your country|geo[- ]?(restrict|block)", "This video is blocked in your country."),
    (r"requested format is not available|no video formats|n challenge|js runtime|javascript", "YouTube changed something. Use 'Update engine' and try again."),
    (r"video unavailable|not available|has been removed|deleted|terminated", "This video is unavailable or was removed."),
    (r"urlopen error|getaddrinfo|timed out|network is unreachable|connection reset|name or service|unable to download webpage", "No internet connection (or YouTube can't be reached)."),
    (r"http error 429|too many requests", "YouTube is rate-limiting you. Wait a few minutes and retry."),
    (r"unsupported url", "That link isn't supported."),
    (r"live event|is live|premieres in", "This is a live stream or a premiere that hasn't ended yet."),
    (r"ffmpeg|ffprobe", "Audio conversion failed (ffmpeg problem)."),
]


def friendly(e):
    s = ANSI_RE.sub("", str(e)).replace("ERROR:", "").strip()
    low = s.lower()
    for pat, msg in FRIENDLY:
        if re.search(pat, low):
            return tr(msg)
    return s.splitlines()[0][:160] if s else tr("Unknown error.")


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_artist_rules():
    save_json(ARTIST_FILE, ARTIST_RULES)


def save_json(path, data):
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except Exception:
        pass


ARTIST_RULES.update(load_json(ARTIST_FILE, {}) if LITE else {})


def move_to_trash(path):
    """Recycle Bin on Windows. Elsewhere (tests) a plain delete. Returns True on success."""
    if os.name != "nt":
        try:
            os.remove(path)
            return True
        except OSError:
            return False
    try:
        import ctypes
        from ctypes import wintypes

        class SHFILEOPSTRUCTW(ctypes.Structure):
            _pack_ = 1 if ctypes.sizeof(ctypes.c_void_p) == 4 else 8
            _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT),
                        ("pFrom", wintypes.LPCWSTR), ("pTo", wintypes.LPCWSTR),
                        ("fFlags", ctypes.c_ushort), ("fAnyOperationsAborted", wintypes.BOOL),
                        ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
        op = SHFILEOPSTRUCTW()
        op.hwnd = None
        op.wFunc = 3                         # FO_DELETE
        op.pFrom = os.path.abspath(path) + "\0"
        op.pTo = None
        op.fFlags = 0x40 | 0x10 | 0x400 | 0x4   # ALLOWUNDO | NOCONFIRMATION | NOERRORUI | SILENT
        return ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) == 0 and not os.path.exists(path)
    except Exception:
        return False


def _tokens(name):
    return "".join(sorted(re.findall(r"\w+", os.path.splitext(name)[0].lower())))


AUDIO_EXT = (".mp3", ".m4a", ".flac", ".opus", ".ogg", ".wav", ".aac")


def find_similar(folder, name, final):
    """An existing file whose words match `name` regardless of case, punctuation and word order."""
    want = _tokens(name)
    if not want:
        return None
    try:
        for f in os.listdir(folder):
            full = os.path.join(folder, f)
            if (f.lower().endswith(AUDIO_EXT) and os.path.normcase(full) != os.path.normcase(final)
                    and _tokens(f) == want):
                return f
    except OSError:
        pass
    return None


TRANSIENT = re.compile(r"no internet|timed out|timeout|temporar|connection|unable to download|"
                       r"http error 5|network|try again|reset by peer|resolve", re.I)


def is_transient(e):
    return bool(TRANSIENT.search(str(e)) or TRANSIENT.search(friendly(e)))


def badge_icon(base, text=None, dot=False):
    """Copy of the tray icon with a small counter badge and/or a green 'finished' dot."""
    from PIL import ImageDraw, ImageFont
    im = base.copy().resize((128, 128))
    d = ImageDraw.Draw(im)
    if text:
        try:
            font = ImageFont.truetype("arialbd.ttf", 44)
        except Exception:
            font = ImageFont.load_default()
        w = int(d.textlength(text, font=font)) + 20
        box = (128 - w, 128 - 62, 126, 126)
        d.rounded_rectangle(box, radius=26, fill=(27, 28, 31, 255), outline=(255, 255, 255, 255), width=4)
        d.text(((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), text, fill=(255, 255, 255, 255),
               font=font, anchor="mm")
    if dot:
        d.ellipse((74, 2, 126, 54), fill=(34, 197, 94, 255), outline=(255, 255, 255, 255), width=5)
    return im


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _launch_cmd():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --minimized'
    return f'"{sys.executable}" "{os.path.abspath(__file__)}" --minimized'


def autostart_enabled():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as k:
            winreg.QueryValueEx(k, APP)
        return True
    except Exception:
        return False


def set_autostart(on):
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                winreg.SetValueEx(k, APP, 0, winreg.REG_SZ, _launch_cmd())
            else:
                try:
                    winreg.DeleteValue(k, APP)
                except FileNotFoundError:
                    pass
    except Exception:
        pass


def human_speed(b):
    return f"{b / 1048576:.1f} MB/s" if b >= 1048576 else f"{b / 1024:.0f} kB/s"


def copy_files_to_clipboard(paths):
    """Puts files on the Windows clipboard (paste them into Explorer, a chat, ...)."""
    if os.name != "nt" or not paths:
        return False
    try:
        import ctypes
        import struct
        from ctypes import wintypes
        data = ("\0".join(os.path.abspath(p) for p in paths) + "\0\0").encode("utf-16-le")
        blob = struct.pack("<IiiII", 20, 0, 0, 0, 1) + data      # DROPFILES header, wide chars
        k, u = ctypes.windll.kernel32, ctypes.windll.user32
        k.GlobalAlloc.restype = wintypes.HGLOBAL
        k.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
        k.GlobalLock.restype = ctypes.c_void_p
        k.GlobalLock.argtypes = [wintypes.HGLOBAL]
        k.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
        u.OpenClipboard.argtypes = [wintypes.HWND]
        u.SetClipboardData.argtypes = [wintypes.UINT, wintypes.HANDLE]
        u.SetClipboardData.restype = wintypes.HANDLE
        h = k.GlobalAlloc(0x42, len(blob))                         # MOVEABLE | ZEROINIT
        ptr = k.GlobalLock(h)
        ctypes.memmove(ptr, blob, len(blob))
        k.GlobalUnlock(h)
        if not u.OpenClipboard(None):
            return False
        try:
            u.EmptyClipboard()
            return bool(u.SetClipboardData(15, h))                # CF_HDROP
        finally:
            u.CloseClipboard()
    except Exception:
        return False


def newer_version(tag, current):
    def nums(v):
        return tuple(int(x) for x in re.findall(r"\d+", v)[:3])
    try:
        return nums(tag) > nums(current)
    except Exception:
        return False


def log(msg, exc=None):
    """No log file is kept (kept as a hook for the crash handlers)."""
    return


def install_crash_log():
    def hook(t, e, tb):
        log("uncaught exception", e)
        sys.__excepthook__(t, e, tb)

    def thook(a):
        log(f"uncaught exception in thread {getattr(a.thread, 'name', '?')}", a.exc_value)
    sys.excepthook = hook
    threading.excepthook = thook
    log(f"--- start {APP} v{VERSION} | python {sys.version.split()[0]} | yt-dlp {yt_dlp.version.__version__}"
        f" | {sys.platform}")


def open_path(path):
    try:
        if os.name == "nt":
            os.startfile(path)  # noqa: S606
        elif sys.platform == "darwin":
            subprocess.Popen(["open", path])
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception:
        pass


def reveal_file(path):
    if os.name == "nt" and os.path.exists(path):
        subprocess.Popen(["explorer", "/select,", os.path.normpath(path)])
    else:
        open_path(os.path.dirname(path) or ".")


def get_ffmpeg_dir():
    import imageio_ffmpeg

    src = imageio_ffmpeg.get_ffmpeg_exe()
    folder = os.path.join(DATA_DIR, "ffmpeg")
    os.makedirs(folder, exist_ok=True)
    dst = os.path.join(folder, "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    if not os.path.exists(dst) or os.path.getsize(dst) != os.path.getsize(src):
        shutil.copy2(src, dst)
        try:
            os.chmod(dst, 0o755)
        except OSError:
            pass
    return folder


def find_js_runtime():
    """YouTube needs a JavaScript runtime. Prefer a bundled deno, then PATH."""
    for name in ("deno.exe", "deno"):
        p = res(name)
        if os.path.exists(p):
            return {"deno": {"path": p}}
    for name in ("deno", "node", "bun"):
        p = shutil.which(name)
        if p:
            return {name: {"path": p}}
    return None


class QuietLogger:
    def debug(self, msg): pass
    def info(self, msg): pass
    def warning(self, msg): pass
    def error(self, msg): pass


def base_opts():
    opts = {
        "quiet": True,
        "no_warnings": True,
        "logger": QuietLogger(),
        "noplaylist": True,
        "socket_timeout": 20,
        "retries": 5,
    }
    rt = find_js_runtime()
    if rt:
        opts["js_runtimes"] = rt
    return opts


def _http_get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "YouTubeMP3"})
    return urllib.request.urlopen(req, timeout=timeout).read()


def _pypi_wheel(name, version=None):
    url = (f"https://pypi.org/pypi/{name}/{version}/json" if version
           else f"https://pypi.org/pypi/{name}/json")
    meta = json.loads(_http_get(url).decode())
    wheel = next(u for u in meta["urls"] if u["packagetype"] == "bdist_wheel")
    return meta["info"]["version"], wheel["url"]


def fetch_engine(current):
    """Stage the newest yt-dlp (plus the matching yt-dlp-ejs) for the next start.
    Returns the new version, or None when `current` is already the newest."""
    latest, wheel_url = _pypi_wheel("yt-dlp")
    if vtuple(latest) <= vtuple(current):
        return None
    try:
        staged = open(os.path.join(ENGINE_NEW, "VERSION")).read().strip()
        if vtuple(staged) >= vtuple(latest):
            return latest  # already downloaded, waiting for a restart
    except OSError:
        pass
    tmp = ENGINE_NEW + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    pin = None
    with zipfile.ZipFile(io.BytesIO(_http_get(wheel_url, 120))) as z:
        names = z.namelist()
        for n in names:
            if n.startswith("yt_dlp/"):
                z.extract(n, tmp)
        meta_name = next((n for n in names if n.endswith(".dist-info/METADATA")), None)
        if meta_name:
            m = re.search(r"Requires-Dist:\s*yt-dlp-ejs\s*\(?\s*==\s*([0-9A-Za-z.]+)",
                          z.read(meta_name).decode("utf-8", "ignore"))
            pin = m.group(1) if m else None
    try:  # JS challenge solver scripts; if this fails the bundled copy is used
        try:
            _, ejs_url = _pypi_wheel("yt-dlp-ejs", pin)
        except Exception:  # noqa: BLE001
            _, ejs_url = _pypi_wheel("yt-dlp-ejs")
        with zipfile.ZipFile(io.BytesIO(_http_get(ejs_url, 120))) as z:
            for n in z.namelist():
                if n.startswith("yt_dlp_ejs/"):
                    z.extract(n, tmp)
    except Exception:  # noqa: BLE001
        pass
    with open(os.path.join(tmp, "VERSION"), "w") as f:
        f.write(latest)
    shutil.rmtree(ENGINE_NEW, ignore_errors=True)
    os.rename(tmp, ENGINE_NEW)
    return latest


# ------------------------------------------------------------------ app
import tkinter.font as tkfont


def px(n):
    """Pixels scaled with the Windows display scaling."""
    try:
        return max(1, int(round(n * tk._default_root.winfo_fpixels("1i") / 96)))
    except Exception:
        return n


def _parent_bg(w):
    try:
        return w.cget("bg")
    except tk.TclError:
        pass
    try:
        c = ttk.Style(w).lookup(w.cget("style") or w.winfo_class(), "background")
        if c:
            return c
    except Exception:
        pass
    return BG


def _solid(cv, x1, y1, x2, y2, r, fill, tags):
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    d = 2 * r
    if r < 1:
        cv.create_rectangle(x1, y1, x2, y2, fill=fill, outline=fill, tags=tags)
        return
    cv.create_rectangle(x1 + r, y1, x2 - r, y2, fill=fill, outline=fill, tags=tags)
    cv.create_rectangle(x1, y1 + r, x2, y2 - r, fill=fill, outline=fill, tags=tags)
    for ox, oy in ((x1, y1), (x2 - d, y1), (x1, y2 - d), (x2 - d, y2 - d)):
        cv.create_oval(ox, oy, ox + d, oy + d, fill=fill, outline=fill, tags=tags)


_RR_CACHE = {}


def _rr_photo(w, h, r, fill, outline, bg):
    """Anti-aliased rounded rectangle (drawn big with Pillow, shrunk smoothly)."""
    key = (w, h, r, fill, outline, bg)
    ph = _RR_CACHE.get(key)
    if ph is None:
        from PIL import ImageDraw
        sc = 4 if w * h < 60000 else 2
        im = Image.new("RGB", (w * sc, h * sc), bg)
        d = ImageDraw.Draw(im)
        if outline and outline != fill:
            d.rounded_rectangle((0, 0, w * sc - 1, h * sc - 1), radius=r * sc, fill=outline)
            d.rounded_rectangle((sc, sc, w * sc - 1 - sc, h * sc - 1 - sc), radius=max(0, r - 1) * sc,
                                fill=fill)
        else:
            d.rounded_rectangle((0, 0, w * sc - 1, h * sc - 1), radius=r * sc, fill=fill)
        ph = ImageTk.PhotoImage(im.resize((w, h), Image.LANCZOS))
        if len(_RR_CACHE) > 80:
            _RR_CACHE.clear()          # every canvas keeps its own reference to what it shows
        _RR_CACHE[key] = ph
    return ph


def rrect(cv, x1, y1, x2, y2, r, fill, outline=None, tags=(), aa=True):
    """Rounded rectangle; `outline` is a 1px border."""
    w, h = int(round(x2 - x1)), int(round(y2 - y1))
    if aa and ImageTk is not None and w > 2 and h > 2:
        try:
            ph = _rr_photo(w, h, int(max(0, min(r, w / 2, h / 2))), fill, outline, cv.cget("bg"))
            cv.create_image(x1, y1, anchor="nw", image=ph, tags=tags)
            if not hasattr(cv, "_cur"):
                cv._cur = {}
            cv._cur[str(tags)] = ph
            return
        except Exception:
            pass
    if outline and outline != fill:
        _solid(cv, x1, y1, x2, y2, r, outline, tags)
        _solid(cv, x1 + 1, y1 + 1, x2 - 1, y2 - 1, max(0, r - 1), fill, tags)
    else:
        _solid(cv, x1, y1, x2, y2, r, fill, tags)


class RButton(tk.Canvas):
    """Lite: pill-shaped button with the bits of the ttk.Button API the app uses."""

    def __init__(self, master, text="", command=None, style="TButton", state="normal", **kw):
        super().__init__(master, bg=_parent_bg(master), highlightthickness=0, bd=0, cursor="hand2")
        self._text, self._cmd, self._style, self._state = text, command, style, state
        self._hover = False
        self._font = tkfont.Font(font=("Segoe UI Semibold", 10) if "Accent" in style else
                                 ("Segoe UI", 9) if "Link" in style else FONT)
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", self._click)
        self._layout()

    def _set_hover(self, v):
        self._hover = v
        self._draw()

    def _colors(self):
        st, off, hov = self._style, self._state == "disabled", self._hover
        if "Accent" in st:
            return (PRI_OFF_BG if off else PRI_HOT if hov else PRI_BG), (PRI_OFF_FG if off else PRI_FG)
        if "Danger" in st:
            return (DNG_BG if off or not hov else DNG_HOT), (DIS if off else BAD)
        if "Link" in st:
            return None, (DIS if off else ACC_TXT if hov else MUTED)
        return (PANEL2 if off else HOVER if hov else PANEL2), (DIS if off else FG)

    def _layout(self):
        link = "Link" in self._style
        w = self._font.measure(self._text) + px(8 if link else 36)
        h = px(26 if link else 38 if "Accent" in self._style else 34)
        super().configure(width=w, height=h)
        self._bw, self._bh = w, h
        self._draw()

    def _draw(self):
        self.delete("all")
        fill, fg = self._colors()
        if fill:
            rrect(self, 1, 1, self._bw - 1, self._bh - 1, self._bh / 2, fill=fill, outline=fill)
        self.create_text(self._bw / 2, self._bh / 2, text=self._text, fill=fg, font=self._font)

    def _click(self, e):
        if self._state != "disabled" and 0 <= e.x <= self._bw and 0 <= e.y <= self._bh:
            self.invoke()

    def invoke(self):
        if self._state != "disabled" and self._cmd:
            self._cmd()

    def configure(self, cnf=None, **kw):
        kw = {**(cnf or {}), **kw}
        for k in ("text", "state", "command", "style"):
            if k in kw:
                v = kw.pop(k)
                setattr(self, {"text": "_text", "state": "_state", "command": "_cmd", "style": "_style"}[k], v)
        if kw:
            super().configure(**kw)
        self._layout()
        self.configure_state_cursor()

    config = configure

    def configure_state_cursor(self):
        super().configure(cursor="arrow" if self._state == "disabled" else "hand2")

    def cget(self, key):
        return {"text": self._text, "state": self._state}.get(key) or super().cget(key)


class RChip(tk.Canvas):
    """Lite: on/off pill instead of a checkbox."""

    def __init__(self, master, text="", variable=None, state="normal", **kw):
        super().__init__(master, bg=_parent_bg(master), highlightthickness=0, bd=0, cursor="hand2")
        self._text, self._var, self._state, self._hover = text, variable, state, False
        self._font = tkfont.Font(font=("Segoe UI", 9))
        w, h = self._font.measure(text) + px(30), px(32)
        super().configure(width=w, height=h)
        self._bw, self._bh = w, h
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.bind("<ButtonRelease-1>", lambda e: self.invoke() if 0 <= e.x <= w and 0 <= e.y <= h else None)
        if variable is not None:
            variable.trace_add("write", lambda *a: self._draw())
        self._draw()

    def _set_hover(self, v):
        self._hover = v
        self._draw()

    def _draw(self):
        self.delete("all")
        on = bool(self._var.get()) if self._var is not None else False
        off = self._state == "disabled"
        fill = ACC if on else (HOVER if self._hover and not off else PANEL2)
        fg = CHIP_FG if on else (DIS if off else MUTED)
        rrect(self, 1, 1, self._bw - 1, self._bh - 1, self._bh / 2, fill=fill, outline=fill)
        self.create_text(self._bw / 2, self._bh / 2, text=self._text, fill=fg, font=self._font)

    def invoke(self):
        if self._state != "disabled" and self._var is not None:
            self._var.set(not self._var.get())

    def configure(self, cnf=None, **kw):
        kw = {**(cnf or {}), **kw}
        if "state" in kw:
            self._state = kw.pop("state")
        if "text" in kw:
            self._text = kw.pop("text")
        if kw:
            super().configure(**kw)
        self._draw()

    config = configure


class REntry(tk.Canvas):
    """Lite: text field with rounded corners."""

    def __init__(self, master, textvariable=None, width=20, state=None, **kw):
        h = px(36)
        super().__init__(master, bg=_parent_bg(master), highlightthickness=0, bd=0, height=h)
        f = tkfont.Font(font=FONT)
        super().configure(width=f.measure("0") * width + px(36))
        self.entry = tk.Entry(self, textvariable=textvariable, bd=0, relief="flat", bg=PANEL, fg=FG,
                              insertbackground=FG, highlightthickness=0, font=FONT,
                              disabledbackground=PANEL, disabledforeground=DIS,
                              selectbackground=ACC, selectforeground=CHIP_FG)
        if state:
            self.entry.configure(state=state)
        self._win = self.create_window(px(18), h // 2, window=self.entry, anchor="w")
        self._focus = False
        self.bind("<Configure>", lambda e: self._draw())
        self.entry.bind("<FocusIn>", lambda e: self._set_focus(True), add="+")
        self.entry.bind("<FocusOut>", lambda e: self._set_focus(False), add="+")

    def _set_focus(self, v):
        self._focus = v
        self._draw()

    def _draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("bg")
        col = ACC if self._focus else LINE
        rrect(self, 0, 0, w, h, h / 2, fill=PANEL, outline=col, tags="bg")
        self.tag_lower("bg")
        self.itemconfigure(self._win, width=max(10, w - px(36)))

    def get(self):
        return self.entry.get()

    def insert(self, *a):
        return self.entry.insert(*a)

    def delete(self, *a):
        if a and a[0] == "bg" or a == ("all",):
            return super().delete(*a)
        return self.entry.delete(*a)

    def focus_set(self):
        self.entry.focus_set()

    def selection_range(self, *a):
        self.entry.selection_range(*a)

    def configure(self, cnf=None, **kw):
        kw = {**(cnf or {}), **kw}
        if "state" in kw:
            self.entry.configure(state=kw.pop("state"))
        if "textvariable" in kw:
            self.entry.configure(textvariable=kw.pop("textvariable"))
        if kw:
            super().configure(**kw)

    config = configure


class RBar(tk.Canvas):
    """Lite: slim rounded progress bar."""

    def __init__(self, master, maximum=100, **kw):
        super().__init__(master, bg=_parent_bg(master), highlightthickness=0, bd=0, height=px(8))
        self._max, self._val = maximum, 0
        self.bind("<Configure>", lambda e: self._draw())

    def _draw(self):
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("all")
        rrect(self, 0, 0, w, h, h / 2, fill=PANEL2, outline=PANEL2, aa=False)
        fw = int(w * max(0, min(self._val, self._max)) / self._max)
        if fw > 0:
            rrect(self, 0, 0, max(fw, h), h, h / 2, fill=ACC, outline=ACC, aa=False)

    def configure(self, cnf=None, **kw):
        kw = {**(cnf or {}), **kw}
        if "value" in kw:
            self._val = kw.pop("value")
        if "maximum" in kw:
            self._max = kw.pop("maximum")
        if kw:
            super().configure(**kw)
        self._draw()

    config = configure


class RCard(tk.Canvas):
    """Lite: rounded white card; put children into .inner"""

    def __init__(self, master, fill=None, radius=18, pad=8):
        super().__init__(master, bg=_parent_bg(master), highlightthickness=0, bd=0)
        self._fill, self._r, self._pad = fill or PANEL, px(radius), px(pad)
        self.inner = tk.Frame(self, bg=self._fill)
        self._win = self.create_window(self._pad, self._pad, window=self.inner, anchor="nw")
        self.bind("<Configure>", self._draw)

    def _draw(self, e=None):
        w, h = self.winfo_width(), self.winfo_height()
        self.delete("bg")
        rrect(self, 0, 0, w, h, self._r, fill=self._fill, outline=LINE, tags="bg")
        self.tag_lower("bg")
        self.itemconfigure(self._win, width=max(10, w - 2 * self._pad), height=max(10, h - 2 * self._pad))


Button = RButton if LITE else ttk.Button
Entry = REntry if LITE else ttk.Entry
Check = RChip if LITE else ttk.Checkbutton
Bar = RBar if LITE else ttk.Progressbar


class SegTabs(ttk.Frame):
    """Lite: a segmented pill switcher with the small slice of the Notebook API the app uses."""

    def __init__(self, master):
        super().__init__(master)
        self.bar = tk.Frame(self, bg=PANEL2, padx=3, pady=3)
        self.bar.pack(anchor="w")
        self.body = ttk.Frame(self)
        self.body.pack(fill="both", expand=True)
        self.body.grid_rowconfigure(0, weight=1)
        self.body.grid_columnconfigure(0, weight=1)
        self.pages, self.pills, self.cur = [], [], -1

    def add(self, frame, text=""):
        frame.master = self.body
        i = len(self.pages)
        lab = tk.Label(self.bar, text=text, font=("Segoe UI Semibold", 10), padx=18, pady=5,
                       cursor="hand2", bd=0)
        lab.pack(side="left")
        lab.bind("<Button-1>", lambda e, i=i: self.select(i))
        self.pages.append(frame)
        self.pills.append(lab)
        frame.grid(in_=self.body, row=0, column=0, sticky="nsew")
        self.select(0 if self.cur < 0 else self.cur)

    def select(self, i=None):
        if i is None:
            return self.pages[self.cur] if self.cur >= 0 else ""
        if isinstance(i, str):
            i = self.pages.index(self.nametowidget(i))
        self.cur = i
        self.pages[i].tkraise()
        for k, lab in enumerate(self.pills):
            on = k == i
            lab.configure(bg=PANEL if on else PANEL2, fg=FG if on else MUTED)

    def tab(self, i, option=None, **kw):
        if "text" in kw:
            self.pills[i].configure(text=kw["text"])
        return self.pills[i].cget("text") if option == "text" else None

    def index(self, what):
        return len(self.pages) if what == "end" else self.cur


class App(BaseTk):
    def __init__(self):
        super().__init__()
        self.cfg = dict(DEFAULTS)
        self.cfg.update(load_json(SETTINGS_FILE, {}))
        if LITE:
            self.cfg.update(format="mp3", normalize=False, watch=True,
                            queue_only=False, tray=True, sound=False, auto_update=True)
            if str(self.cfg.get("quality")) not in QUALITIES:
                self.cfg["quality"] = "192"
        self.history = load_json(HISTORY_FILE, [])
        self.items = {}          # iid -> dict
        self.counter = 0
        self.cancel = threading.Event()
        self.worker = None
        self.thumb_cache = {}
        install_crash_log()
        try:  # leftovers of a crashed/forced-quit download
            _t = os.path.join(DATA_DIR, "tmp")
            for _d in (os.listdir(_t) if os.path.isdir(_t) else []):
                _p = os.path.join(_t, _d)
                if time.time() - os.path.getmtime(_p) > 6 * 3600:   # not a running download
                    shutil.rmtree(_p, ignore_errors=True)
        except Exception:
            pass
        self._recent = {}          # url -> time it was last added (double-copy guard)
        self._undo = []            # removed rows, for Ctrl+Z
        self._flash_until = 0
        self._tray_state = None
        self.v_hsearch = tk.StringVar()
        self.hsort = (None, False)
        self.pending_trim = {}     # url -> (t0, t1) for songs re-queued from History
        self.pending_replace = {}  # url -> old file to replace
        self.pending = {}          # Lite: url -> placeholder row while it is being looked up
        self._photo = None
        self._last_clip = ""
        self._resolving = 0
        self._q = queue.Queue()
        self._tray = None
        self._last_watch = None
        self.running = False
        self.watch_paused = False

        self.title(tr("YouTube to MP3"))
        try:
            self.geometry(self.cfg["geometry"])
        except tk.TclError:
            self.geometry(DEFAULTS["geometry"])
        self.minsize(780, 760)
        self.configure(bg=BG)
        self._icons()
        self._theme()
        self._build()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.bind("<FocusIn>", lambda e: self.check_clipboard())
        if LITE:
            self.bind("<Control-v>", lambda e: self.paste_add())
        self.after(50, self._pump)
        self._reset_watch()
        self.after(1000, self._watch_tick)
        if self.v_autoupd.get():
            self.after(4000, lambda: self.update_engine(silent=True))
        self.after(150, self._dark_titlebar)
        self.after(300, self.check_clipboard)
        self.refresh_history()
        self.update_format_state()

    # ---------- look
    def _icons(self):
        try:
            self._icon = tk.PhotoImage(file=res("icon.png"))
            self.iconphoto(True, self._icon)
        except Exception:
            self._icon = None
        if os.name == "nt":
            try:
                self.iconbitmap(res("icon.ico"))
            except Exception:
                pass
        try:
            self._logo = tk.PhotoImage(file=res("logo_64.png"))
        except Exception:
            self._logo = None

    def _dark_titlebar(self):
        if os.name != "nt":
            return
        try:
            import ctypes
            hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
            val = ctypes.c_int(1 if TITLEBAR_DARK else 0)
            for attr in (20, 19):
                if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                        hwnd, attr, ctypes.byref(val), ctypes.sizeof(val)) == 0:
                    break
        except Exception:
            pass

    def _theme(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", background=BG, foreground=FG, fieldbackground=PANEL,
                    bordercolor=LINE, lightcolor=PANEL, darkcolor=PANEL,
                    troughcolor=PANEL, focuscolor=BG, font=FONT)
        s.configure("TFrame", background=BG)
        s.configure("Card.TFrame", background=PANEL)
        s.configure("TLabel", background=BG, foreground=FG)
        s.configure("Card.TLabel", background=PANEL, foreground=FG)
        s.configure("Muted.TLabel", background=BG, foreground=MUTED)
        s.configure("CardMuted.TLabel", background=PANEL, foreground=MUTED)
        s.configure("Title.TLabel", font=("Segoe UI Semibold", 17))
        s.configure("Name.TLabel", background=PANEL, font=("Segoe UI Semibold", 11))
        s.configure("TButton", background=PANEL2, foreground=FG, borderwidth=1,
                    padding=(12, 6), relief="flat")
        s.map("TButton", background=[("active", HOVER), ("disabled", PANEL)],
              foreground=[("disabled", DIS)])
        s.configure("Accent.TButton", background=PRI_BG, foreground=PRI_FG,
                    font=("Segoe UI Semibold", 10), bordercolor=PRI_BG)
        s.map("Accent.TButton", background=[("active", PRI_HOT), ("disabled", PRI_OFF_BG)],
              foreground=[("disabled", PRI_OFF_FG)], bordercolor=[("disabled", PRI_OFF_BG)])
        s.configure("Danger.TButton", background=DNG_BG, foreground=BAD, bordercolor=DNG_LINE)
        s.map("Danger.TButton", background=[("active", DNG_HOT), ("disabled", DNG_BG)],
              foreground=[("disabled", DIS)])
        s.configure("Link.TButton", background=BG, foreground=MUTED, borderwidth=0,
                    padding=(8, 4), relief="flat", font=("Segoe UI", 9))
        s.map("Link.TButton", background=[("active", BG), ("disabled", BG)],
              foreground=[("active", ACC_TXT), ("disabled", DIS)])
        s.configure("TEntry", fieldbackground=PANEL, foreground=FG, insertcolor=FG,
                    bordercolor=LINE, padding=6)
        s.map("TEntry", bordercolor=[("focus", ACC)])
        s.configure("TCombobox", fieldbackground=PANEL, background=PANEL2, foreground=FG,
                    arrowcolor=MUTED, bordercolor=LINE, padding=4)
        s.map("TCombobox", fieldbackground=[("readonly", PANEL), ("disabled", BG)],
              foreground=[("disabled", DIS)], bordercolor=[("focus", ACC)])
        self.option_add("*TCombobox*Listbox.background", PANEL)
        self.option_add("*TCombobox*Listbox.foreground", FG)
        self.option_add("*TCombobox*Listbox.selectBackground", ACC)
        self.option_add("*TCombobox*Listbox.selectForeground", CHIP_FG)
        s.configure("TCheckbutton", background=BG, foreground=FG, indicatorcolor=PANEL,
                    indicatorbackground=PANEL, bordercolor=LINE)
        s.map("TCheckbutton",
              indicatorcolor=[("selected", ACC), ("active", PANEL2)],
              indicatorbackground=[("selected", ACC), ("active", PANEL2)],
              background=[("active", BG)], foreground=[("disabled", DIS)])
        # Lite: options are toggle chips instead of checkboxes
        s.configure("Chip.Toolbutton", background=PANEL2, foreground=MUTED, borderwidth=0,
                    padding=(13, 6), relief="flat", focuscolor=PANEL2, font=("Segoe UI", 9))
        s.map("Chip.Toolbutton",
              background=[("selected", ACC), ("active", HOVER), ("disabled", BG)],
              foreground=[("selected", CHIP_FG), ("disabled", DIS)])
        s.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0),
                    lightcolor=BG, darkcolor=BG, bordercolor=BG)
        s.configure("TNotebook.Tab", background=BG, foreground=MUTED, padding=(18, 9),
                    borderwidth=0, lightcolor=BG, darkcolor=BG, bordercolor=BG)
        s.map("TNotebook.Tab", foreground=[("selected", ACC_TXT)], background=[("selected", BG)])
        s.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG,
                    rowheight=36 if LITE else 28, borderwidth=0)
        s.configure("Treeview.Heading", background=PANEL2, foreground=MUTED, borderwidth=0,
                    relief="flat", padding=6)
        s.map("Treeview", background=[("selected", SEL)],
              foreground=[] if LITE else [("selected", FG)])
        s.map("Treeview.Heading", background=[("active", PANEL2)])
        s.configure("Horizontal.TProgressbar", background=ACC, troughcolor=PANEL2 if LITE else PANEL,
                    borderwidth=0, thickness=4 if LITE else 6, lightcolor=ACC, darkcolor=ACC)
        s.configure("Vertical.TScrollbar", background=PANEL2, troughcolor=BG,
                    arrowcolor=MUTED, bordercolor=BG, lightcolor=PANEL2, darkcolor=PANEL2)
        s.map("Vertical.TScrollbar", background=[("active", SB_HOT)])
        if LITE:
            s.layout("Vertical.TScrollbar", [("Vertical.Scrollbar.trough", {"sticky": "ns", "children": [
                ("Vertical.Scrollbar.thumb", {"expand": "1", "sticky": "nswe"})]})])
            s.configure("Vertical.TScrollbar", background=LINE, troughcolor=PANEL, width=px(8),
                        bordercolor=PANEL, lightcolor=LINE, darkcolor=LINE, relief="flat")
            s.configure("Treeview.Heading", background=PANEL, foreground=MUTED, padding=(10, 8),
                        font=("Segoe UI Semibold", 9), relief="flat", borderwidth=0)
            s.map("Treeview.Heading", background=[("active", PANEL)])
            s.configure("Treeview", background=PANEL, fieldbackground=PANEL, rowheight=px(40),
                        bordercolor=PANEL, lightcolor=PANEL, darkcolor=PANEL)

    # ---------- layout
    def _build(self):
        root = ttk.Frame(self)
        root.pack(fill="both", expand=True, padx=16, pady=(14, 10))

        head = ttk.Frame(root)
        if not LITE:               # Lite is just the download list: no header
            head.pack(fill="x")
        if self._logo:
            ttk.Label(head, image=self._logo).pack(side="left", padx=(0, 12))
        box = ttk.Frame(head)
        box.pack(side="left")
        if LITE:
            trow = ttk.Frame(box)
            trow.pack(anchor="w")
            ttk.Label(trow, text=tr("YouTube to MP3"), style="Title.TLabel").pack(side="left")
        else:
            ttk.Label(box, text=tr("YouTube to MP3"), style="Title.TLabel").pack(anchor="w")
        self.sub = ttk.Label(box, text=tr("Paste a link. Get the audio."), style="Muted.TLabel")
        self.sub.pack(anchor="w")

        foot = ttk.Frame(root)
        foot.pack(side="bottom", fill="x", pady=(8, 0))
        self.engine_lbl = ttk.Label(foot, text=f"yt-dlp {yt_dlp.version.__version__}",
                                    style="Muted.TLabel")
        self.engine_lbl.pack(side="left")
        if LITE:
            ttk.Label(foot, text=f"v{VERSION}", style="Muted.TLabel").pack(side="left", padx=(10, 0))
            self.upd_note = ttk.Label(foot, text="", foreground=ACC_TXT, cursor="hand2")
            self.upd_note.pack(side="left", padx=(10, 0))
            self.after(6000, self.check_release)
        fstyle = "Link.TButton" if LITE else "TButton"
        self.upd_btn = Button(foot, text=tr("Update engine"), command=self.update_engine,
                                  style=fstyle)
        self.upd_btn.pack(side="right")
        if LITE:
            self.qual_btn = Button(foot, text="", style=fstyle, command=self.quality_menu)
            self.qual_btn.pack(side="right", padx=(0, 4))
            self.rate_btn = Button(foot, text="", style=fstyle, command=self.rate_menu)
            self.rate_btn.pack(side="right", padx=(0, 4))
            self.hist_btn = Button(foot, text=tr("History"), style=fstyle,
                                       command=self.toggle_history)
            self.hist_btn.pack(side="right", padx=(0, 4))
        Button(foot, text=tr("Test setup"), command=self.run_selfcheck,
                   style=fstyle).pack(side="right", padx=(0, 4 if LITE else 8))

        nb = SegTabs(root) if LITE else ttk.Notebook(root)
        nb.pack(fill="both", expand=True, pady=(0 if LITE else 10, 0))
        if LITE:
            nb.bar.pack_forget()   # switching happens through the footer link
        self.nb = nb
        main = ttk.Frame(nb, padding=(0, 12, 0, 0))
        hist = ttk.Frame(nb, padding=(0, 12, 0, 0))
        nb.add(main, text=tr("Download"))
        nb.add(hist, text=tr("History"))
        sett = ttk.Frame(nb, padding=(0, 16, 0, 0))
        if not LITE:
            nb.add(sett, text=tr("Settings"))
        self._build_main(main)
        self._build_history(hist)
        if not LITE:
            self._build_settings(sett)

    def _build_main(self, f):
        # input row
        row = ttk.Frame(f)
        if not LITE:               # links arrive by themselves (clipboard watcher); no input row
            row.pack(fill="x")
        self.url = Entry(row)
        self.url.pack(side="left", fill="x", expand=True, ipady=3)
        self.url.bind("<Return>", lambda e: self.add_from_entry())
        Button(row, text=tr("Paste"), command=self.paste_add).pack(side="left", padx=(8, 0))
        Button(row, text=tr("Add"), command=self.add_from_entry).pack(side="left", padx=(8, 0))
        hint = tr("Paste one or many links. ")
        hint += tr("You can also drop links or a .txt file here.") if HAVE_DND else ""
        if not LITE:
            ttk.Label(f, text=hint, style="Muted.TLabel").pack(anchor="w", pady=(4, 8))
        if HAVE_DND:
            for w in (self.url, f):
                try:
                    w.drop_target_register(DND_FILES, DND_TEXT)
                    w.dnd_bind("<<Drop>>", self.on_drop)
                except Exception:
                    pass

        self.bar = Bar(f, maximum=100)
        self.bar.pack(side="bottom", fill="x", pady=(10, 0))
        # actions
        act = ttk.Frame(f)
        if not LITE:
            act.pack(side="bottom", fill="x", pady=(12, 0))
        self.go_btn = Button(act, text=tr("Download all"), style="Accent.TButton", command=self.start)
        if not LITE:               # Lite downloads by itself; no "Download all"
            self.go_btn.pack(side="left", ipadx=10, ipady=2)
        self.cancel_btn = Button(act, text=tr("Cancel"), style="Danger.TButton",
                                     command=self.cancel_run, state="disabled")
        if LITE:                   # status sits on top of the list; Remove doubles as cancel
            self.status = ttk.Label(f, text=tr("Ready"), style="Muted.TLabel")
            self.status.pack(side="top", anchor="w", pady=(0, 8))
        else:
            self.cancel_btn.pack(side="left", padx=8)
            self.status = ttk.Label(act, text=tr("Ready"), style="Muted.TLabel")
            self.status.pack(side="left", padx=10)

        # preview card
        card = ttk.Frame(f, style="Card.TFrame", padding=10)
        self.card = card
        if not LITE:
            card.pack(fill="x")
        self.thumb_lbl = tk.Label(card, bg=PANEL, width=16 if LITE else 20, height=4 if LITE else 5, text="",
                                  fg=MUTED)
        self.thumb_lbl.pack(side="left", padx=(0, 12))
        info = ttk.Frame(card, style="Card.TFrame")
        info.pack(side="left", fill="both", expand=True)
        self.pv_title = ttk.Label(info, text=tr("Nothing selected"), style="Name.TLabel",
                                  wraplength=520, justify="left")
        self.pv_title.pack(anchor="w")
        self.pv_meta = ttk.Label(info, text=tr("Add a link to see its title and thumbnail."),
                                 style="CardMuted.TLabel")
        self.pv_meta.pack(anchor="w", pady=(4, 0))
        self.pv_name = ttk.Label(info, text="", style="CardMuted.TLabel", foreground=ACC_TXT,
                                 wraplength=520, justify="left")
        self.pv_name.pack(anchor="w", pady=(4, 0))

        # queue
        if LITE:
            qcard = RCard(f)
            qcard.pack(fill="both", expand=True, pady=(0, 10))
            qf = qcard.inner
        else:
            qf = ttk.Frame(f)
            qf.pack(fill="both", expand=True, pady=(10, 0))
        self.qf = qf
        self.tree = ttk.Treeview(qf, columns=("dur", "status"), show="tree headings",
                                 selectmode="extended", height=3)
        self.tree.heading("#0", text=tr("Title") if LITE else tr("Queue"), anchor="w")
        self.tree.heading("dur", text=tr("Length"), anchor="e" if LITE else "center")
        self.tree.heading("status", text=tr("Status"), anchor="w" if LITE else "center")
        self.tree.column("#0", width=380, stretch=True)
        self.tree.column("dur", width=70, anchor="e", stretch=False)
        self.tree.column("status", width=300 if LITE else 190, stretch=False, anchor="w")
        sb = ttk.Scrollbar(qf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self.tree.bind("<<TreeviewSelect>>", lambda e: self.show_selected())
        self.tree.bind("<Delete>", lambda e: self.remove_selected())
        if LITE:
            self.tree.bind("<Control-z>", lambda e: self.undo_remove())
            self.tree.bind("<Control-c>", lambda e: self.copy_selected())
            self.tree.bind("<Return>", lambda e: self.on_row_double())
        self.tree.bind("<Double-1>", self.on_row_double)
        if LITE:
            self.tree.bind("<Button-3>", self.queue_menu)
        if LITE:
            self._setup_list_extras(qf)
        self.tree.tag_configure("bad", foreground=BAD)
        self.tree.tag_configure("good", foreground=GOOD)
        self.tree.tag_configure("busy", foreground=BUSY if LITE else FG)

        qb = ttk.Frame(f)
        qb.pack(fill="x", pady=(6, 0))
        Button(qb, text=tr("Remove"), command=self.remove_selected).pack(side="left")
        Button(qb, text=tr("Clear finished"), command=self.clear_finished).pack(side="left", padx=6)
        Button(qb, text=tr("Clear all"), command=self.clear_all).pack(side="left")
        Button(qb, text=tr("Edit tags"), command=self.edit_tags).pack(side="right")

        # options
        opt = ttk.Frame(f)
        opt.pack(fill="x", pady=(12, 0))
        self.v_folder = tk.StringVar(value=self.cfg["folder"])
        self.v_format = tk.StringVar(value=self.cfg["format"])
        self.v_quality = tk.StringVar(value=self.cfg["quality"])
        self.v_playlist = tk.BooleanVar(value=self.cfg["playlist"])
        self.v_clean = tk.BooleanVar(value=self.cfg["clean"])
        self.v_lower = tk.BooleanVar(value=self.cfg["lowercase"])
        self.v_cover = tk.BooleanVar(value=self.cfg["cover"])
        self.v_skip = tk.BooleanVar(value=self.cfg["skip"])
        self.v_rate = tk.IntVar(value=int(self.cfg.get("rate", 0) or 0))
        if LITE:
            self._refresh_footer_opts()
        self.v_artistdir = tk.BooleanVar(value=self.cfg.get("artist_dirs", False))
        self.v_sound = tk.BooleanVar(value=self.cfg["sound"])
        self.v_start = tk.StringVar(value=self.cfg["start"])
        self.v_end = tk.StringVar(value=self.cfg["end"])
        self.v_vquality = tk.StringVar(value=self.cfg["vquality"])
        self.v_norm = tk.BooleanVar(value=self.cfg["normalize"])
        for _v in (self.v_clean, self.v_lower, self.v_format):
            _v.trace_add("write", lambda *a: self.show_selected())
        self.v_watch = tk.BooleanVar(value=self.cfg["watch"])
        self.v_queueonly = tk.BooleanVar(value=self.cfg["queue_only"])
        self.v_tray = tk.BooleanVar(value=self.cfg["tray"])
        self.v_autoupd = tk.BooleanVar(value=self.cfg["auto_update"])

        r1 = ttk.Frame(opt)
        r1.pack(fill="x")
        ttk.Label(r1, text=tr("Save to")).pack(side="left")
        Entry(r1, textvariable=self.v_folder).pack(side="left", fill="x", expand=True, padx=8)
        Button(r1, text=tr("Browse"), command=self.browse).pack(side="left")
        Button(r1, text=tr("Open folder"), command=self.open_folder).pack(side="left", padx=(6, 0))

        r2 = ttk.Frame(opt)
        r2.pack(fill="x", pady=(8, 0))
        r2f = ttk.Frame(r2)          # format + quality: hidden in Lite (always MP3, 192 kbps)
        if not LITE:
            r2f.pack(side="left")
        ttk.Label(r2f, text=tr("Format")).pack(side="left")
        fc = ttk.Combobox(r2f, textvariable=self.v_format, values=FORMATS, width=6, state="readonly")
        fc.pack(side="left", padx=(6, 14))
        fc.bind("<<ComboboxSelected>>", lambda e: self.update_format_state())
        self.qlabel = ttk.Label(r2f, text=tr("Quality (kbps)"))
        self.qlabel.pack(side="left")
        self.qc = ttk.Combobox(r2f, textvariable=self.v_quality, values=QUALITIES, width=6,
                               state="readonly")
        self.qc.pack(side="left", padx=(6, 14))
        ttk.Label(r2, text=tr("Trim from")).pack(side="left")
        Entry(r2, textvariable=self.v_start, width=8).pack(side="left", padx=(6, 6))
        ttk.Label(r2, text=tr("to")).pack(side="left")
        Entry(r2, textvariable=self.v_end, width=8).pack(side="left", padx=(6, 6))
        ttk.Label(r2, text=tr("(mm:ss, optional)"), style="Muted.TLabel").pack(side="left")

        r3 = ttk.Frame(opt)
        r3.pack(fill="x", pady=(8, 0))
        for text, var in (("Whole playlist", self.v_playlist),
                          ("Clean names", self.v_clean),
                          ("Lowercase", self.v_lower),
                          ("Cover art", self.v_cover),
                          ("Skip existing", self.v_skip),
                          ("Artist folders", self.v_artistdir),
                          ("Normalize volume", self.v_norm)):
            if var is self.v_artistdir and not LITE:
                continue
            cb = Check(r3, text=tr(text), variable=var,
                                 style="Chip.Toolbutton" if LITE else "TCheckbutton")
            if var is self.v_norm:
                self.norm_cb = cb
                if LITE:
                    continue
            cb.pack(side="left", padx=(0, 6 if LITE else 10))

    def _build_history(self, f):
        if LITE:
            srow = ttk.Frame(f)
            srow.pack(fill="x", pady=(0, 8))
            ttk.Label(srow, text=tr("Search history")).pack(side="left", padx=(2, 8))
            Entry(srow, textvariable=self.v_hsearch, width=30).pack(side="left", fill="x", expand=True)
            self.v_hsearch.trace_add("write", lambda *a: self.refresh_history())
            hcard = RCard(f)
            hcard.pack(fill="both", expand=True)
            hf = hcard.inner
        else:
            hf = ttk.Frame(f)
            hf.pack(fill="both", expand=True)
        self.htree = ttk.Treeview(hf, columns=("fmt", "when"), show="tree headings",
                                  selectmode="extended")
        for col, label in (("#0", "Title"), ("fmt", "Format"), ("when", "Downloaded")):
            self.htree.heading(col, text=tr(label),
                               command=(lambda c=col: self.sort_hist(c)) if LITE else "")
        self.htree.column("#0", width=420, stretch=True)
        self.htree.column("fmt", width=70, stretch=False, anchor="center")
        self.htree.column("when", width=150, stretch=False)
        sb = ttk.Scrollbar(hf, orient="vertical", command=self.htree.yview)
        self.htree.configure(yscrollcommand=sb.set)
        self.htree.pack(side="left", fill="both", expand=True)
        sb.pack(side="left", fill="y")
        self.htree.bind("<Double-1>", lambda e: self.hist_show())
        if LITE:
            self.htree.bind("<Button-3>", self.hist_menu)
        b = ttk.Frame(f)
        b.pack(fill="x", pady=(8, 0))
        Button(b, text=tr("Show file"), command=self.hist_show).pack(side="left")
        Button(b, text=tr("Download again"), command=self.hist_again).pack(side="left", padx=6)
        Button(b, text=tr("Remove from list"), command=self.hist_remove).pack(side="left")
        Button(b, text=tr("Clear history"), command=self.hist_clear).pack(side="left", padx=6)

    # ---------- settings
    def collect_cfg(self):
        return {
            "folder": self.v_folder.get().strip(),
            "format": self.v_format.get(),
            "quality": self.v_quality.get(),
            "playlist": self.v_playlist.get(),
            "clean": self.v_clean.get(),
            "lowercase": self.v_lower.get(),
            "cover": self.v_cover.get(),
            "skip": self.v_skip.get(),
            "rate": self.v_rate.get(),
            "artist_dirs": self.v_artistdir.get(),
            "sound": self.v_sound.get(),
            "start": self.v_start.get().strip(),
            "end": self.v_end.get().strip(),
            "vquality": self.v_vquality.get(),
            "normalize": self.v_norm.get(),
            "watch": self.v_watch.get(),
            "queue_only": self.v_queueonly.get(),
            "tray": self.v_tray.get(),
            "auto_update": self.v_autoupd.get(),
        }

    def save_settings(self):
        data = self.collect_cfg()
        if self.state() == "normal":  # a hidden or minimized window reports junk sizes
            self.cfg["geometry"] = f"{self.winfo_width()}x{self.winfo_height()}"
        data["geometry"] = self.cfg.get("geometry", DEFAULTS["geometry"])
        save_json(SETTINGS_FILE, data)

    def on_close(self):
        if self.v_tray.get() and pystray is not None and Image is not None:
            try:
                self.hide_to_tray()
                return
            except Exception:
                self._tray = None
        self.quit_app(ask=True)

    def quit_app(self, ask=False):
        if self.running:
            if ask and not messagebox.askyesno(tr("YouTube to MP3"), tr("A download is running. Quit anyway?")):
                return
            self.cancel.set()
        self.save_settings()
        self.stop_tray()
        self.destroy()

    # ---------- tray
    def hide_to_tray(self):
        self.save_settings()
        img = Image.open(res("icon.png"))
        self._tray_base = img.convert("RGBA")
        items = [pystray.MenuItem(tr("Show"), lambda icon, item: self.ui(self.show_from_tray), default=True)]
        if LITE:
            items.append(pystray.MenuItem(tr("Open music folder"), lambda icon, item: self.ui(self.open_folder)))
            items.append(pystray.MenuItem(
                tr("Pause link watching"), lambda icon, item: self.ui(self.toggle_pause),
                checked=lambda item: self.watch_paused))
            if os.name == "nt":
                items.append(pystray.MenuItem(
                    tr("Start with Windows"), lambda icon, item: self.ui(self.toggle_autostart),
                    checked=lambda item: autostart_enabled()))
        items.append(pystray.MenuItem(tr("Quit"), lambda icon, item: self.ui(self.quit_app)))
        menu = pystray.Menu(*items)
        self._tray = pystray.Icon(APP, img, tr("YouTube to MP3"), menu)
        self._tray.run_detached()
        self.withdraw()

    def check_release(self):
        url = os.environ.get("YTMP3_RELEASE_URL") or (
            f"https://api.github.com/repos/{REPO}/releases/latest" if REPO else "")
        if not url:
            return

        def work():
            try:
                req = urllib.request.Request(url, headers={"User-Agent": APP})
                with urllib.request.urlopen(req, timeout=10) as r:
                    j = json.load(r)
                tag, page = str(j.get("tag_name", "")), j.get("html_url") or f"https://github.com/{REPO}/releases"
                if tag and newer_version(tag, VERSION):
                    self.ui(self.show_update, tag, page)
            except Exception:
                pass
        threading.Thread(target=work, daemon=True).start()

    def show_update(self, tag, page):
        import webbrowser
        self.upd_note.configure(text=tr("New version: {v}", v=tag))
        self.upd_note.bind("<Button-1>", lambda e: webbrowser.open(page))

    def report_callback_exception(self, exc, val, tb):
        log("error in the user interface", val)
        super().report_callback_exception(exc, val, tb)

    # ---------- footer "More" menu (Lite)
    RATES = ((0, "Unlimited"), (512000, "500 kB/s"), (1048576, "1 MB/s"),
             (2097152, "2 MB/s"), (5242880, "5 MB/s"))

    def _refresh_footer_opts(self):
        rate = dict(self.RATES).get(self.v_rate.get(), "")
        rate = tr(rate) if rate == "Unlimited" else rate
        self.rate_btn.configure(text=f"{tr('Speed limit')}: {rate}")
        self.qual_btn.configure(text=f"{tr('Quality')}: {self.v_quality.get()} kbps")

    def _pop_above(self, btn, build):
        m = self._menu()
        build(m)
        try:
            m.update_idletasks()   # the footer is at the bottom: open the menu upwards
            m.tk_popup(btn.winfo_rootx(), max(0, btn.winfo_rooty() - m.winfo_reqheight()))
        finally:
            m.grab_release()

    def rate_menu(self):
        def build(m):
            for val, label in self.RATES:
                m.add_radiobutton(label=tr(label) if val == 0 else label, variable=self.v_rate, value=val,
                                  command=self._after_opt)
        self._pop_above(self.rate_btn, build)

    def quality_menu(self):
        def build(m):
            for q in QUALITIES:
                m.add_radiobutton(label=f"{q} kbps", variable=self.v_quality, value=q,
                                  command=self._after_opt)
        self._pop_above(self.qual_btn, build)

    def _after_opt(self):
        self._refresh_footer_opts()
        self.save_settings()

    def toggle_pause(self):
        self.watch_paused = not self.watch_paused
        self._reset_watch()          # links copied while paused are not picked up afterwards
        if self._tray is not None:
            try:
                self._tray.title = tr("YouTube to MP3") + (" ⏸" if self.watch_paused else "")
                self._tray.update_menu()
            except Exception:
                pass

    def toggle_autostart(self):
        set_autostart(not autostart_enabled())
        if self._tray is not None:
            try:
                self._tray.update_menu()
            except Exception:
                pass

    def tray_progress(self, done, total):
        """Lite: shows 'done/total' on the tray icon and in its tooltip while the window is hidden."""
        self._tray_state = (done, total) if done < total else None
        self._tray_refresh()
        if self._tray is not None:
            try:
                self._tray.title = f"{tr('YouTube to MP3')}: {done}/{total}"
            except Exception:
                pass

    def tray_flash(self):
        """A finished song makes the tray icon show a green dot for a moment (no sound, no popup)."""
        self._flash_until = time.time() + 3
        self._tray_refresh()
        self.after(3100, self._tray_refresh)

    def _tray_refresh(self):
        if self._tray is None or Image is None:
            return
        try:
            st = self._tray_state
            flash = time.time() < self._flash_until
            if st or flash:
                self._tray.icon = badge_icon(self._tray_base, f"{st[0]}/{st[1]}" if st else None, flash)
            else:
                self._tray.icon = self._tray_base
        except Exception:
            pass

    def stop_tray(self):
        if self._tray is not None:
            try:
                self._tray.stop()
            except Exception:
                pass
            self._tray = None

    def show_from_tray(self):
        self.stop_tray()
        self.deiconify()
        self.lift()
        self.focus_force()

    def tray_notify(self, text):
        if self._tray is not None:
            try:
                if LITE:
                    self._tray.title = f"{tr('YouTube to MP3')}: {text}"
                else:
                    self._tray.notify(text, tr("YouTube to MP3"))
            except Exception:
                pass

    def update_format_state(self):
        fmt = self.v_format.get()
        if fmt == "mp4":
            self.qlabel.configure(text=tr("Max height"))
            self.qc.configure(values=VQUALITIES, textvariable=self.v_vquality, state="readonly")
            self.norm_cb.configure(state="disabled")
        else:
            self.qlabel.configure(text=tr("Quality (kbps)"))
            self.qc.configure(values=QUALITIES, textvariable=self.v_quality,
                              state="disabled" if fmt == "flac" else "readonly")
            self.norm_cb.configure(state="normal")

    def browse(self):
        d = filedialog.askdirectory(initialdir=self.v_folder.get() or os.path.expanduser("~"))
        if d:
            self.v_folder.set(d)

    def open_folder(self):
        p = self.v_folder.get().strip()
        if p:
            os.makedirs(p, exist_ok=True)
            open_path(p)

    # ---------- clipboard / input
    def check_clipboard(self):
        if self.v_watch.get():
            return
        try:
            clip = self.clipboard_get()
        except tk.TclError:
            return
        if clip == self._last_clip:
            return
        self._last_clip = clip
        if not self.url.get().strip() and re.search(r"youtu\.?be", clip, re.I):
            urls = extract_urls(clip)
            if urls:
                self.url.insert(0, " ".join(urls))

    def paste_add(self):
        try:
            clip = self.clipboard_get()
        except tk.TclError:
            clip = ""
        urls = extract_urls(clip)
        if urls:
            self.add_urls(urls)
        else:
            self.set_status(tr("No link found on the clipboard."))

    def add_from_entry(self):
        urls = extract_urls(self.url.get())
        if not urls:
            self.set_status(tr("Paste a YouTube link first."))
            return
        self.url.delete(0, "end")
        self.add_urls(urls)

    def on_drop(self, event):
        urls = []
        try:
            parts = self.tk.splitlist(event.data)
        except Exception:
            parts = [event.data]
        for p in parts:
            if os.path.isfile(p):
                try:
                    with open(p, "r", encoding="utf-8", errors="ignore") as fh:
                        urls += extract_urls(fh.read())
                except OSError:
                    pass
            else:
                urls += extract_urls(p)
        if urls:
            self.add_urls(urls)
        return event.action

    def set_status(self, text):
        self.status.configure(text=text)

    # ---------- queue
    def _reset_watch(self):
        try:
            self._last_watch = self.clipboard_get()
        except tk.TclError:
            self._last_watch = ""

    def _watch_tick(self):
        if self.v_watch.get() and not self.watch_paused:
            try:
                clip = self.clipboard_get()
            except tk.TclError:
                clip = ""
            if clip != self._last_watch:
                self._last_watch = clip
                if re.search(r"youtu\.?be", clip, re.I):
                    urls = extract_urls(clip)
                    if urls:
                        self.add_urls(urls, auto=True)
        self.after(1000, self._watch_tick)

    def add_urls(self, urls, auto=False, force=False):
        if LITE:
            auto = True                  # Lite has no Download button: everything starts by itself
        if LITE and not force:           # the same link copied twice within a few seconds counts once
            now = time.monotonic()
            urls = [u for u in urls if now - self._recent.get(u, -999) > 10]
            for u in urls:
                self._recent[u] = now
        if force:  # "download again": re-queue entries that are already listed
            for iid, it in self.items.items():
                if it["url"] in urls:
                    it["force"] = True
                    it["auto"] = auto
                    tm = self.pending_trim.pop(it["url"], None)
                    if tm:
                        it["trim"] = tm
                    old = self.pending_replace.pop(it["url"], None)
                    if old:
                        it["replace_old"] = old
                    self.set_item(iid, tr("Queued"), "queued")
            self.maybe_autostart()
        known = {i["url"] for i in self.items.values()}
        fresh = [u for u in urls if u not in known]
        if not fresh:
            self.set_status(tr("Already in the queue."))
            return
        playlist = self.v_playlist.get()
        self._resolving += len(fresh)
        self.set_status(tr("Looking up {n} link(s)…", n=len(fresh)))
        for u in fresh:
            if LITE:
                self.counter += 1
                pid = f"s{self.counter}"
                self.tree.insert("", "end", iid=pid, text=u, values=("", tr("Searching…")),
                                 tags=("busy",))
                self.pending[u] = pid
            threading.Thread(target=self._resolve, args=(u, playlist, force, auto), daemon=True).start()

    def _resolve(self, url, playlist, force=False, auto=False):
        try:
            opts = base_opts()
            opts.update({"extract_flat": "in_playlist", "noplaylist": not playlist,
                         "skip_download": True, "ignore_no_formats_error": True})
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
            entries = []
            if info and info.get("_type") == "playlist":
                for e in info.get("entries") or []:
                    if e:
                        entries.append(self._entry(e))
            elif info:
                entries.append(self._entry(info, url))
            self.ui(self._resolved, url, entries, None, force, auto)
        except Exception as e:  # noqa: BLE001
            self.ui(self._resolved, url, [], friendly(e), force, auto)

    @staticmethod
    def _entry(e, fallback_url=None):
        vid = e.get("id")
        url = e.get("webpage_url") or e.get("url") or fallback_url
        if url and not str(url).startswith("http") and vid:
            url = f"https://www.youtube.com/watch?v={vid}"
        thumb = e.get("thumbnail")
        if not thumb and e.get("thumbnails"):
            thumb = e["thumbnails"][-1].get("url")
        if vid and "youtu" in str(url):
            thumb = f"https://i.ytimg.com/vi/{vid}/mqdefault.jpg"
        return {"url": url or fallback_url, "title": e.get("title") or url,
                "duration": e.get("duration"),
                "uploader": e.get("uploader") or e.get("channel") or "", "thumb": thumb}

    def _resolved(self, url, entries, err, force=False, auto=False):
        self._resolving -= 1
        pid = self.pending.pop(url, None)
        if pid:
            try:
                self.tree.delete(pid)
            except tk.TclError:
                pass
        known = {i["url"] for i in self.items.values()}
        added = 0
        group = uuid.uuid4().hex[:8] if len([e for e in entries if e["url"] and e["url"] not in known]) > 1 else None
        n_group = len([e for e in entries if e["url"] and e["url"] not in known])
        for e in entries:
            if not e["url"] or e["url"] in known:
                continue
            if group:
                e["pl"] = (n_group, group)
            self.counter += 1
            iid = f"q{self.counter}"
            e["state"] = "queued"
            e["force"] = force
            e["auto"] = auto
            tm = self.pending_trim.pop(e["url"], None)
            if tm:
                e["trim"] = tm
            old = self.pending_replace.pop(e["url"], None)
            if old:
                e["replace_old"] = old
            self.items[iid] = e
            self.tree.insert("", "end", iid=iid, text=e["title"],
                             values=(fmt_dur(e["duration"]), tr("Queued")))
            added += 1
        if err:
            self.counter += 1
            iid = f"q{self.counter}"
            self.items[iid] = {"url": url, "title": url, "duration": None, "uploader": "",
                               "thumb": None, "state": "failed"}
            self.tree.insert("", "end", iid=iid, text=url, values=("", err), tags=("bad",))
        if added:
            last = self.tree.get_children()[-1]
            if not self.tree.selection():
                self.tree.selection_set(last)
        if self._resolving <= 0:
            self.set_status(tr("{n} added.", n=added) if added else (err or tr("Nothing new to add.")))
            self.update_title_count()
            self.maybe_autostart()

    def maybe_autostart(self):
        """Start links added by the clipboard watcher, now or as soon as the current run ends."""
        if (self.v_watch.get() and not self.v_queueonly.get() and not self.running
                and any(i["state"] == "queued" and i.get("auto") for i in self.items.values())):
            self.start(only_auto=True)

    def _setup_list_extras(self, qf):
        """Lite list: zebra rows and an empty-state hint (kept up to date after every change)."""
        t = self.tree
        t.tag_configure("odd", background=STRIPE)
        t.tag_configure("even", background=PANEL)
        self._tree_item, self._tree_insert, self._tree_delete = t.item, t.insert, t.delete
        self._stripe_job = None
        self.empty_lbl = tk.Label(qf, bg=PANEL, fg=MUTED, justify="center", font=("Segoe UI", 10),
                                  text=tr("Copy a YouTube link and it shows up here.") + "\n"
                                  + tr("Downloads start by themselves."))

        def soon():
            if self._stripe_job is None:
                self._stripe_job = self.after_idle(self.restripe)

        def ins(*a, **k):
            r = self._tree_insert(*a, **k)
            soon()
            return r

        def dele(*a, **k):
            r = self._tree_delete(*a, **k)
            soon()
            return r

        def item(*a, **k):
            r = self._tree_item(*a, **k)
            if "tags" in k:
                soon()
            return r
        t.insert, t.delete, t.item = ins, dele, item
        soon()

    def restripe(self):
        self._stripe_job = None
        rows = self.tree.get_children()
        for n, iid in enumerate(rows):
            tags = [x for x in self._tree_item(iid, "tags") if x not in ("odd", "even")]
            want = tags + ["odd" if n % 2 else "even"]
            if list(self._tree_item(iid, "tags")) != want:
                self._tree_item(iid, tags=want)
        if rows:
            self.empty_lbl.place_forget()
        else:
            self.empty_lbl.place(relx=0.5, rely=0.5, anchor="center")
            self.empty_lbl.lift()

    def update_title_count(self):
        n = sum(1 for i in self.items.values() if i["state"] == "queued")
        self.sub.configure(text=tr("{n} in queue", n=n) if n else tr("Paste a link. Get the audio."))

    def remove_selected(self):
        if self.running:
            if LITE:               # no Cancel button in Lite: Remove / Delete stops the run
                self.cancel_run()
            return
        gone = []
        for iid in self.tree.selection():
            if iid in self.items:
                gone.append((iid, self.items[iid], self.tree.item(iid)))
            self.tree.delete(iid)
            self.items.pop(iid, None)
        if gone:
            self._undo = (self._undo + [gone])[-20:]
        self.update_title_count()

    def undo_remove(self):
        """Ctrl+Z: bring back the rows you last removed."""
        if self.running or not self._undo:
            return
        for iid, it, row in self._undo.pop():
            if iid in self.items:
                continue
            self.items[iid] = it
            self.tree.insert("", "end", iid=iid, text=row["text"], values=row["values"],
                             tags=row["tags"])
        self.update_title_count()

    def copy_selected(self):
        files = [self.items[i]["file"] for i in self.tree.selection()
                 if self.items.get(i, {}).get("file") and os.path.exists(self.items[i]["file"])]
        if files and copy_files_to_clipboard(files):
            self.set_status(tr("Copied."))
        return "break"

    def clear_finished(self):
        for iid in list(self.items):
            if self.items[iid]["state"] in ("done", "skipped", "failed"):
                self.tree.delete(iid)
                del self.items[iid]
        self.update_title_count()

    def clear_all(self):
        if self.running:
            return
        self.tree.delete(*self.tree.get_children())
        self.items.clear()
        self.update_title_count()

    def toggle_history(self):
        to_hist = self.nb.cur == 0
        self.nb.select(1 if to_hist else 0)
        self.hist_btn.configure(text=tr("Download") if to_hist else tr("History"))

    def set_item(self, iid, text, state=None, tag=None):
        if iid not in self.items:
            return
        if state:
            self.items[iid]["state"] = state
        self.tree.set(iid, "status", text)
        self.tree.item(iid, tags=(tag,) if tag else ())

    # ---------- preview
    def show_selected(self):
        sel = self.tree.selection()
        if LITE:                                  # no preview card in Lite
            return
        if not sel:
            return
        it = self.items.get(sel[0])
        if not it:
            return
        self.pv_title.configure(text=it["title"])
        meta = " · ".join(x for x in (it.get("uploader"), fmt_dur(it.get("duration"))) if x)
        extra = tr(" (+{n} more selected)", n=len(sel) - 1) if len(sel) > 1 else ""
        self.pv_meta.configure(text=(meta or it["url"]) + extra)
        try:
            probe = apply_meta({"title": it["title"], "uploader": it.get("uploader", "")}, it.get("meta"))
            name = build_name(probe, self.v_clean.get(), self.v_lower.get())[0]
            self.pv_name.configure(text=tr("saves as: {name}", name=f"{name}.{self.v_format.get()}"))
        except Exception:
            self.pv_name.configure(text="")
        self.load_thumb(it.get("thumb"))

    def load_thumb(self, url):
        self.thumb_lbl.configure(image="", text="")
        self._photo = None
        if not url or Image is None:
            return
        if url in self.thumb_cache:
            self._set_thumb(url, self.thumb_cache[url])
            return

        def work():
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                data = urllib.request.urlopen(req, timeout=10).read()
                im = Image.open(io.BytesIO(data)).convert("RGB")
                w, h = im.size
                target = 16 / 9
                if w / h > target:
                    nw = int(h * target)
                    im = im.crop(((w - nw) // 2, 0, (w + nw) // 2, h))
                else:
                    nh = int(w / target)
                    im = im.crop((0, (h - nh) // 2, w, (h + nh) // 2))
                im = im.resize(THUMB, Image.LANCZOS)
                self.ui(self._set_thumb, url, im)
            except Exception:
                pass

        threading.Thread(target=work, daemon=True).start()

    def _set_thumb(self, url, im):
        self.thumb_cache[url] = im
        sel = self.tree.selection()
        if sel and self.items.get(sel[0], {}).get("thumb") == url:
            self._photo = ImageTk.PhotoImage(im)
            self.thumb_lbl.configure(image=self._photo, width=THUMB[0], height=THUMB[1])

    # ---------- download
    def start(self, only_auto=False):
        if self.running:
            return
        pending = [iid for iid in self.tree.get_children()
                   if self.items.get(iid, {}).get("state") in ("queued", "failed", "cancelled")
                   and (not only_auto or self.items[iid].get("auto"))]
        if not pending:
            if only_auto:
                return
            url_text = extract_urls(self.url.get())
            if url_text:
                self.add_from_entry()
                self.set_status(tr("Added. Press Download again once it's listed."))
            else:
                self.set_status(tr("The queue is empty. Add a link first."))
            return
        cfg = self.collect_cfg()
        try:
            cfg["t0"] = parse_time(cfg["start"])
            cfg["t1"] = parse_time(cfg["end"])
        except ValueError as e:
            messagebox.showerror(tr("YouTube to MP3"), str(e))
            return
        if cfg["t0"] is not None and cfg["t1"] is not None and cfg["t1"] <= cfg["t0"]:
            messagebox.showerror(tr("YouTube to MP3"), tr("The trim end must be after the start."))
            return
        try:
            os.makedirs(cfg["folder"], exist_ok=True)
        except OSError as e:
            messagebox.showerror(tr("YouTube to MP3"), tr("Can't use that folder:\n{e}", e=e))
            return
        for iid in pending:
            self.items[iid]["auto"] = False
            self.set_item(iid, tr("Queued"), "queued")
        self.running = True
        self.cancel.clear()
        self.go_btn.configure(state="disabled")
        self.cancel_btn.configure(state="normal")
        self.bar.configure(value=0)
        self.worker = threading.Thread(target=self.run_queue, args=(pending, cfg), daemon=True)
        self.worker.start()

    def schedule_retry(self, iid):
        """Lite: a failed download that looks like a connection problem tries again by itself."""
        it = self.items.get(iid)
        if not it or it.get("tries", 0) >= 3 or self.cancel.is_set():
            return
        it["tries"] = it.get("tries", 0) + 1
        secs = 60 * it["tries"]
        self.set_item(iid, tr("Connection problem, trying again in {sec} s…", sec=secs), "failed", "busy")
        self.after(secs * 1000, lambda: self._retry_now(iid))

    def _retry_now(self, iid):
        it = self.items.get(iid)
        if it and it["state"] == "failed":
            self.requeue([iid])

    def cancel_run(self):
        self.cancel.set()
        self.set_status(tr("Cancelling…"))

    def ui(self, fn, *a):
        """Run fn(*a) on the Tk thread (safe to call from worker threads)."""
        self._q.put((fn, a))

    def _pump(self):
        try:
            while True:
                fn, a = self._q.get_nowait()
                try:
                    fn(*a)
                except Exception:
                    pass
        except queue.Empty:
            pass
        self.after(40, self._pump)

    def run_queue(self, pending, cfg):
        try:
            self._run_queue(pending, cfg)
        except Exception as e:  # noqa: BLE001
            self.ui(self.finish, 0, 0, 0, tr("Unexpected error: {e}", e=friendly(e)))

    def _run_queue(self, pending, cfg):
        total = len(pending)
        ok = fail = skipped = 0
        try:
            ffdir = get_ffmpeg_dir()
        except Exception as e:  # noqa: BLE001
            self.ui(self.finish, 0, total, 0, tr("ffmpeg is missing: {e}", e=e))
            return
        for n, iid in enumerate(pending):
            if self.cancel.is_set():
                self.ui(self.set_item, iid, tr("Cancelled"), "cancelled")
                continue
            item = self.items.get(iid)
            if not item:
                continue
            pl = item.get("pl")
            if pl:
                seen = sum(1 for i in list(self.items.values())
                           if i.get("pl") and i["pl"][1] == pl[1] and i["state"] in ("done", "skipped", "failed"))
                self.ui(self.set_status, tr("Playlist {n}/{total}: {title}", n=min(seen + 1, pl[0]), total=pl[0],
                                            title=item['title'][:60]))
            else:
                self.ui(self.set_status, tr("{n} of {total}: {title}", n=n + 1, total=total,
                                            title=item['title'][:60]))
            try:
                result = self.download_one(iid, item, cfg, ffdir, n, total)
                if result == "skipped":
                    skipped += 1
                else:
                    ok += 1
            except yt_dlp.utils.DownloadCancelled:
                self.ui(self.set_item, iid, tr("Cancelled"), "cancelled")
            except Exception as e:  # noqa: BLE001
                fail += 1
                log(f"download failed: {item.get('url')}", e)
                self.ui(self.set_item, iid, friendly(e), "failed", "bad")
                if LITE and is_transient(e):
                    self.ui(self.schedule_retry, iid)
            if LITE:
                self.ui(self.tray_progress, n + 1, total)
        self.ui(self.finish, ok, fail, skipped, None)

    def download_one(self, iid, item, cfg, ffdir, n, total):
        # Everything is downloaded and converted in a private temp folder and only the
        # finished file is moved into the music folder, so intermediate files can never
        # clash with (or delete) files you already have there.
        tmp = os.path.join(DATA_DIR, "tmp", uuid.uuid4().hex)
        os.makedirs(tmp, exist_ok=True)
        try:
            return self._download_one(iid, item, cfg, ffdir, n, total, tmp)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def _download_one(self, iid, item, cfg, ffdir, n, total, tmp):
        fmt = cfg["format"]
        video = fmt == "mp4"
        opts = base_opts()
        opts.update({
            "ffmpeg_location": ffdir,
            "windowsfilenames": True,
            "paths": {"home": tmp},
            "overwrites": bool(item.get("force") or not cfg["skip"]),
        })
        it_trim = item.get("trim")          # set from the right-click menu: replaces the old file
        t0, t1 = it_trim if it_trim else (cfg["t0"], cfg["t1"])
        trimmed = t0 is not None or t1 is not None
        if trimmed:
            opts["download_ranges"] = download_range_func(
                [], [(t0 or 0, t1 if t1 is not None else float("inf"))])
            opts["force_keyframes_at_cuts"] = True

        pps = []
        if cfg["cover"]:
            opts["writethumbnail"] = True
            pps.append({"key": "FFmpegThumbnailsConvertor", "format": "jpg", "when": "before_dl"})
        if video:
            h = cfg["vquality"]
            opts["format"] = (f"bv*[height<={h}][ext=mp4]+ba[ext=m4a]/bv*[height<={h}]+ba/"
                              f"b[height<={h}]/b")
            opts["merge_output_format"] = "mp4"
        else:
            opts["format"] = "bestaudio/best"
            pps.append({"key": "FFmpegExtractAudio", "preferredcodec": fmt,
                        "preferredquality": "0" if fmt == "flac" else cfg["quality"]})
            if cfg["normalize"]:
                args = ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"]
                if fmt == "m4a":  # a filter can't be combined with stream copy
                    args += ["-c:a", "aac", "-b:a", f"{cfg['quality']}k"]
                opts["postprocessor_args"] = {"extractaudio": args}
        pps.append({"key": "FFmpegMetadata", "add_metadata": True, "add_chapters": False})
        if cfg["cover"]:
            pps.append({"key": "EmbedThumbnail", "already_have_thumbnail": False})
        opts["postprocessors"] = pps
        if cfg.get("rate"):
            opts["ratelimit"] = int(cfg["rate"])        # bytes per second

        def hook(d):
            if self.cancel.is_set():
                raise yt_dlp.utils.DownloadCancelled("cancelled")
            if d["status"] == "downloading":
                tot = d.get("total_bytes") or d.get("total_bytes_estimate")
                if tot:
                    frac = d.get("downloaded_bytes", 0) / tot
                    extra = ""
                    if LITE:
                        if d.get("speed"):
                            extra += " · " + human_speed(d["speed"])
                        if d.get("eta") is not None:
                            extra += f" · {int(d['eta']) // 60}:{int(d['eta']) % 60:02d}"
                    self.ui(self.set_item, iid, tr("Downloading {p}%", p=f"{frac * 100:.0f}") + extra,
                            None, "busy")
                    self.ui(self.bar.configure, {"value": (n + frac) / total * 100})
                else:
                    self.ui(self.set_item, iid, tr("Downloading…"), None, "busy")
            elif d["status"] == "finished":
                self.ui(self.set_item, iid, tr("Converting…"), None, "busy")

        opts["progress_hooks"] = [hook]
        out = cfg["folder"]
        with yt_dlp.YoutubeDL(opts) as ydl:
            self.ui(self.set_item, iid, tr("Reading info…"))
            raw = ydl.extract_info(item["url"], download=False, process=False)
            raw = apply_meta(raw, item.get("meta"))
            name, artist, song = build_name(raw, cfg["clean"], cfg["lowercase"])
            if cfg["clean"]:  # tags inside the file get the cleaned values too
                if artist:
                    raw["artist"] = artist
                raw["track"] = raw["title"] = song
            if trimmed and not it_trim:
                name += " (cut)"
            if cfg.get("artist_dirs") and artist:
                sub = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "", artist).strip(" .")[:80]
                if sub:
                    out = os.path.join(out, sub.lower() if cfg["lowercase"] else sub)
            low = False
            if LITE and not video:
                abrs = [f.get("abr") or 0 for f in (raw.get("formats") or [])
                        if f.get("vcodec") in (None, "none") and f.get("acodec") not in (None, "none")]
                low = bool(abrs) and 0 < max(abrs) < 100
            final = os.path.join(out, f"{name}.{fmt}")
            produced = os.path.join(tmp, f"{name}.{fmt}")
            if cfg["skip"] and not item.get("force") and os.path.exists(final):
                self.ui(self.set_item, iid, tr("Skipped (already there)"), "skipped")
                return "skipped"
            if cfg["skip"] and not item.get("force"):
                sim = find_similar(out, name, final)
                if sim:
                    self.ui(self.set_item, iid, tr("Skipped, a similar file exists: {name}", name=sim),
                            "skipped")
                    return "skipped"
            ydl.params["outtmpl"] = {"default": name.replace("%", "%%") + ".%(ext)s"}
            try:
                ydl.process_ie_result(raw, download=True)
            except yt_dlp.utils.DownloadCancelled:
                raise
            except Exception:
                if not os.path.exists(produced):
                    raise
            if not os.path.exists(produced):
                raise RuntimeError("no output file was produced")
            os.makedirs(out, exist_ok=True)
            if os.path.exists(final) and not item.get("force"):
                # a different video with the same name: keep both instead of overwriting
                n = 2
                while os.path.exists(os.path.join(out, f"{name} ({n}).{fmt}")):
                    n += 1
                final = os.path.join(out, f"{name} ({n}).{fmt}")
            if os.path.exists(final):
                os.remove(final)
            shutil.move(produced, final)
        old = item.pop("replace_old", None)   # re-done with new tags/trim: drop the superseded file
        if old and os.path.normcase(old) != os.path.normcase(final) and os.path.exists(old):
            try:
                os.remove(old)
            except OSError:
                pass
        item["file"] = final
        item["tries"] = 0
        item.pop("trim", None)
        item["force"] = False
        self.ui(self.set_item, iid, tr("Done") + (" · " + tr("low source quality") if low else ""),
                "done", "good")
        self.ui(self.add_history, item["title"], item["url"], final, fmt)
        if LITE:
            self.ui(self.tray_flash)
        return "done"

    def finish(self, ok, fail, skipped, fatal):
        was_cancelled = self.cancel.is_set()
        self.running = False
        self.go_btn.configure(state="normal")
        self.cancel_btn.configure(state="disabled")
        self.bar.configure(value=100 if ok or skipped else 0)
        if fatal:
            self.set_status(fatal)
        elif self.cancel.is_set():
            self.set_status(tr("Cancelled."))
        else:
            bits = [tr("{n} done", n=ok)]
            if skipped:
                bits.append(tr("{n} skipped", n=skipped))
            if fail:
                bits.append(tr("{n} failed", n=fail))
            self.set_status(", ".join(bits) + ".")
            if self.v_sound.get():
                self.notify()
            self.tray_notify(", ".join(bits) + ".")
        self.update_title_count()
        if not fatal and not was_cancelled:  # links copied while this run was busy
            self.maybe_autostart()

    def notify(self):
        try:
            import winsound
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
        except Exception:
            self.bell()
        if os.name == "nt":
            try:
                import ctypes

                class FLASHWINFO(ctypes.Structure):
                    _fields_ = [("cbSize", ctypes.c_uint), ("hwnd", ctypes.c_void_p),
                                ("dwFlags", ctypes.c_uint), ("uCount", ctypes.c_uint),
                                ("dwTimeout", ctypes.c_uint)]

                hwnd = ctypes.windll.user32.GetParent(self.winfo_id())
                info = FLASHWINFO(ctypes.sizeof(FLASHWINFO), hwnd, 3 | 12, 5, 0)
                ctypes.windll.user32.FlashWindowEx(ctypes.byref(info))
            except Exception:
                pass

    # ---------- history
    def add_history(self, title, url, path, fmt):
        self.history.insert(0, {"title": title, "url": url, "file": path, "fmt": fmt,
                                "when": time.strftime("%Y-%m-%d %H:%M")})
        self.history = self.history[:500]
        save_json(HISTORY_FILE, self.history)
        self.refresh_history()

    def sort_hist(self, col):
        self.hsort = (col, not self.hsort[1] if self.hsort[0] == col else False)
        self.refresh_history()

    def refresh_history(self):
        self.htree.delete(*self.htree.get_children())
        q = self.v_hsearch.get().strip().lower() if LITE else ""
        rows = [(i, h) for i, h in enumerate(self.history) if q in h["title"].lower()]
        col, rev = self.hsort
        if col:
            key = {"#0": lambda r: r[1]["title"].lower(), "fmt": lambda r: r[1].get("fmt", ""),
                   "when": lambda r: r[1].get("when", "")}[col]
            rows.sort(key=key, reverse=rev)
        for i, h in rows:          # iids stay h<index in self.history> whatever the order
            self.htree.insert("", "end", iid=f"h{i}", text=h["title"],
                              values=(h.get("fmt", ""), h.get("when", "")))

    def _hist_sel(self):
        return [self.history[int(i[1:])] for i in self.htree.selection()]

    def hist_show(self):
        for h in self._hist_sel()[:1]:
            if os.path.exists(h["file"]):
                reveal_file(h["file"])
            else:
                messagebox.showinfo(tr("YouTube to MP3"), tr("That file is no longer there."))

    def hist_again(self):
        urls = [h["url"] for h in self._hist_sel()]
        if urls:
            self.nb.select(0)
            if LITE:
                self.hist_btn.configure(text=tr("History"))
            self.add_urls(urls, force=True)

    def hist_remove(self):
        sel = {int(i[1:]) for i in self.htree.selection()}
        self.history = [h for i, h in enumerate(self.history) if i not in sel]
        save_json(HISTORY_FILE, self.history)
        self.refresh_history()

    def hist_clear(self):
        if self.history and messagebox.askyesno(tr("YouTube to MP3"), tr("Clear the whole history list?\n(Files stay on disk.)")):
            self.history = []
            save_json(HISTORY_FILE, self.history)
            self.refresh_history()

    # ---------- engine update
    def update_engine(self, silent=False):
        self.upd_btn.configure(state="disabled")
        self.engine_lbl.configure(text=tr("Checking for a newer yt-dlp…"))
        threading.Thread(target=self._update_worker, args=(silent,), daemon=True).start()

    def _update_worker(self, silent=False):
        try:
            cur = yt_dlp.version.__version__
            latest = fetch_engine(cur)
            if latest is None:
                self.ui(self._update_done, tr("yt-dlp {cur} (up to date)", cur=cur), None)
                return
            self.ui(self._update_done, tr("yt-dlp {cur} → {latest} (restart the app to use it)", cur=cur, latest=latest),
                    None if silent else tr("Downloaded yt-dlp {latest} (you have {cur}).\nClose and reopen the app to use it.", latest=latest, cur=cur))
        except Exception as e:  # noqa: BLE001
            self.ui(self._update_done, tr("Update failed") if not silent else f"yt-dlp {yt_dlp.version.__version__}",
                    None if silent else tr("Couldn't update:\n{e}", e=friendly(e)))

    def _update_done(self, label, msg):
        self.engine_lbl.configure(text=label)
        self.upd_btn.configure(state="normal")
        if msg:
            messagebox.showinfo(tr("YouTube to MP3"), msg)


    # ---------- settings tab
    def _build_settings(self, f):
        rows = [
            (self.v_autoupd, "Update the download engine automatically on start",
             "YouTube changes often. This keeps downloads working without rebuilding the app."),
            (self.v_watch, "Download YouTube links I copy automatically",
             "Copy a link anywhere and it is queued and downloaded. Links already on the clipboard are ignored."),
            (self.v_queueonly, "Only add copied links to the queue (don't start)",
             "Use this if you want to press Download all yourself."),
            (self.v_tray, "Keep running in the tray when I close the window",
             "Downloads continue in the background. Use the tray icon to show or quit the app."),
            (self.v_sound, "Play a sound when downloads finish", ""),
        ]
        for var, text, hint in rows:
            Check(f, text=tr(text), variable=var).pack(anchor="w")
            if hint:
                ttk.Label(f, text=tr(hint), style="Muted.TLabel").pack(anchor="w", padx=(24, 0), pady=(0, 10))
            else:
                ttk.Frame(f, height=10).pack()
        self.v_watch.trace_add("write", lambda *a: self._reset_watch())
        if pystray is None:
            ttk.Label(f, text=tr("Tray support isn't available in this build."),
                      style="Muted.TLabel").pack(anchor="w", pady=(6, 0))
        ttk.Label(f, text=tr("Settings and history are stored in {path}", path=DATA_DIR),
                  style="Muted.TLabel").pack(anchor="w", pady=(18, 0))
        Button(f, text=tr("Open settings folder"), command=lambda: open_path(DATA_DIR)).pack(
            anchor="w", pady=(8, 0))

    # ---------- dialogs
    def _dialog(self, title, w, h):
        dlg = tk.Toplevel(self)
        dlg.title(title)
        dlg.configure(bg=BG)
        try:
            x = self.winfo_rootx() + max(0, (self.winfo_width() - w) // 2)
            y = self.winfo_rooty() + max(0, (self.winfo_height() - h) // 3)
        except tk.TclError:
            x = y = 100
        dlg.geometry(f"{w}x{h}+{x}+{y}")
        dlg.transient(self)
        try:
            if self._icon:
                dlg.iconphoto(False, self._icon)
        except Exception:
            pass
        if os.name == "nt":
            try:
                import ctypes
                dlg.update_idletasks()
                hwnd = ctypes.windll.user32.GetParent(dlg.winfo_id())
                v = ctypes.c_int(1)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(v), ctypes.sizeof(v))
            except Exception:
                pass
        return dlg

    # ---------- right-click menus (Lite)
    FINISHED = ("done", "skipped", "failed", "cancelled")

    def _menu(self):
        return tk.Menu(self, tearoff=0, bg=PANEL, fg=FG, activebackground=ACC,
                       activeforeground=CHIP_FG, disabledforeground=DIS, bd=0, relief="flat",
                       font=FONT)

    def _popup(self, m, event):
        try:
            m.tk_popup(event.x_root, event.y_root)
        finally:
            m.grab_release()

    def on_row_double(self, event=None):
        """Lite: double-click a finished song to show its file; anything else edits the tags."""
        if LITE:
            iid = self.tree.identify_row(event.y) if event is not None else ""
            it = self.items.get(iid)
            if it and it.get("file") and os.path.exists(it["file"]) and it["state"] == "done":
                reveal_file(it["file"])
                return
        self.edit_tags()

    def queue_menu(self, event):
        iid = self.tree.identify_row(event.y)
        if iid and iid not in self.tree.selection():
            self.tree.selection_set(iid)
        sel = [i for i in self.tree.selection() if i in self.items]
        if not sel:
            return
        one = len(sel) == 1
        has_file = any((self.items[i].get("file") and os.path.exists(self.items[i]["file"])) for i in sel)
        m = self._menu()
        m.add_command(label=tr("Trim and download again…"), command=lambda: self.trim_item(sel[0]),
                      state="normal" if one else "disabled")
        m.add_command(label=tr("Edit tags…"), command=self.edit_tags)
        m.add_command(label=tr("Download again"), command=lambda: self.requeue(sel))
        m.add_command(label=tr("Copy file"), command=self.copy_selected,
                      state="normal" if has_file else "disabled")
        m.add_separator()
        m.add_command(label=tr("Remove from list"), command=self.remove_selected)
        m.add_command(label=tr("Delete file"), command=lambda: self.delete_files(sel),
                      state="normal" if has_file else "disabled")
        self._popup(m, event)

    def hist_menu(self, event):
        iid = self.htree.identify_row(event.y)
        if iid and iid not in self.htree.selection():
            self.htree.selection_set(iid)
        sel = self._hist_sel()
        if not sel:
            return
        m = self._menu()
        m.add_command(label=tr("Show file"), command=self.hist_show)
        m.add_command(label=tr("Download again"), command=self.hist_again)
        m.add_command(label=tr("Trim and download again…"), command=lambda: self.hist_trim(sel[0]),
                      state="normal" if len(sel) == 1 else "disabled")
        m.add_separator()
        m.add_command(label=tr("Remove from list"), command=self.hist_remove)
        m.add_command(label=tr("Delete file"), command=self.hist_delete_file)
        self._popup(m, event)

    def requeue(self, iids, trim=None, replace=False):
        """Queue finished/failed items again (Lite starts them by itself)."""
        n = 0
        for iid in iids:
            it = self.items.get(iid)
            if not it:
                continue
            if trim is not None:
                it["trim"] = trim
            if replace and it.get("file"):
                it["replace_old"] = it["file"]
            it["force"] = True
            it["auto"] = True
            self.set_item(iid, tr("Queued"), "queued")
            n += 1
        if n:
            self.update_title_count()
            self.maybe_autostart()

    def _trim_dialog(self, title, initial, on_ok):
        dlg = self._dialog(tr("Trim song"), 440, 250)
        body = ttk.Frame(dlg, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=title, wraplength=400, font=("Segoe UI Semibold", 11)).pack(anchor="w")
        row = ttk.Frame(body)
        row.pack(anchor="w", pady=(14, 4))
        v0 = tk.StringVar(value=initial[0])
        v1 = tk.StringVar(value=initial[1])
        ttk.Label(row, text=tr("Trim from")).pack(side="left")
        e0 = Entry(row, textvariable=v0, width=8)
        e0.pack(side="left", padx=(6, 6))
        ttk.Label(row, text=tr("to")).pack(side="left")
        Entry(row, textvariable=v1, width=8).pack(side="left", padx=(6, 6))
        ttk.Label(row, text=tr("(mm:ss, optional)"), style="Muted.TLabel").pack(side="left")
        ttk.Label(body, text=tr("The new file replaces the old one."), style="Muted.TLabel",
                  wraplength=400).pack(anchor="w", pady=(2, 12))

        def ok():
            try:
                t0, t1 = parse_time(v0.get()), parse_time(v1.get())
            except ValueError as e:
                messagebox.showerror(tr("YouTube to MP3"), str(e), parent=dlg)
                return
            if t0 is None and t1 is None:
                messagebox.showerror(tr("YouTube to MP3"), tr("Enter a start or an end time."), parent=dlg)
                return
            if t0 is not None and t1 is not None and t1 <= t0:
                messagebox.showerror(tr("YouTube to MP3"), tr("The trim end must be after the start."),
                                     parent=dlg)
                return
            dlg.destroy()
            on_ok((t0, t1))

        btns = ttk.Frame(body)
        btns.pack(anchor="e", fill="x")
        Button(btns, text=tr("Cancel"), command=dlg.destroy).pack(side="right")
        Button(btns, text=tr("Trim and download"), style="Accent.TButton",
                   command=ok).pack(side="right", padx=8)
        dlg.bind("<Return>", lambda e: ok())
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        e0.focus_set()
        dlg.grab_set()

    def trim_item(self, iid):
        it = self.items.get(iid)
        if it:
            self._trim_dialog(it["title"], ("", ""),
                              lambda t: self.requeue([iid], trim=t, replace=True))

    def hist_trim(self, h):
        def go(t):
            self.pending_trim[h["url"]] = t
            self.pending_replace[h["url"]] = h.get("file")
            self.nb.select(0)
            self.hist_btn.configure(text=tr("History"))
            self.add_urls([h["url"]], force=True)
        self._trim_dialog(h["title"], ("", ""), go)

    def _confirm_delete(self, files):
        names = "\n".join(os.path.basename(f) for f in files[:6]) + ("\n…" if len(files) > 6 else "")
        return messagebox.askyesno(tr("YouTube to MP3"), tr("Move to the Recycle Bin?\n{names}",
                                                           names=names))

    def _rm(self, files):
        bad = [f for f in files if not move_to_trash(f)]
        if bad:
            self.set_status(tr("Couldn't move to the Recycle Bin."))
        return [f for f in files if f not in bad]

    def delete_files(self, iids):
        files = [self.items[i]["file"] for i in iids
                 if self.items.get(i, {}).get("file") and os.path.exists(self.items[i]["file"])]
        if not files:
            self.set_status(tr("The file is already gone."))
            return
        if not self._confirm_delete(files):
            return
        gone = set(self._rm(files))
        for iid in iids:
            it = self.items.get(iid)
            if it and it["state"] != "queued" and it.get("file") in gone:
                self.tree.delete(iid)
                del self.items[iid]
        self.update_title_count()

    def hist_delete_file(self):
        hs = self._hist_sel()
        files = [h["file"] for h in hs if h.get("file") and os.path.exists(h["file"])]
        if not files:
            self.set_status(tr("The file is already gone."))
            return
        if not self._confirm_delete(files):
            return
        gone = set(self._rm(files))
        if gone:
            sel = {int(i[1:]) for i in self.htree.selection()}
            self.history = [h for i, h in enumerate(self.history) if not (i in sel and h.get("file") in gone)]
            save_json(HISTORY_FILE, self.history)
            self.refresh_history()

    def edit_tags(self):
        sel = [i for i in self.tree.selection() if i in self.items]
        if not sel:
            self.set_status(tr("Select a queue item to edit its tags."))
            return
        first = self.items[sel[0]]
        meta = first.get("meta") or {}
        many = len(sel) > 1
        dlg = self._dialog(tr("Edit tags"), 460, 350 if LITE else 270)
        body = ttk.Frame(dlg, padding=16)
        body.pack(fill="both", expand=True)
        vt = tk.StringVar(value="" if many else (meta.get("title") or first["title"]))
        va = tk.StringVar(value=meta.get("artist") or re.sub(
            r"\s*-\s*Topic$", "", first.get("uploader") or ""))
        vb = tk.StringVar(value=meta.get("album", ""))
        rows = [("Title", vt), ("Artist", va), ("Album", vb)]
        for r, (label, var) in enumerate(rows):
            ttk.Label(body, text=tr(label)).grid(row=r, column=0, sticky="w", pady=6)
            e = Entry(body, textvariable=var)
            e.grid(row=r, column=1, sticky="ew", padx=(12, 0), pady=6)
            if many and label == "Title":
                e.configure(state="disabled")
        body.columnconfigure(1, weight=1)
        note = (tr("Applies artist and album to {n} items; each keeps its own title.", n=len(sel))
                if many else tr("Used for the file name and the tags inside the file."))
        if LITE and any(self.items[i]["state"] in self.FINISHED for i in sel):
            note += " " + tr("Finished songs are downloaded again with the new tags.")
        ttk.Label(body, text=note, style="Muted.TLabel", wraplength=420).grid(
            row=3, column=0, columnspan=2, sticky="w", pady=(4, 10))

        vr = tk.BooleanVar(value=True)
        if LITE and not many and first.get("uploader"):
            Check(body, text=tr("Remember this artist for this channel"), variable=vr).grid(
                row=5, column=0, columnspan=2, sticky="w", pady=(10, 0))

        def save():
            if LITE and not many and vr.get() and first.get("uploader") and va.get().strip():
                ARTIST_RULES[first["uploader"].strip().lower()] = va.get().strip()
                save_artist_rules()
            for iid in sel:
                m = {}
                if not many and vt.get().strip():
                    m["title"] = vt.get().strip()
                if va.get().strip():
                    m["artist"] = va.get().strip()
                if vb.get().strip():
                    m["album"] = vb.get().strip()
                self.items[iid]["meta"] = m
                if m.get("title"):
                    self.tree.item(iid, text=m["title"])
            dlg.destroy()
            if LITE:
                self.requeue([i for i in sel if self.items[i]["state"] in self.FINISHED], replace=True)

        btns = ttk.Frame(body)
        btns.grid(row=4, column=0, columnspan=2, sticky="e")
        Button(btns, text=tr("Cancel"), command=dlg.destroy).pack(side="right")
        Button(btns, text=tr("Save"), style="Accent.TButton", command=save).pack(side="right", padx=8)
        dlg.bind("<Return>", lambda e: save())
        dlg.bind("<Escape>", lambda e: dlg.destroy())
        dlg.grab_set()

    # ---------- self check
    def run_selfcheck(self):
        dlg = self._dialog(tr("Test setup"), 640, 460)
        body = ttk.Frame(dlg, padding=16)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=tr("Setup check"), style="Title.TLabel").pack(anchor="w")
        ttk.Label(body, text=tr("Checks ffmpeg, the JavaScript runtime and a real YouTube lookup."),
                  style="Muted.TLabel").pack(anchor="w", pady=(0, 10))
        box = tk.Text(body, bg=PANEL, fg=FG, relief="flat", wrap="word", font=("Consolas", 10),
                      padx=10, pady=10, height=14, highlightthickness=0)
        box.pack(fill="both", expand=True)
        box.tag_configure("ok", foreground=GOOD)
        box.tag_configure("bad", foreground=BAD)
        box.tag_configure("warn", foreground=WARN)
        box.configure(state="disabled")
        bar = ttk.Frame(body)
        bar.pack(fill="x", pady=(10, 0))

        def put(kind, text):
            def _do():
                box.configure(state="normal")
                mark = {"ok": "[ OK ] ", "bad": "[FAIL] ", "warn": "[ !! ] ", "info": "       "}[kind]
                box.insert("end", mark + text + "\n", kind)
                box.see("end")
                box.configure(state="disabled")
            self.ui(_do)

        def copy():
            self.clipboard_clear()
            self.clipboard_append(box.get("1.0", "end"))

        Button(bar, text=tr("Copy report"), command=copy).pack(side="left")
        Button(bar, text=tr("Close"), command=dlg.destroy).pack(side="right")
        folder = self.v_folder.get().strip()
        threading.Thread(target=self._selfcheck_worker, args=(put, folder), daemon=True).start()

    def _selfcheck_worker(self, put, folder):
        flags = 0x08000000 if os.name == "nt" else 0
        put("info", f"App: {APP}   Python {sys.version.split()[0]}   {'exe' if FROZEN else 'script'}")
        put("ok", tr("yt-dlp {v} loaded from {path}", v=yt_dlp.version.__version__, path=os.path.dirname(yt_dlp.__file__)))
        try:
            ffdir = get_ffmpeg_dir()
            exe = os.path.join(ffdir, "ffmpeg.exe" if os.name == "nt" else "ffmpeg")
            out = subprocess.run([exe, "-version"], capture_output=True, text=True, timeout=20,
                                 creationflags=flags).stdout.splitlines()[0]
            put("ok", tr("ffmpeg works: {out}", out=out[:70]))
        except Exception as e:  # noqa: BLE001
            put("bad", tr("ffmpeg did not run: {e}", e=e))
        rt = find_js_runtime()
        if rt:
            name, cfg = next(iter(rt.items()))
            try:
                v = subprocess.run([cfg["path"], "--version"], capture_output=True, text=True,
                                   timeout=20, creationflags=flags).stdout.strip().splitlines()[0]
                put("ok", tr("JavaScript runtime: {name} ({v})", name=name, v=v))
            except Exception as e:  # noqa: BLE001
                put("bad", tr("{name} found at {path} but did not run: {e}", name=name, path=cfg['path'], e=e))
        else:
            put("warn", tr("No JavaScript runtime (Deno/Node) found. YouTube downloads may fail. Rebuild with build_exe.bat (it bundles Deno) or install Deno or Node.js."))
        try:
            urllib.request.urlopen(urllib.request.Request(
                "https://www.youtube.com", headers={"User-Agent": "Mozilla/5.0"}), timeout=12)
            put("ok", tr("YouTube is reachable"))
        except Exception as e:  # noqa: BLE001
            put("bad", tr("Can't reach YouTube: {e}", e=e))
        try:
            os.makedirs(folder, exist_ok=True)
            t = os.path.join(folder, ".ytmp3_write_test")
            open(t, "w").close()
            os.remove(t)
            put("ok", tr("Can write to {folder}", folder=folder))
        except Exception as e:  # noqa: BLE001
            put("bad", tr("Can't write to {folder}: {e}", folder=folder, e=e))
        try:
            opts = base_opts()
            opts["format"] = "bestaudio/best"
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info("https://www.youtube.com/watch?v=jNQXAC9IVRE", download=False)
            n = len(info.get("formats") or [])
            put("ok", tr("Test lookup worked: '{title}', {n} formats, audio pick: {fid} ({ext})",
                         title=info.get('title'), n=n, fid=info.get('format_id'), ext=info.get('ext')))
        except Exception as e:  # noqa: BLE001
            put("bad", tr("Test lookup failed: {msg}", msg=friendly(e)))
            put("info", ANSI_RE.sub("", str(e)).replace("ERROR:", "").strip()[:300])
        put("info", tr("Done. Use 'Copy report' if you need to send this to someone."))


if __name__ == "__main__":
    _app = App()
    if "--minimized" in sys.argv[1:] and pystray is not None and Image is not None:
        _app.after(600, _app.on_close)        # start hidden in the tray (Windows autostart)
    _app.mainloop()
