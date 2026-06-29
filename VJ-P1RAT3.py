#!/usr/bin/env python3
r"""
VJ-P1RAT3
Windows downloader for SoundCloud and Spotify links.

SoundCloud uses yt-dlp.
Spotify links use spotDL, which reads Spotify metadata and finds matching audio
through supported external providers. It does not extract Spotify's encrypted
audio stream.

Only download audio you own or have permission to save.
"""

from __future__ import annotations

import glob
import importlib.util
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import msvcrt
import time
import codecs
import ctypes
from ctypes import wintypes
import threading
import queue
import webbrowser
from typing import Optional
from urllib.parse import urlparse, unquote


APP_NAME = "VJ-P1RAT3"
SCRIPT_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPT_DIR / "VJ-P1RAT3 Data"
CONFIG_FILE = DATA_DIR / "vj_p1rat3_config.json"
COOKIE_FILE = DATA_DIR / "vj_p1rat3_cookies.txt"
SOUNDCLOUD_ARCHIVE = DATA_DIR / ".vj_p1rat3_soundcloud_archive.txt"
SPOTIFY_ARCHIVE = DATA_DIR / ".vj_p1rat3_spotify_archive.spotdl"

# Red / white / grey only
RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
RED = "\033[91m"
DARK_RED = "\033[31m"
WHITE = "\033[97m"
GREY = "\033[90m"
GREEN = "\033[92m"

PRINT_LOCK = threading.Lock()
INPUT_PROMPT_ACTIVE = threading.Event()


def safe_print(*args, **kwargs) -> None:
    with PRINT_LOCK:
        print(*args, **kwargs)




def enable_ansi() -> None:
    if os.name == "nt":
        os.system("")
        try:
            kernel32 = ctypes.windll.kernel32
            handle = kernel32.GetStdHandle(-11)
            mode = ctypes.c_uint32()
            if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
                kernel32.SetConsoleMode(handle, mode.value | 0x0004)
        except Exception:
            pass


def clear() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def banner() -> None:
    clear()
    print(
        f"{RED}{BOLD}"
        r"""
  .-.   .-..-,         ,---.1 ,---.    .--.  _______3
   \ \ / / | |         | .-.\ | .-.\  / /\ \|__   __|
    \ V /  | |____.___ | |-' )| `-'/ / /__\ \ )| |   
     ) /   | |`----==='| |--' |   (  |  __  |(_) |   
    (_) (`-' |         | |    | |\ \ | |  |)|  | |   
         \_ )|         /(     |_| \)\|_|  (_)  `-'   
           (_)        (__)        (__)               
        """
        f"{RESET}"
    )


def stage(title: str) -> None:
    clear()
    banner()
    section(title)


def section(title: str) -> None:
    print(f"\n{DARK_RED}{'━' * 70}{RESET}")
    print(f"{WHITE}{BOLD}  {title.upper()}{RESET}")
    print(f"{DARK_RED}{'━' * 70}{RESET}")


def ok(message: str) -> None:
    print(f"{WHITE}  [OK] {message}{RESET}")


def dashboard_is_active() -> bool:
    return bool(globals().get("DASHBOARD_ACTIVE", False))


def info(message: str) -> None:
    if dashboard_is_active():
        return
    print(f"{GREY}  [..] {message}{RESET}")


def warn(message: str) -> None:
    global STATUS_MESSAGE

    if dashboard_is_active():
        STATUS_MESSAGE = message
        return
    print(f"{RED}  [!!] {message}{RESET}")


def error(message: str) -> None:
    global STATUS_MESSAGE

    if dashboard_is_active():
        STATUS_MESSAGE = message
        return
    print(f"{RED}{BOLD}  [XX] {message}{RESET}")



def prompt(message: str) -> str:
    return input(f"{RED}{BOLD}  > {RESET}{WHITE}{message}{RESET}").strip()


def confirm(message: str, default: bool = True) -> bool:
    suffix = "[Y/n]" if default else "[y/N]"
    while True:
        answer = prompt(f"{message} {GREY}{suffix}{RESET} ").lower()
        if not answer:
            return default
        if answer in {"y", "yes"}:
            return True
        if answer in {"n", "no"}:
            return False
        warn("Enter Y or N.")


def run(command: list[str]) -> subprocess.CompletedProcess:
    print(f"\n{GREY}$ {subprocess.list2cmdline(command)}{RESET}\n")
    return subprocess.run(command)


ANSI_ESCAPE_RE = re.compile(r"\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])")

JOBS_LOCK = threading.Lock()
JOBS: list[dict] = []
STATUS_MESSAGE = ""
LAST_FRAME = ""
DASHBOARD_ACTIVE = True
LAST_FRAME_HEIGHT = 0


STD_INPUT_HANDLE = -10
ENABLE_ECHO_INPUT = 0x0004
ENABLE_LINE_INPUT = 0x0002
ORIGINAL_CONSOLE_MODE = None


def disable_console_echo() -> None:
    global ORIGINAL_CONSOLE_MODE

    if os.name != "nt":
        return

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.GetStdHandle(STD_INPUT_HANDLE)
    mode = ctypes.c_uint()

    if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
        ORIGINAL_CONSOLE_MODE = mode.value
        new_mode = mode.value & ~ENABLE_ECHO_INPUT & ~ENABLE_LINE_INPUT
        kernel32.SetConsoleMode(handle, new_mode)


def restore_console_echo() -> None:
    if os.name != "nt" or ORIGINAL_CONSOLE_MODE is None:
        return

    kernel32 = ctypes.windll.kernel32
    handle = kernel32.GetStdHandle(STD_INPUT_HANDLE)
    kernel32.SetConsoleMode(handle, ORIGINAL_CONSOLE_MODE)


def clear_input_line() -> None:
    with PRINT_LOCK:
        print("\r\033[2K", end="", flush=True)


def read_clipboard_text() -> str:
    """
    Read Unicode text from the Windows clipboard.

    Uses explicit 64-bit-safe WinAPI signatures. If the clipboard is briefly
    locked or unavailable, falls back to Tk's clipboard reader.
    """
    if os.name != "nt":
        return ""

    CF_UNICODETEXT = 13
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    user32 = ctypes.WinDLL("user32", use_last_error=True)

    user32.OpenClipboard.argtypes = [wintypes.HWND]
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.argtypes = []
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.GetClipboardData.argtypes = [wintypes.UINT]
    user32.GetClipboardData.restype = wintypes.HANDLE

    kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
    kernel32.GlobalUnlock.restype = wintypes.BOOL

    opened = False

    for _ in range(12):
        if user32.OpenClipboard(None):
            opened = True
            break
        time.sleep(0.025)

    if opened:
        try:
            handle = user32.GetClipboardData(CF_UNICODETEXT)
            if handle:
                pointer = kernel32.GlobalLock(handle)
                if pointer:
                    try:
                        value = ctypes.wstring_at(pointer)
                        if value:
                            return value
                    finally:
                        kernel32.GlobalUnlock(handle)
        finally:
            user32.CloseClipboard()

    # Reliable fallback on systems where another process temporarily owns the
    # clipboard or the console host handles Ctrl+V unusually.
    try:
        import tkinter as tk

        root = tk.Tk()
        root.withdraw()
        root.update()
        value = root.clipboard_get()
        root.destroy()
        return value
    except Exception:
        try:
            root.destroy()
        except Exception:
            pass
        return ""



def looks_like_url(value: str) -> bool:
    lowered = value.strip().lower()
    return (
        lowered.startswith("http://")
        or lowered.startswith("https://")
        or "soundcloud.com/" in lowered
        or "spotify.com/" in lowered
    )




def clean_console_line(value: str) -> str:
    return ANSI_ESCAPE_RE.sub("", value).strip()


def short_title(value: str, width: int = 42) -> str:
    value = " ".join(value.split())
    if len(value) <= width:
        return value
    return value[: width - 1] + "…"


def progress_bar(percent: float, width: int = 26) -> str:
    percent = max(0.0, min(100.0, percent))
    filled = int(width * percent / 100.0)
    return f"{RED}{'█' * filled}{GREY}{'░' * (width - filled)}{RESET}"


def update_job(job: dict, **changes) -> None:
    with JOBS_LOCK:
        job.update(changes)


def clip_plain_text(value: str, width: int) -> str:
    value = value.replace("\r", "").replace("\n", " ")

    if width <= 0:
        return ""
    if len(value) <= width:
        return value
    if width == 1:
        return "…"

    return value[: width - 1] + "…"


def render_dashboard(input_buffer: str = "") -> None:
    """
    Draw a stable queue dashboard without wrapped-link or stale-row artifacts.
    """
    global LAST_FRAME, LAST_FRAME_HEIGHT

    if not DASHBOARD_ACTIVE:
        return

    with JOBS_LOCK:
        jobs_snapshot = [dict(job) for job in JOBS]
        status_message = STATUS_MESSAGE

    terminal_width = max(60, shutil.get_terminal_size((110, 30)).columns)
    lines: list[str] = []

    lines.append(f"{RED}{BOLD}")
    lines.append(r"  .-.   .-..-,         ,---.1 ,---.    .--.  _______3")
    lines.append(r"   \ \ / / | |         | .-.\ | .-.\  / /\ \|__   __|")
    lines.append(r"    \ V /  | |____.___ | |-' )| `-'/ / /__\ \ )| |")
    lines.append(r"     ) /   | |`----==='| |--' |   (  |  __  |(_) |")
    lines.append(r"    (_) (`-' |         | |    | |\ \ | |  |)|  | |")
    lines.append(r"         \_ )|         /(     |_| \)\|_|  (_)  `-'")
    lines.append(r"           (_)        (__)        (__)")
    lines.append(f"{RESET}")

    lines.append(f"{WHITE}{BOLD}  DOWNLOAD QUEUE{RESET}")
    lines.append(f"{GREY}  Paste SoundCloud or Spotify links at any time.")
    lines.append(f"  Type {RED}{BOLD}xxx{RESET}{GREY} to reopen setup.{RESET}")
    lines.append("")

    if not jobs_snapshot:
        lines.append(f"{GREY}  No downloads queued.{RESET}")
    else:
        for index, job in enumerate(jobs_snapshot, start=1):
            status = job.get("status", "queued")
            percent = float(job.get("percent", 0.0))
            title = short_title(job.get("title") or job.get("service", "Download"))

            if status == "queued":
                state = f"{GREY}{'QUEUED':<6}{RESET}"
            elif status == "downloading":
                state = f"{WHITE}{'ACTIVE':<6}{RESET}"
            elif status == "done":
                state = f"{GREEN}{'DONE':<6}{RESET}"
                percent = 100.0
            else:
                state = f"{RED}{'ERROR':<6}{RESET}"

            lines.append(
                f"  {WHITE}{index:02d}.{RESET} "
                f"{title:<42} "
                f"[{progress_bar(percent)}] "
                f"{WHITE}{percent:6.2f}%{RESET} "
                f"{state}"
            )

            if job.get("error"):
                error_width = max(10, terminal_width - 8)
                lines.append(
                    f"{RED}      "
                    f"{clip_plain_text(str(job['error']), error_width)}"
                    f"{RESET}"
                )

    if status_message:
        lines.append("")
        status_width = max(10, terminal_width - 4)
        lines.append(
            f"{GREY}  "
            f"{clip_plain_text(status_message, status_width)}"
            f"{RESET}"
        )

    lines.append("")
    input_width = max(1, terminal_width - 5)
    visible_input = clip_plain_text(input_buffer, input_width)
    lines.append(f"{RED}{BOLD}  > {RESET}{WHITE}{visible_input}{RESET}")

    frame = "\n".join(lines)

    if frame == LAST_FRAME:
        return

    LAST_FRAME = frame
    target_height = max(len(lines), LAST_FRAME_HEIGHT)
    LAST_FRAME_HEIGHT = len(lines)

    with PRINT_LOCK:
        print("\033[?25l\033[H", end="")

        for index in range(target_height):
            line = lines[index] if index < len(lines) else ""
            print("\033[2K", end="")
            print(line, end="")
            if index < target_height - 1:
                print()

        print("\033[?25h", end="", flush=True)



def run_process_with_progress(
    command: list[str],
    *,
    job: dict,
    service_name: str,
) -> subprocess.CompletedProcess:
    percent_patterns = [
        re.compile(r"\[download\]\s+(\d+(?:\.\d+)?)%"),
        re.compile(r"(\d+(?:\.\d+)?)\s*%"),
    ]
    title_patterns = [
        re.compile(r"^TITLE:(.+)$", re.I),
        re.compile(r"\[download\]\s+(.+?)\s+has already been recorded in the archive", re.I),
        re.compile(r"Searching for[:\s]+(.+)", re.I),
        re.compile(r"Found YouTube URL for[:\s]+(.+)", re.I),
        re.compile(r"Downloading[:\s]+[\"']?(.+?)[\"']?$", re.I),
    ]
    diagnostics: list[str] = []

    update_job(job, status="downloading", percent=0.0)

    process = subprocess.Popen(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        bufsize=0,
    )

    assert process.stdout is not None
    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
    current = ""

    def handle_event(raw: str) -> None:
        line = clean_console_line(raw)
        if not line:
            return

        if line.startswith("VJP:"):
            payload = line[4:]
            title, separator, percent_text = payload.rpartition("|")

            title = title.strip()
            if title and not looks_like_url(title):
                update_job(job, title=title)

            if separator:
                percent_match = re.search(r"(\d+(?:\.\d+)?)\s*%", percent_text)
                if percent_match:
                    try:
                        update_job(job, percent=float(percent_match.group(1)))
                    except ValueError:
                        pass
            return

        if line.startswith("VJPPOST:"):
            title = line[8:].strip()
            if title and not looks_like_url(title):
                update_job(job, title=title)
            return

        for pattern in title_patterns:
            match = pattern.search(line)
            if match:
                candidate = match.group(1).strip().strip('"')
                invalid_titles = {
                    "audio",
                    "download",
                    "downloading",
                    "track",
                    "file",
                }

                if (
                    candidate
                    and "%" not in candidate
                    and not looks_like_url(candidate)
                    and candidate.lower() not in invalid_titles
                    and len(candidate) <= 180
                ):
                    update_job(job, title=candidate)
                break

        for pattern in percent_patterns:
            match = pattern.search(line)
            if match:
                try:
                    update_job(job, percent=float(match.group(1)))
                except ValueError:
                    pass
                break

        if line.startswith("Saved:"):
            saved_path = line.split("Saved:", 1)[1].strip()
            saved_title = Path(saved_path).stem

            if saved_title:
                update_job(
                    job,
                    title=saved_title,
                    percent=100.0,
                )
            else:
                update_job(job, percent=100.0)

        lower = line.lower()
        if any(token in lower for token in (
            "error:",
            "unable to",
            "failed",
            "no matches found",
        )):
            diagnostics.append(line)

    while True:
        chunk = process.stdout.read(1)
        if not chunk:
            break

        char = decoder.decode(chunk)
        if char in ("\r", "\n"):
            handle_event(current)
            current = ""
        else:
            current += char

    if current:
        handle_event(current)

    return_code = process.wait()

    if return_code == 0:
        update_job(job, status="done", percent=100.0)
    else:
        update_job(
            job,
            status="error",
            error=diagnostics[-1] if diagnostics else f"{service_name} download failed.",
        )

    return subprocess.CompletedProcess(command, return_code)



def capture(command: list[str]) -> Optional[str]:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return None

    if result.returncode != 0:
        return None

    return (result.stdout or result.stderr).strip() or None


def ensure_pip() -> bool:
    if capture([sys.executable, "-m", "pip", "--version"]):
        return True

    warn("pip was not found. Enabling it...")
    return run([sys.executable, "-m", "ensurepip", "--upgrade"]).returncode == 0


def module_version(module: str, version_args: list[str]) -> Optional[str]:
    if importlib.util.find_spec(module) is None:
        return None
    return capture([sys.executable, "-m", module, *version_args])


def ensure_package(
    module: str,
    package: str,
    display_name: str,
    version_args: list[str],
) -> bool:
    version = module_version(module, version_args)

    if version:
        ok(f"{display_name} detected — {version.splitlines()[0]}")
        return True

    warn(f"{display_name} is missing.")

    if not ensure_pip():
        error("pip could not be enabled.")
        return False

    info(f"Installing {display_name} once...")
    result = run([sys.executable, "-m", "pip", "install", package])

    if result.returncode != 0:
        error(f"{display_name} installation failed.")
        return False

    version = module_version(module, version_args)
    if not version:
        error(f"{display_name} installed but could not be started.")
        return False

    ok(f"{display_name} installed — {version.splitlines()[0]}")
    return True


def find_ffmpeg() -> Optional[Path]:
    found = shutil.which("ffmpeg")
    if found:
        return Path(found).resolve()

    local = Path(os.environ.get("LOCALAPPDATA", ""))
    profile = Path(os.environ.get("USERPROFILE", ""))
    program_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))

    direct = [
        local / "Microsoft" / "WinGet" / "Links" / "ffmpeg.exe",
        profile / "scoop" / "shims" / "ffmpeg.exe",
        program_files / "ffmpeg" / "bin" / "ffmpeg.exe",
    ]

    for candidate in direct:
        if candidate.is_file():
            return candidate.resolve()

    patterns = [
        str(
            local
            / "Microsoft"
            / "WinGet"
            / "Packages"
            / "Gyan.FFmpeg*"
            / "**"
            / "ffmpeg.exe"
        ),
        str(program_files / "ffmpeg*" / "**" / "ffmpeg.exe"),
    ]

    for pattern in patterns:
        matches = glob.glob(pattern, recursive=True)
        if matches:
            return Path(matches[0]).resolve()

    return None


def ensure_ffmpeg() -> Optional[Path]:
    found = find_ffmpeg()

    if found:
        version = capture([str(found), "-version"])
        version_line = version.splitlines()[0] if version else str(found)
        ok(f"FFmpeg detected — {version_line}")
        return found

    warn("FFmpeg is missing.")
    winget = shutil.which("winget")

    if not winget:
        error("Winget is unavailable. Install FFmpeg manually.")
        return None

    info("Installing FFmpeg once through Winget...")
    result = run([
        winget,
        "install",
        "--id", "Gyan.FFmpeg",
        "--exact",
        "--source", "winget",
        "--accept-package-agreements",
        "--accept-source-agreements",
    ])

    if result.returncode != 0:
        error("FFmpeg installation failed.")
        return None

    found = find_ffmpeg()

    if found:
        ok(f"FFmpeg installed — {found}")
        return found

    error("FFmpeg was installed but is not visible yet. Restart Windows.")
    return None


def browser_candidates() -> list[dict[str, str]]:
    """
    Detect all usable browser profiles, not only each browser's Default profile.

    Chromium-family browsers keep both the full profile path and the standard
    profile name because yt-dlp may resolve one form more reliably than the
    other. Opera GX keeps its working explicit full-path behavior.
    """
    appdata = Path(os.environ.get("APPDATA", ""))
    local = Path(os.environ.get("LOCALAPPDATA", ""))

    candidates: list[dict[str, str]] = []

    def add_candidate(
        label: str,
        browser: str,
        profile_path: Path,
        profile_arg: Optional[str] = None,
    ) -> None:
        if not profile_path.is_dir():
            return

        item = {
            "label": label,
            "browser": browser,
            "profile": str(profile_path),
            "profile_arg": profile_arg or str(profile_path),
        }

        key = (item["browser"], item["profile"])
        if not any((x["browser"], x["profile"]) == key for x in candidates):
            candidates.append(item)

    def add_chromium_profiles(
        browser_label: str,
        browser_id: str,
        user_data_root: Path,
    ) -> None:
        if not user_data_root.is_dir():
            return

        profile_dirs: list[Path] = []

        default = user_data_root / "Default"
        if default.is_dir():
            profile_dirs.append(default)

        profile_dirs.extend(
            sorted(
                path
                for path in user_data_root.glob("Profile *")
                if path.is_dir()
            )
        )

        if not profile_dirs and (
            (user_data_root / "Network" / "Cookies").is_file()
            or (user_data_root / "Cookies").is_file()
        ):
            add_candidate(
                browser_label,
                browser_id,
                user_data_root,
                str(user_data_root),
            )
            return

        for profile_dir in profile_dirs:
            profile_name = profile_dir.name
            readable_name = "Default" if profile_name == "Default" else profile_name
            add_candidate(
                f"{browser_label} — {readable_name}",
                browser_id,
                profile_dir,
                profile_name,
            )

    add_candidate(
        "Opera GX",
        "opera",
        appdata / "Opera Software" / "Opera GX Stable",
    )
    add_candidate(
        "Opera",
        "opera",
        appdata / "Opera Software" / "Opera Stable",
    )

    add_chromium_profiles(
        "Google Chrome",
        "chrome",
        local / "Google" / "Chrome" / "User Data",
    )
    add_chromium_profiles(
        "Google Chrome Beta",
        "chrome",
        local / "Google" / "Chrome Beta" / "User Data",
    )
    add_chromium_profiles(
        "Google Chrome Dev",
        "chrome",
        local / "Google" / "Chrome Dev" / "User Data",
    )
    add_chromium_profiles(
        "Google Chrome Canary",
        "chrome",
        local / "Google" / "Chrome SxS" / "User Data",
    )
    add_chromium_profiles(
        "Microsoft Edge",
        "edge",
        local / "Microsoft" / "Edge" / "User Data",
    )
    add_chromium_profiles(
        "Microsoft Edge Beta",
        "edge",
        local / "Microsoft" / "Edge Beta" / "User Data",
    )
    add_chromium_profiles(
        "Brave",
        "brave",
        local / "BraveSoftware" / "Brave-Browser" / "User Data",
    )
    add_chromium_profiles(
        "Vivaldi",
        "vivaldi",
        local / "Vivaldi" / "User Data",
    )
    add_chromium_profiles(
        "Chromium",
        "chromium",
        local / "Chromium" / "User Data",
    )

    firefox_root = appdata / "Mozilla" / "Firefox" / "Profiles"
    if firefox_root.is_dir():
        for profile_dir in sorted(firefox_root.iterdir()):
            if profile_dir.is_dir():
                add_candidate(
                    f"Firefox — {profile_dir.name}",
                    "firefox",
                    profile_dir,
                    str(profile_dir),
                )

    return candidates


def load_raw_config() -> dict:
    if not CONFIG_FILE.exists():
        return {}

    try:
        return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def save_config(config: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2), encoding="utf-8")


def choose_output_directory(config: dict) -> Path:
    saved = config.get("output_directory")

    if saved:
        path = Path(saved)
        if confirm(f"Use saved output directory?\n      {path}", default=True):
            path.mkdir(parents=True, exist_ok=True)
            return path

    stage("Output directory")

    default = Path.home() / "Desktop" / "VJ-P1RAT3 Downloads"
    print(f"{GREY}  Enter the folder where all SoundCloud and Spotify files should go.")
    print(f"  Press Enter to use:{RESET}")
    print(f"{WHITE}      {default}{RESET}\n")

    while True:
        value = prompt("Output directory: ").strip().strip('"')
        path = Path(value).expanduser() if value else default

        try:
            path.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            error(f"Could not create or access that directory: {exc}")
            continue

        config["output_directory"] = str(path.resolve())
        save_config(config)
        ok(f"Output directory saved: {path.resolve()}")
        return path.resolve()


def choose_browser_profile(config: dict) -> dict:
    browser = config.get("browser")
    profile = config.get("browser_profile")

    if browser and profile and Path(profile).exists():
        label = config.get("browser_label", browser)
        ok(f"Browser profile: {label}")
        print(f"{GREY}      {profile}{RESET}")
        return config

    stage("Browser profile setup")
    info("Searching for browser profile/cookie folders...")

    candidates = browser_candidates()

    if candidates:
        for index, item in enumerate(candidates, start=1):
            print(
                f"\n  {RED}{BOLD}[{index}]{RESET} "
                f"{WHITE}{item['label']}{RESET}\n"
                f"      {GREY}{item['profile']}{RESET}"
            )

        manual_index = len(candidates) + 1
        print(
            f"\n  {RED}{BOLD}[{manual_index}]{RESET} "
            f"{WHITE}Enter a browser profile manually{RESET}"
        )

        while True:
            print()
            choice = prompt("Select browser number: ")

            try:
                selected_index = int(choice)
            except ValueError:
                warn("Enter one of the browser numbers shown above.")
                continue

            if 1 <= selected_index <= len(candidates):
                item = candidates[selected_index - 1]
                config.update({
                    "browser": item["browser"],
                    "browser_profile": item["profile"],
                    "browser_profile_arg": item.get("profile_arg", item["profile"]),
                    "browser_label": item["label"],
                })
                save_config(config)
                ok(f"Selected browser profile: {item['label']}")
                return config

            if selected_index == manual_index:
                break

            warn("That browser number is not in the list.")

    else:
        warn("No standard browser profile was detected.")

    print()
    browser = prompt(
        "Browser name "
        "(opera/chrome/edge/firefox/brave/vivaldi/chromium): "
    ).lower()

    path = Path(
        prompt("Browser profile folder: ").strip('"')
    ).expanduser()

    config.update({
        "browser": browser,
        "browser_profile": str(path),
        "browser_profile_arg": str(path),
        "browser_label": browser,
    })
    save_config(config)
    ok("Custom browser profile saved.")
    return config


def is_valid_soundcloud_cookie_file(path: Path) -> tuple[bool, int]:
    try:
        cookie_text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return False, 0

    first_nonempty = next(
        (line.strip() for line in cookie_text.splitlines() if line.strip()),
        "",
    )

    if not (
        first_nonempty.startswith("# Netscape HTTP Cookie File")
        or first_nonempty.startswith("# HTTP Cookie File")
    ):
        return False, 0

    count = sum(
        1
        for line in cookie_text.splitlines()
        if "soundcloud.com" in line.lower()
        and not line.lstrip().startswith("#")
    )
    return count > 0, count


def find_recent_cookie_exports() -> list[Path]:
    home = Path.home()
    roots = [
        home / "Downloads",
        home / "Desktop",
        Path(os.environ.get("USERPROFILE", "")) / "Downloads",
    ]

    matches: list[Path] = []
    seen: set[str] = set()

    for root in roots:
        if not root.is_dir():
            continue

        for pattern in ("cookies*.txt", "*cookies*.txt", "*.txt"):
            for path in root.glob(pattern):
                if not path.is_file():
                    continue

                key = str(path.resolve()).lower()
                if key in seen:
                    continue
                seen.add(key)

                valid, _ = is_valid_soundcloud_cookie_file(path)
                if valid:
                    matches.append(path)

    return sorted(
        matches,
        key=lambda path: path.stat().st_mtime,
        reverse=True,
    )


def choose_cookie_file_with_dialog() -> Optional[Path]:
    try:
        import tkinter as tk
        from tkinter import filedialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)

        selected = filedialog.askopenfilename(
            title="Select exported SoundCloud cookies.txt",
            filetypes=[
                ("Cookie text files", "*.txt"),
                ("All files", "*.*"),
            ],
            initialdir=str(Path.home() / "Downloads"),
        )
        root.destroy()

        return Path(selected) if selected else None

    except Exception:
        value = prompt("Path to exported cookies.txt: ").strip().strip('"')
        return Path(value).expanduser() if value else None


def save_imported_cookie_file(source: Path, config: dict) -> bool:
    valid, count = is_valid_soundcloud_cookie_file(source)

    if not valid:
        error("That file is not a valid Netscape cookies.txt with SoundCloud cookies.")
        return False

    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, COOKIE_FILE)
    except OSError as exc:
        error(f"Could not copy the cookie file: {exc}")
        return False

    config["cookie_file"] = str(COOKIE_FILE)
    config["cookie_source"] = "manual"
    save_config(config)

    ok(f"Imported {count} SoundCloud cookie record(s).")
    print()
    print(f"{GREEN}{BOLD}  Cookie setup complete. The browser may remain open. :-){RESET}")
    return True


def import_manual_cookie_file(config: dict) -> bool:
    browser = config.get("browser", "")
    label = config.get("browser_label", browser)

    stage("Cookie export")

    if browser in {"chrome", "edge", "brave", "vivaldi", "chromium"}:
        print(f"{WHITE}{BOLD}  Export SoundCloud cookies with a browser extension.{RESET}")
        print(f"{GREY}  Recommended: Get cookies.txt LOCALLY for Chrome-compatible browsers.{RESET}\n")
        print(f"{WHITE}  Steps:{RESET}")
        print(f"{GREY}  1. Install the extension.")
        print("  2. Open SoundCloud and log in.")
        print("  3. Wait until the page fully loads.")
        print("  4. Open the extension.")
        print("  5. Press Export cookies.")
        print("  6. Save cookies.txt in Downloads.")
        print(f"  7. Return here and press Enter.{RESET}\n")

        if confirm("Open the extension page now?", default=True):
            webbrowser.open(
                "https://chromewebstore.google.com/detail/get-cookiestxt-locally/"
                "cclelndahbckbenkjhflpdbgdldlbecc"
            )

    elif browser == "firefox":
        print(f"{WHITE}{BOLD}  Export SoundCloud cookies with a Firefox extension.{RESET}")
        print(f"{GREY}  Use a conforming extension such as cookies.txt for Firefox.{RESET}\n")
        print(f"{WHITE}  Steps:{RESET}")
        print(f"{GREY}  1. Install an extension that exports Netscape cookies.txt.")
        print("  2. Open SoundCloud and log in.")
        print("  3. Wait until the page fully loads.")
        print("  4. Open the extension.")
        print("  5. Export cookies for the current SoundCloud page.")
        print("  6. Save cookies.txt in Downloads.")
        print(f"  7. Return here and press Enter.{RESET}\n")

    else:
        print(f"{WHITE}{BOLD}  Export SoundCloud cookies as Netscape cookies.txt.{RESET}\n")
        print(f"{GREY}  1. Log into SoundCloud in {label}.")
        print("  2. Wait until the page fully loads.")
        print("  3. Use a conforming cookie-export extension.")
        print("  4. Export cookies for SoundCloud.")
        print("  5. Save cookies.txt in Downloads.")
        print(f"  6. Return here and press Enter.{RESET}\n")

    input(f"{RED}{BOLD}  Press Enter after exporting cookies.txt...{RESET}")

    recent = find_recent_cookie_exports()

    if recent:
        newest = recent[0]
        valid, count = is_valid_soundcloud_cookie_file(newest)

        print(f"\n{WHITE}  Found a valid SoundCloud cookie export:{RESET}")
        print(f"{GREY}      {newest}")
        print(f"      {count} SoundCloud cookie record(s){RESET}")

        if confirm("Use this file?", default=True):
            return save_imported_cookie_file(newest, config)

    info("Opening a file picker...")
    selected = choose_cookie_file_with_dialog()

    if selected is None:
        warn("Cookie import was cancelled.")
        return False

    return save_imported_cookie_file(selected, config)


def validate_browser_cookies(config: dict) -> bool:
    """
    Export or import SoundCloud cookies during setup and save them into the
    program-data folder for later downloads.
    """
    profile = Path(config["browser_profile"])
    browser = config["browser"]
    label = config.get("browser_label", browser)

    extension_export_browsers = {
        "chrome",
        "edge",
        "brave",
        "vivaldi",
        "chromium",
        "firefox",
    }

    if browser in extension_export_browsers:
        return import_manual_cookie_file(config)

    stage("Cookie setup")

    print(f"{WHITE}  Browser selected: {label}{RESET}")
    print(f"{GREY}      {profile}{RESET}\n")
    print(f"{WHITE}{BOLD}  Do this once before exporting cookies:{RESET}")
    print(f"{GREY}  1. Open {label}.")
    print("  2. Log into SoundCloud.")
    print("  3. Wait until the SoundCloud page fully loads.")
    print(f"  4. Close {label} completely.")
    print("  5. Close any remaining browser processes in Task Manager.")
    print(f"  6. Return here and press Enter.{RESET}\n")

    input(f"{RED}{BOLD}  Press Enter after the browser is fully closed...{RESET}")

    if not profile.exists():
        error("The selected browser profile folder does not exist.")
        return False

    info("Reading and exporting cookies locally with yt-dlp...")

    try:
        from yt_dlp.cookies import extract_cookies_from_browser

        configured_arg = config.get("browser_profile_arg", str(profile))
        attempts = [configured_arg]

        if str(profile) not in attempts:
            attempts.append(str(profile))

        cookie_jar = None
        last_exception = None

        for profile_arg in attempts:
            try:
                info(f"Trying profile: {profile_arg}")
                candidate_jar = extract_cookies_from_browser(
                    browser,
                    profile_arg,
                )
                cookie_jar = candidate_jar
                if any(True for _ in candidate_jar):
                    config["browser_profile_arg"] = profile_arg
                    save_config(config)
                    break
            except Exception as exc:
                last_exception = exc

        if cookie_jar is None:
            raise last_exception or RuntimeError("No cookie jar was returned.")

    except Exception as exc:
        error("yt-dlp could not read cookies from this browser profile.")
        print(f"{GREY}      {type(exc).__name__}: {exc}{RESET}")
        warn("Close every process belonging to the selected browser, then retry.")
        return False

    soundcloud_cookies = [
        cookie
        for cookie in cookie_jar
        if "soundcloud.com" in (cookie.domain or "").lower()
    ]

    if not soundcloud_cookies:
        error("The browser profile was read, but no SoundCloud cookies were found.")
        warn("Open SoundCloud in this exact browser profile and log in first.")
        return False

    try:
        cookie_jar.save(
            str(COOKIE_FILE),
            ignore_discard=True,
            ignore_expires=True,
        )
    except Exception as exc:
        error(f"Could not save the exported cookie file: {exc}")
        return False

    config["cookie_file"] = str(COOKIE_FILE)
    config["cookie_source"] = "browser"
    save_config(config)

    ok(f"Found {len(soundcloud_cookies)} SoundCloud cookie record(s).")
    ok(f"Saved cookie file: {COOKIE_FILE}")
    print()
    print(f"{GREEN}{BOLD}  You can open the browser again now. :-){RESET}")
    print(f"{GREY}  VJ-P1RAT3 will use the exported cookie file for downloads.{RESET}")
    return True


def ensure_valid_browser(config: dict) -> dict:
    while True:
        if validate_browser_cookies(config):
            return config

        print()
        if confirm(
            "Retry this browser profile after reopening SoundCloud and closing the browser?",
            default=True,
        ):
            continue

        config.pop("browser", None)
        config.pop("browser_profile", None)
        config.pop("browser_profile_arg", None)
        config.pop("browser_label", None)
        save_config(config)
        config = choose_browser_profile(config)

def get_cookie_file(config: dict) -> Optional[Path]:
    saved = config.get("cookie_file")
    path = Path(saved) if saved else COOKIE_FILE
    return path if path.is_file() else None


def clean_url(value: str) -> str:
    return value.strip().strip('"').strip("'")


def detect_service(url: str) -> Optional[str]:
    lower = url.lower()

    if "soundcloud.com/" in lower:
        return "soundcloud"

    if "open.spotify.com/" in lower or lower.startswith("spotify:"):
        return "spotify"

    return None


def prepare_soundcloud_archive(output_dir: Path) -> Optional[Path]:
    """
    Keep SoundCloud archive state inside VJ-P1RAT3 Data.

    If an older build left the archive in the download folder, migrate its
    contents once. The destination archive is created even when no old archive
    exists, and is checked for write access before yt-dlp starts.
    """
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    legacy_archive = output_dir / ".vj_p1rat3_soundcloud_archive.txt"

    try:
        if legacy_archive.is_file() and legacy_archive.resolve() != SOUNDCLOUD_ARCHIVE.resolve():
            old_lines = legacy_archive.read_text(encoding="utf-8", errors="ignore").splitlines()
            new_lines = []
            if SOUNDCLOUD_ARCHIVE.is_file():
                new_lines = SOUNDCLOUD_ARCHIVE.read_text(
                    encoding="utf-8",
                    errors="ignore",
                ).splitlines()

            merged = list(dict.fromkeys([*new_lines, *old_lines]))
            SOUNDCLOUD_ARCHIVE.write_text(
                "\n".join(merged) + ("\n" if merged else ""),
                encoding="utf-8",
            )
            legacy_archive.unlink()
            info("Migrated the old SoundCloud archive into VJ-P1RAT3 Data.")

        SOUNDCLOUD_ARCHIVE.touch(exist_ok=True)

        # Verify the archive is writable without changing its contents.
        with SOUNDCLOUD_ARCHIVE.open("a", encoding="utf-8"):
            pass
    except OSError as exc:
        return None

    return SOUNDCLOUD_ARCHIVE


AUDIO_EXTENSIONS = {".mp3", ".m4a", ".opus", ".flac", ".ogg", ".wav"}


def audio_files_under(directory: Path) -> set[Path]:
    if not directory.exists():
        return set()

    return {
        path.resolve()
        for path in directory.rglob("*")
        if path.is_file() and path.suffix.lower() in AUDIO_EXTENSIONS
    }


def soundcloud_download(
    url: str,
    output_dir: Path,
    config: dict,
    ffmpeg: Path,
    job: dict,
) -> int:
    output_dir.mkdir(parents=True, exist_ok=True)

    is_playlist = "/sets/" in url.lower()
    archive = None

    if is_playlist:
        archive = prepare_soundcloud_archive(output_dir)
        if archive is None:
            update_job(
                job,
                status="error",
                error="Could not prepare the SoundCloud playlist archive.",
            )
            return 1

    if is_playlist:
        output = str(
            output_dir
            / "%(playlist_title)s"
            / r"%(playlist_index&{:02d} - |)s%(title)s.%(ext)s"
        )
    else:
        output = str(
            output_dir / r"%(playlist_index&{:02d} - |)s%(title)s.%(ext)s"
        )

    before_files = audio_files_under(output_dir)

    def build_command(use_cookies: bool) -> list[str]:
        command = [
            sys.executable,
            "-m",
            "yt_dlp",
            "--ignore-config",
            "--yes-playlist",
            "--no-simulate",
            "--newline",
            "--no-abort-on-error",
            "--windows-filenames",
            "--ffmpeg-location",
            str(ffmpeg.parent),
            "--format",
            "bestaudio/best",
            "--extract-audio",
            "--audio-format",
            "mp3",
            "--audio-quality",
            "0",
            "--embed-metadata",
            "--embed-thumbnail",
            "--progress-template",
            "download:VJP:%(info.title)s|%(progress._percent_str)s",
            "--progress-template",
            "postprocess:VJPPOST:%(info.title)s",
            "--output",
            output,
        ]

        cookie_file = get_cookie_file(config)
        if use_cookies and cookie_file is not None:
            command.extend(["--cookies", str(cookie_file)])

        if archive is not None:
            command.extend(["--download-archive", str(archive)])

        command.append(url)
        return command

    cookie_file = get_cookie_file(config)
    first_uses_cookies = cookie_file is not None

    result = run_process_with_progress(
        build_command(first_uses_cookies),
        job=job,
        service_name="SoundCloud",
    )

    # Public tracks often work without cookies even when an exported cookie
    # file has expired or become invalid.
    if result.returncode != 0 and first_uses_cookies:
        update_job(
            job,
            status="downloading",
            percent=0.0,
            error="",
        )
        result = run_process_with_progress(
            build_command(False),
            job=job,
            service_name="SoundCloud",
        )

    after_files = [
        path
        for path in audio_files_under(output_dir)
        if path not in before_files
    ]

    if after_files:
        newest = max(after_files, key=lambda path: path.stat().st_mtime)
        update_job(
            job,
            title=newest.stem,
            status="done",
            percent=100.0,
            error="",
        )
        return 0

    if result.returncode == 0:
        # A playlist entry may have been skipped by the playlist archive, or
        # yt-dlp may have found an already-existing output file.
        update_job(job, status="done", percent=100.0, error="")
        return 0

    return result.returncode



def spotify_download(
    url: str,
    output_dir: Path,
    ffmpeg: Path,
    job: dict,
) -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    stale_archive = SPOTIFY_ARCHIVE
    try:
        if stale_archive.is_file():
            stale_archive.unlink()
            info("Removed stale Spotify archive from an older build.")
    except OSError:
        pass

    # Older builds used the unsupported placeholder {list-position:02d}.
    # On Windows, the colon caused spotDL to leave a malformed literal file.
    for malformed_name in (
        "{list-position",
        "{list-position - {artists} - {title}.{output-ext}",
        "{list-position:02d} - {artists} - {title}.{output-ext}",
    ):
        malformed_path = output_dir / malformed_name
        try:
            if malformed_path.is_file():
                malformed_path.unlink()
                info(f"Removed malformed leftover file: {malformed_path.name}")
        except OSError:
            pass

    lowered_url = url.lower()

    if "/playlist/" in lowered_url:
        output = str(
            output_dir
            / "{list-name}"
            / "{artists} - {title}.{output-ext}"
        )
    elif "/album/" in lowered_url:
        output = str(
            output_dir
            / "{album}"
            / "{artists} - {title}.{output-ext}"
        )
    else:
        output = str(
            output_dir / "{artists} - {title}.{output-ext}"
        )

    command = [
        sys.executable,
        "-m",
        "spotdl",
        "download",
        url,
        "--format",
        "mp3",
        "--bitrate",
        "320k",
        "--output",
        output,
        "--overwrite",
        "skip",
        "--print-errors",
        "--ffmpeg",
        str(ffmpeg),
    ]

    before_files = audio_files_under(output_dir)
    result = run_process_with_progress(command, job=job, service_name="Spotify")

    if result.returncode == 0:
        downloaded_audio = [
            path
            for path in audio_files_under(output_dir)
            if path not in before_files
        ]

        if downloaded_audio:
            newest = max(downloaded_audio, key=lambda path: path.stat().st_mtime)
            update_job(
                job,
                title=newest.stem,
                status="done",
                percent=100.0,
            )
        else:
            update_job(
                job,
                status="error",
                error="spotDL finished without creating an audio file.",
            )
            return 1

    return result.returncode


def existing_environment() -> Optional[Path]:
    """
    Quietly verify that the saved environment is still usable.

    Returns FFmpeg when yt-dlp, spotDL, FFmpeg, configuration, output folder,
    and exported cookies are all present. Otherwise returns None and normal
    setup will run.
    """
    if module_version("yt_dlp", ["--version"]) is None:
        return None

    if module_version("spotdl", ["--version"]) is None:
        return None

    ffmpeg = find_ffmpeg()
    if ffmpeg is None:
        return None

    return ffmpeg


def saved_setup_is_valid(config: dict) -> bool:
    output = config.get("output_directory")
    browser = config.get("browser")
    profile = config.get("browser_profile")
    cookie_file = get_cookie_file(config)

    if not output or not browser or not profile or cookie_file is None:
        return False

    if not Path(output).exists():
        return False

    if not Path(profile).exists():
        return False

    return True


def run_manual_setup(config: dict) -> tuple[dict, Path, Path]:
    """
    Re-run output-directory and browser-cookie setup.

    Existing values are cleared so the user is actively asked again.
    """
    stage("Manual setup")

    config.pop("output_directory", None)
    config.pop("browser", None)
    config.pop("browser_profile", None)
    config.pop("browser_profile_arg", None)
    config.pop("browser_label", None)
    config.pop("cookie_file", None)
    config.pop("cookie_source", None)

    try:
        if COOKIE_FILE.exists():
            COOKIE_FILE.unlink()
    except OSError:
        pass

    save_config(config)

    ffmpeg = dependency_check()
    if ffmpeg is None:
        raise RuntimeError("Dependency setup failed.")

    output_dir = choose_output_directory(config)
    config = choose_browser_profile(config)
    config = ensure_valid_browser(config)

    return config, output_dir, ffmpeg


def dependency_check() -> Optional[Path]:
    stage("System check")

    if not ensure_package(
        "yt_dlp",
        "yt-dlp[default,curl-cffi]",
        "yt-dlp",
        ["--version"],
    ):
        return None

    if not ensure_package(
        "spotdl",
        "spotdl",
        "spotDL",
        ["--version"],
    ):
        return None

    return ensure_ffmpeg()


def process_download_queue(
    download_queue: "queue.Queue[dict | None]",
    output_dir: Path,
    config: dict,
    ffmpeg: Path,
) -> None:
    while True:
        job = download_queue.get()

        try:
            if job is None:
                return

            if job["service"] == "soundcloud":
                soundcloud_download(job["url"], output_dir, config, ffmpeg, job)
            elif job["service"] == "spotify":
                spotify_download(job["url"], output_dir, ffmpeg, job)
            else:
                update_job(job, status="error", error="Unsupported service.")

        except Exception as exc:
            update_job(job, status="error", error=f"{type(exc).__name__}: {exc}")
        finally:
            download_queue.task_done()


def initial_job_title(url: str, service: str) -> str:
    clean = url.split("?", 1)[0].rstrip("/")
    lowered = clean.lower()

    if service == "soundcloud":
        try:
            parts = [
                unquote(part)
                for part in urlparse(clean).path.split("/")
                if part
            ]
            if parts:
                slug = parts[-1].replace("-", " ").replace("_", " ").strip()
                if slug:
                    return slug
        except Exception:
            pass
        return "SoundCloud track"

    if service == "spotify":
        if "/playlist/" in lowered:
            return "Spotify playlist"
        if "/album/" in lowered:
            return "Spotify album"
        return "Spotify track"

    return "Audio download"


def main() -> int:
    global STATUS_MESSAGE, LAST_FRAME, DASHBOARD_ACTIVE, LAST_FRAME_HEIGHT

    enable_ansi()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    banner()

    config = load_raw_config()
    ffmpeg = existing_environment()

    first_run_or_error = not saved_setup_is_valid(config) or ffmpeg is None

    if first_run_or_error:
        ffmpeg = dependency_check()
        if ffmpeg is None:
            error("Setup could not be completed.")
            input("\nPress Enter to close...")
            return 1

        output_dir = choose_output_directory(config)
        config = choose_browser_profile(config)
        config = ensure_valid_browser(config)
    else:
        output_dir = Path(config["output_directory"])
        output_dir.mkdir(parents=True, exist_ok=True)

    download_queue: "queue.Queue[dict | None]" = queue.Queue()
    worker = threading.Thread(
        target=process_download_queue,
        args=(download_queue, output_dir, config, ffmpeg),
        daemon=True,
    )
    worker.start()

    input_buffer = ""
    last_render = 0.0
    clear()
    disable_console_echo()

    try:
        while True:
            now = time.monotonic()
            if now - last_render >= 0.25:
                render_dashboard(input_buffer)
                last_render = now
    
            while msvcrt.kbhit():
                char = msvcrt.getwch()
    
                if char in ("\x00", "\xe0"):
                    if msvcrt.kbhit():
                        msvcrt.getwch()
                    continue
    
                if char == "\x03":
                    return 0
    
                if char == "\b":
                    input_buffer = input_buffer[:-1]
                    render_dashboard(input_buffer)
                    continue
    
                if char in ("\r", "\n"):
                    value = clean_url(input_buffer)
                    input_buffer = ""
                    STATUS_MESSAGE = ""
                    clear_input_line()

                    if not value:
                        render_dashboard(input_buffer)
                        continue

                    if value.lower() == "xxx":
                        if download_queue.unfinished_tasks:
                            STATUS_MESSAGE = "Setup is unavailable while downloads are active or queued."
                            render_dashboard(input_buffer)
                            continue

                        DASHBOARD_ACTIVE = False
                        LAST_FRAME = ""
                        LAST_FRAME_HEIGHT = 0
                        restore_console_echo()
                        clear()

                        try:
                            config, output_dir, ffmpeg = run_manual_setup(config)
                            STATUS_MESSAGE = "Setup updated."
                        except RuntimeError as exc:
                            STATUS_MESSAGE = str(exc)
                        finally:
                            download_queue.put(None)
                            worker.join(timeout=2)

                            download_queue = queue.Queue()
                            worker = threading.Thread(
                                target=process_download_queue,
                                args=(download_queue, output_dir, config, ffmpeg),
                                daemon=True,
                            )
                            worker.start()

                            clear()
                            disable_console_echo()
                            DASHBOARD_ACTIVE = True
                            LAST_FRAME = ""
                            LAST_FRAME_HEIGHT = 0

                        render_dashboard(input_buffer)
                        continue

                    service = detect_service(value)
                    if service is None:
                        STATUS_MESSAGE = "Only SoundCloud and Spotify links are supported."
                        render_dashboard(input_buffer)
                        continue
    
                    job = {
                        "url": value,
                        "service": service,
                        "title": initial_job_title(value, service),
                        "status": "queued",
                        "percent": 0.0,
                        "error": "",
                    }
    
                    with JOBS_LOCK:
                        JOBS.append(job)
    
                    download_queue.put(job)
                    STATUS_MESSAGE = ""
                    render_dashboard(input_buffer)
                    continue
    
                if char == "\x16":
                    pasted = read_clipboard_text()
                    pasted_lines = [
                        line.strip()
                        for line in pasted.replace("\r", "\n").split("\n")
                        if line.strip()
                    ]

                    if pasted_lines:
                        input_buffer += pasted_lines[0]
                        STATUS_MESSAGE = ""
                    else:
                        STATUS_MESSAGE = "Clipboard does not contain readable text."

                    render_dashboard(input_buffer)
                    continue

                if char.isprintable():
                    input_buffer += char
                    render_dashboard(input_buffer)
    
            time.sleep(0.02)
    
    
    finally:
        restore_console_echo()
        print("\033[?25h", end="", flush=True)

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:
        enable_ansi()
        print()
        error("VJ-P1RAT3 encountered an unexpected error.")
        print(f"{GREY}  {type(exc).__name__}: {exc}{RESET}")
        print()
        input("Press Enter to close...")
        raise
