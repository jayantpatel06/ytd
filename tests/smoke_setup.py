"""Exercise the real setup wizard only on a disposable Windows CI runner."""

import os
from pathlib import Path
import subprocess
import tempfile
import time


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
    with tempfile.TemporaryDirectory(prefix="YTD setup ") as temp:
        app = Path(temp, "Installed app")
        flags = ["/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART"]
        setup = ["dist/ytd-setup.exe", *flags, f"/DIR={app}", "/TASKS=desktopicon,addtopath"]
        for _ in range(2):
            subprocess.run(setup, timeout=180, check=True)
            if user_path().split(";").count(str(app)) != 1:
                raise AssertionError("Installer did not add exactly one PATH entry")
        subprocess.run([app / "ytd.exe", "--check-bundle"], timeout=150, check=True,
                       creationflags=subprocess.DETACHED_PROCESS)
        uninstall, = app.glob("unins*.exe")
        subprocess.run([uninstall, *flags], timeout=150, check=True)
        for _ in range(60):
            if not uninstall.exists() and not (app / "ytd.exe").exists():
                break
            time.sleep(0.5)
        if (app / "ytd.exe").exists() or user_path().rstrip(";") != before.rstrip(";"):
            raise AssertionError("Uninstall did not restore PATH or remove the executable")


if __name__ == "__main__":
    exercise()
