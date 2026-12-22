"""Remove the per-user install without touching media or developer environments."""

import os
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


def windows_uninstall():
    """Only launch the registered YTD uninstaller for this executable."""
    import winreg

    key = (r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
           r"\{C8E32D56-8A34-4A82-9B56-F170E3A25A99}_is1")
    for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_READ | view) as reg:
                command = winreg.QueryValueEx(reg, "UninstallString")[0]
        except FileNotFoundError:
            continue
        path = Path(command.strip('"'))
        if (path.parent == Path(sys.executable).parent and path.match("unins[0-9][0-9][0-9].exe")
                and path.is_file()):
            subprocess.Popen([path], env=dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1"))
            return
    raise ValueError("No Windows Setup registration for this copy. For an old PowerShell "
                     "installation run YTD Setup first. For a portable copy delete the EXE.")


def _remove_path_block(rc):
    if rc.is_symlink() or not rc.is_file():
        return
    line = (b'fish_add_path "$HOME/.local/bin"' if rc.name == "config.fish"
            else b'export PATH="$HOME/.local/bin:$PATH"')
    original = rc.read_bytes()
    block = b"# YouTube Downloader\n" + line + b"\n"
    # Remove only an intact two-line block written by install.sh.
    updated = (b"\n" + original).replace(b"\n" + block, b"\n")[1:]
    if updated == original:
        return
    with tempfile.NamedTemporaryFile(dir=rc.parent, delete=False) as out:
        tmp = Path(out.name)
        try:
            out.write(updated)
            out.close()
            tmp.chmod(stat.S_IMODE(rc.stat().st_mode))
            os.replace(tmp, rc)
        finally:
            tmp.unlink(missing_ok=True)


def linux_uninstall(home, executable, *, yes=False):
    app = home / ".local/share/ytd"
    binary = app / "ytd"
    launcher = home / ".local/bin/ytd"
    if (binary.is_symlink() or app.is_symlink() or not binary.is_file()
            or binary.resolve() != executable.resolve()):
        raise ValueError("This is not the per-user YTD installation. Delete a standalone binary manually.")
    if not yes:
        if not sys.stdin or not sys.stdin.isatty():
            raise ValueError("Run interactively or use --uninstall --yes to confirm removal.")
        if input(f"Remove YTD from {app} and keep downloaded media? [y/N] ").strip().lower() not in ("y", "yes"):
            print("Uninstall cancelled.")
            return

    data = Path(os.environ.get("XDG_DATA_HOME") or home / ".local/share")
    zdir = Path(os.environ.get("ZDOTDIR") or home)
    desktops = {home / "Desktop", data / "applications", home / ".local/share/applications"}
    if shutil.which("xdg-user-dir"):
        try:
            result = subprocess.run(["xdg-user-dir", "DESKTOP"], capture_output=True, text=True, timeout=5)
            if result.returncode == 0 and Path(result.stdout.strip()).is_absolute():
                desktops.add(Path(result.stdout.strip()))
        except (OSError, subprocess.TimeoutExpired):
            pass
    for folder in desktops:
        entry = folder / "ytd.desktop"
        if not folder.is_absolute() or entry.is_symlink() or not entry.is_file():
            continue
        lines = entry.read_text(errors="replace").splitlines()
        commands = {f'Exec="{str(launcher).replace("%", "%%")}" --gui %u',
                    f'Exec="{launcher}" %U', f'Exec={launcher} %U'}
        if "Name=YouTube Downloader" in lines and commands.intersection(lines):
            entry.unlink()

    for rc in {home / ".bashrc", home / ".zshrc", zdir / ".zshrc", home / ".config/fish/config.fish"}:
        if rc.is_absolute():
            _remove_path_block(rc)
    for name in ("ytd_icon.png", "launch.log"):
        item = app / name
        if item.is_file() and not item.is_symlink():
            item.unlink()
    if launcher.is_symlink() and launcher.resolve() == binary.resolve():
        launcher.unlink()
    binary.unlink()
    if not any(app.iterdir()):
        app.rmdir()
    print("YTD removed. Your media and other files were kept. Reopen your terminal.")


def uninstall(yes=False):
    if not getattr(sys, "frozen", False):
        raise ValueError("For a Python installation run python -m pip uninstall ytd in its environment.")
    if sys.platform == "win32":
        windows_uninstall()
    elif sys.platform.startswith("linux"):
        linux_uninstall(Path.home(), Path(sys.executable), yes=yes)
    else:
        raise ValueError("Unsupported installation type.")
