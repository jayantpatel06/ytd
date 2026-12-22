"""Exercise the real setup wizard only on a disposable Windows CI runner."""

import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path


def exercise():
    if os.name != "nt" or os.getenv("GITHUB_ACTIONS") != "true":
        raise RuntimeError("This installer test requires a disposable Windows Actions runner.")
    import winreg

    def user_path():
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as env:
            try:
                return winreg.QueryValueEx(env, "Path")[0]
            except FileNotFoundError:
                return ""

    before = user_path()

    def remove_and_check(app, flags):
        # Inno's original executable can exit while a temporary copy finishes
        # uninstalling. Wait for both file and registry cleanup in each scenario.
        uninstaller, = app.glob("unins*.exe")
        log = app.parent / "uninstall.log"
        subprocess.run([uninstaller, *flags, f"/LOG={log}"], timeout=150, check=True)
        for _ in range(60):
            if (not uninstaller.exists() and not (app / "ytd.exe").exists()
                    and not (app / "_internal").exists()
                    and user_path().rstrip(";") == before.rstrip(";")):
                return
            time.sleep(0.5)
        print(log.read_text(encoding="utf-8", errors="replace")[-1800:])
        raise AssertionError(f"Uninstall incomplete: exe={(app / 'ytd.exe').exists()}, "
                             f"uninstaller={uninstaller.exists()}, "
                             f"remaining PATH entries={set(user_path().split(';')) - set(before.split(';'))}")

    with tempfile.TemporaryDirectory(prefix="YTD setup ") as temp:
        app = Path(temp, "Installed app")
        flags = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
        setup = ["dist/ytd-setup.exe", *flags, f"/DIR={app}", "/TASKS=desktopicon,addtopath"]
        subprocess.run(["previous-setup.exe", *setup[1:]], timeout=180, check=True)
        legacy = Path(temp, "previous.exe")
        shutil.copyfile(app / "ytd.exe", legacy)
        media = app / "keep.mp4"
        media.write_bytes(b"existing media")
        for _ in range(2):
            subprocess.run(setup, timeout=180, check=True)
            if user_path().split(";").count(str(app)) != 1:
                raise AssertionError("Installer did not add exactly one PATH entry")
        subprocess.run([app / "ytd.exe", "--check-bundle"], timeout=150, check=True,
                       creationflags=subprocess.DETACHED_PROCESS)
        subprocess.run([sys.executable, "tests/smoke_bundle.py", app / "ytd.exe"],
                       timeout=300, check=True)
        remove_and_check(app, flags)
        if media.read_bytes() != b"existing media":
            raise AssertionError("Setup modified user media")

        # Recreate the former PowerShell layout on the disposable runner.
        from win32com.client import Dispatch
        from win32com.shell import shell as folders
        from win32com.shell import shellcon
        app = Path(os.environ["LOCALAPPDATA"], "Programs", "YTD")
        app.mkdir(parents=True)
        shutil.copyfile(legacy, app / "ytd.exe")
        shell = Dispatch("WScript.Shell")
        link = Path(folders.SHGetFolderPath(0, shellcon.CSIDL_PROGRAMS, None, 0), "YouTube Downloader.lnk")
        shortcut = shell.CreateShortcut(str(link))
        shortcut.TargetPath = str(app / "ytd.exe")
        shortcut.Save()
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as env:
            winreg.SetValueEx(env, "Path", 0, winreg.REG_EXPAND_SZ, before + ";" + str(app))
        subprocess.run([setup[0], *flags], timeout=180, check=True)
        assert user_path().split(";").count(str(app)) == 1
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\YTD") as key:
            assert Path(winreg.QueryValueEx(key, "AddedPath")[0]) == app, "Legacy PATH ownership not recorded"
        remove_and_check(app, flags)
        assert not link.exists()


if __name__ == "__main__":
    exercise()
