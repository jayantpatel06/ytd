"""Optional first-run desktop shortcut for the Windows portable app."""

from pathlib import Path
import sys


def ensure_shortcut():
    if sys.platform != "win32" or not getattr(sys, "frozen", False):
        return
    try:
        from win32com.client import Dispatch

        exe = Path(sys.executable)
        # Respect Setup's Desktop checkbox and leave installed shortcuts alone.
        if any(exe.parent.glob("unins*.exe")):
            return
        shell = Dispatch("WScript.Shell")
        desktop = shell.SpecialFolders("Desktop")
        if not desktop or not Path(desktop).is_dir():
            return
        link = Path(desktop, "YouTube Downloader.lnk")
        if link.exists():
            return
        shortcut = shell.CreateShortcut(str(link))
        shortcut.TargetPath = str(exe)
        shortcut.WorkingDirectory = str(exe.parent)
        shortcut.Description = "YouTube Downloader"
        # Files extracted into PyInstaller's _MEIPASS vanish on exit.
        shortcut.IconLocation = f"{exe},0"
        shortcut.Save()
    except Exception:
        # COM or the desktop may be unavailable on managed machines.
        return
