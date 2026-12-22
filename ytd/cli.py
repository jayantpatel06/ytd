"""
ytd/cli.py — Entry point for the ytd application (GUI and CLI).
"""

import argparse
import os
import sys


def _attach_console():
    """Preserve redirected streams and give windowed libraries usable handles."""
    if sys.platform == "win32" and (sys.stdout is None or sys.stderr is None):
        import ctypes
        ctypes.windll.kernel32.AttachConsole(-1)
        for name in ("stdout", "stderr"):
            if getattr(sys, name) is None:
                try:
                    stream = open("CONOUT$", "w", encoding="utf-8", errors="replace", buffering=1)
                except OSError:
                    stream = open(os.devnull, "w", encoding="utf-8")
                setattr(sys, name, stream)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")


def _get_icon_path() -> str:
    """Return path to the icon across frozen exe, installed, or source modes."""
    candidates = []
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", "")
        if meipass:
            candidates.append(os.path.join(meipass, "assets", "ytd_icon.ico"))
            candidates.append(os.path.join(meipass, "ytd_icon.ico"))
        exe_dir = os.path.dirname(sys.executable)
        candidates.append(os.path.join(exe_dir, "ytd_icon.ico"))
        candidates.append(os.path.join(exe_dir, "assets", "ytd_icon.ico"))
    else:
        candidates.append(os.path.join(os.path.dirname(__file__), "..", "assets", "ytd_icon.ico"))

    local_appdata = os.environ.get("LOCALAPPDATA", "")
    if local_appdata:
        candidates.append(os.path.join(local_appdata, "Programs", "YTD", "ytd_icon.ico"))

    for c in candidates:
        if c and os.path.exists(c):
            return os.path.abspath(c)
    return ""


def get_default_download_dir() -> str:
    """Return user's standard Downloads folder across Windows, Linux, and macOS."""
    if sys.platform == "win32":
        try:
            import winreg
            sub_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub_key) as key:
                val, _ = winreg.QueryValueEx(key, "{374DE290-123F-4565-9164-39C4925E467B}")
                expanded = os.path.expandvars(val)
                if os.path.isabs(expanded):
                    return os.path.abspath(expanded)
        except Exception:
            pass

    if sys.platform.startswith("linux"):
        xdg_config = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
        user_dirs_file = os.path.join(xdg_config, "user-dirs.dirs")
        if os.path.isfile(user_dirs_file):
            try:
                with open(user_dirs_file, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        line = line.strip()
                        if line.startswith("XDG_DOWNLOAD_DIR="):
                            val = line.split("=", 1)[1].strip("\"'")
                            val = val.replace("$HOME", os.path.expanduser("~"))
                            if os.path.isabs(val):
                                return os.path.abspath(val)
            except Exception:
                pass

    return os.path.join(os.path.expanduser("~"), "Downloads")


def main():
    _attach_console()

    parser = argparse.ArgumentParser(
        prog="ytd",
        description="YouTube and multi-site video downloader powered by yt-dlp.",
    )
    parser.add_argument("url", nargs="?", help="Video or playlist URL to download")
    parser.add_argument("--gui", action="store_true", help="Launch the GUI")
    parser.add_argument(
        "-q", "--quality", default="1080",
        choices=["360", "480", "720", "1080", "1440", "2160"],
        help="Maximum video height in pixels (default: 1080)",
    )
    parser.add_argument("-o", "--output", default=None, help="Output directory (default: Downloads folder)")
    parser.add_argument("--playlist", action="store_true", help="Download complete playlist")
    parser.add_argument("-a", "--audio-only", action="store_true", help="Download audio only as MP3")
    from ytd import __version__
    parser.add_argument("--version", action="version", version=f"ytd {__version__}")

    parser.add_argument("--check-bundle", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--uninstall", action="store_true", help="Remove the installed desktop app")
    parser.add_argument("--yes", action="store_true", help="Confirm Linux uninstallation without prompting")
    args = parser.parse_args()
    if args.yes and not args.uninstall:
        parser.error("--yes requires --uninstall")
    if args.uninstall:
        if any(arg not in ("--uninstall", "--yes") for arg in sys.argv[1:]):
            parser.error("Run --uninstall separately from download options.")
        from ytd.uninstall import uninstall
        try:
            uninstall(args.yes)
        except (ValueError, OSError, EOFError, RuntimeError) as exc:
            sys.exit(f"[ytd] Uninstall failed: {exc}")
        return
    if args.check_bundle:
        if not getattr(sys, "frozen", False):
            parser.error("--check-bundle requires a standalone build")
        from ytd.runtime import check_bundle
        check_bundle()
        return

    if args.gui or args.url is None:
        try:
            from ytd.gui import run_gui
            if sys.platform == "win32" and getattr(sys, "frozen", False):
                from ytd.shortcut import ensure_shortcut
                ensure_shortcut()
            run_gui(url=args.url or "", quality=args.quality, audio=args.audio_only,
                    playlist=args.playlist, folder=args.output)
        except Exception as exc:
            message = (f"Unable to open the desktop app. Check that Tk and a graphical "
                       f"desktop are available, or use ytd URL from a terminal.\n{exc}")
            print(message, file=sys.stderr)
            if sys.platform == "win32" and getattr(sys, "frozen", False):
                import ctypes
                ctypes.windll.user32.MessageBoxW(None, message, "YouTube Downloader", 0x10)
            sys.exit(1)
        return

    try:
        from ytd.download import download
        if args.output == "":
            parser.error("Provide an output folder or use -o . for the current directory.")
        target = download(args.url, args.output or get_default_download_dir(), args.quality,
                          args.audio_only, args.playlist)
        print(f"[ytd] Saved: {target}")
    except KeyboardInterrupt:
        print("[ytd] Download cancelled.", file=sys.stderr)
        sys.exit(130)
    except Exception as exc:
        print(f"[ytd] Error: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
