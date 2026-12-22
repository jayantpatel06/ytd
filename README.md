<div align="center">
  <img src="assets/ytd_icon.png" width="96" height="96" alt="YouTube Downloader">
  <h1>YouTube Downloader (YTD)</h1>
  <p>Save videos, playlists, and MP3 audio with a desktop app or the <code>ytd</code> command.<br>
  Standalone installers include Python, yt-dlp, FFmpeg, FFprobe, Node.js, and YouTube challenge scripts — no admin access required.</p>

  <p>
    <a href="https://github.com/jayantpatel06/ytd/releases/latest/download/ytd-setup.exe">
      <img src="https://img.shields.io/badge/Windows-Quick_Install_Setup-0078D4?style=for-the-badge&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0iI2ZmZmZmZiI%2BPHBhdGggZD0iTTAgMy40NDlMOS43NSAyLjF2OS40NTFIMG0xMC45NDktOS42MDJMMjQgMHYxMS40SDEwLjk0OU0wIDEyLjZoOS43NXY5LjQ1MUwwIDIwLjY5OU0xMC45NDkgMTIuNkgyNFYyNGwtMTIuOS0xLjgwMSIvPjwvc3ZnPg%3D%3D" alt="Download Windows Quick Install Setup">
    </a>
    <a href="#linux">
      <img src="https://img.shields.io/badge/Linux-Copy_Install_Command-24292F?style=for-the-badge&logo=linux&logoColor=FCC624" alt="Linux Copy Install Command">
    </a>
    <a href="https://github.com/jayantpatel06/ytd/releases/latest">
      <img src="https://img.shields.io/github/v/release/jayantpatel06/ytd?style=for-the-badge&logo=github&label=Release&color=0969DA" alt="Latest Release">
    </a>
  </p>
</div>

## Quick Install

### <img src="https://img.shields.io/badge/-%20-0078D4?style=flat-square&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0iI2ZmZmZmZiI%2BPHBhdGggZD0iTTAgMy40NDlMOS43NSAyLjF2OS40NTFIMG0xMC45NDktOS42MDJMMjQgMHYxMS40SDEwLjk0OU0wIDEyLjZoOS43NXY5LjQ1MUwwIDIwLjY5OU0xMC45NDkgMTIuNkgyNFYyNGwtMTIuOS0xLjgwMSIvPjwvc3ZnPg%3D%3D" alt="" height="20" align="absmiddle"> Windows

*Windows 10 and 11 · x64* — Click the icon below to download and run the Windows Setup wizard (`ytd-setup.exe`):

[![Download Windows Setup](https://img.shields.io/badge/Download-ytd--setup.exe-0078D4?style=for-the-badge&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCIgZmlsbD0iI2ZmZmZmZiI%2BPHBhdGggZD0iTTAgMy40NDlMOS43NSAyLjF2OS40NTFIMG0xMC45NDktOS42MDJMMjQgMHYxMS40SDEwLjk0OU0wIDEyLjZoOS43NXY5LjQ1MUwwIDIwLjY5OU0xMC45NDkgMTIuNkgyNFYyNGwtMTIuOS0xLjgwMSIvPjwvc3ZnPg%3D%3D)](https://github.com/jayantpatel06/ytd/releases/latest/download/ytd-setup.exe)

1. Open `ytd-setup.exe` and follow the setup wizard.
2. Keep **Add 'ytd' to PATH** checked if you want to run `ytd` from a new terminal.
3. Launch **YouTube Downloader** from the Start menu (or your Desktop shortcut if selected).

Setup installs FFmpeg, FFprobe, Node.js and the Python runtime in the app’s private `_internal` folder. Keep this folder beside `ytd.exe` so the app can start without unpacking those files on each launch. To upgrade an older single-file installation, run Setup in the same directory.

<details>
<summary>Or install silently via PowerShell (verifies SHA-256 and runs Setup)</summary>

```powershell
irm https://raw.githubusercontent.com/jayantpatel06/ytd/main/install.ps1 | iex
```

The terminal shows download progress, checksum verification, installation and the final installation path. The app opens when Setup finishes.

</details>

### <img src="https://img.shields.io/badge/-%20-24292F?style=flat-square&logo=linux&logoColor=FCC624" alt="" height="20" align="absmiddle"> Linux

*x86-64 and ARM64* — Copy and paste this command into Bash (it detects your architecture, verifies the SHA-256 checksum, installs `ytd` for your user account, and launches the app when a display is available):

```bash
url=https://raw.githubusercontent.com/jayantpatel06/ytd/main/install.sh; installer=$(if command -v curl >/dev/null; then curl -fsSL "$url"; else wget -qO- "$url"; fi) && bash -c "$installer" && export PATH="$HOME/.local/bin:$PATH"
```

- Open **YouTube Downloader** from Applications (or your Desktop shortcut) or run `ytd` / `~/.local/bin/ytd`.
- **Requirements:** glibc-based Linux compatible with Ubuntu 22.04 or newer, `bash`, `curl` or `wget`, and an executable temporary directory.
- **Desktop features:** The GUI requires X11 or XWayland. Install `xdg-utils` for **Play** and **Open Folder**. In a headless session, pass a URL directly to `ytd`.

---

## Usage Guide

### Desktop App (GUI)

Launch **YouTube Downloader** from Start / Applications, or run `ytd` (or `ytd --gui`) in a terminal. You can also pre-fill options when launching from the terminal (for example, `ytd --gui "https://youtu.be/dQw4w9WgXcQ" -q 720`).

| Control | Description |
| --- | --- |
| **URL / Paste** | Paste any supported video or playlist link into the input box, or click **Paste** to read from your clipboard |
| **Quality** | Maximum video height: `360`, `480`, `720`, `1080` (default), `1440`, or `2160` (disabled when **Audio only (MP3)** is checked) |
| **Audio only (MP3)** | Extract audio only as MP3 (192 kbps) |
| **Download playlist** | Download every item in the playlist instead of a single video |
| **Browse...** | Choose the destination folder (defaults to your system `Downloads` folder) |
| **Download / Cancel** | Starts the download; turns into **Cancel** while a download is running |
| **▶ Play Video / ▶ Play Audio** | Appears after download to open the saved file in your default media player |
| **📁 Open Folder** | Opens the folder containing the last completed download, even if the file has since been moved |

### Command Line (CLI)

```text
ytd [URL] [options]

Options:
  -q, --quality   360|480|720|1080|1440|2160  Maximum video height in pixels (default: 1080)
  -o, --output    OUTPUT                      Output directory (default: Downloads folder)
  --playlist                                  Download complete playlist
  -a, --audio-only                            Download audio only as MP3 (192 kbps)
  --gui                                       Launch the GUI
  --uninstall                                 Remove the installed desktop app
  --yes                                       Confirm Linux uninstallation without prompting
  --version                                   Show version and exit
  -h, --help                                  Show help and exit
```

**Notes:**
- Quote URLs containing `&` or shell characters (e.g. `"https://www.youtube.com/watch?v=...&list=..."`).
- `--quality` sets a maximum height for streams with known resolution. Try a higher limit if the site offers no matching stream.
- Video filenames include the media ID and height (`Title [id] 1080p.mp4`), and audio uses a separate name (`Title [id] (audio).mp3`) so MP3 conversion never overwrites downloaded videos. Matching existing files are kept; move a damaged file aside before retrying.
- Without FFmpeg, `ytd` can still download pre-merged streams where available. MP3 conversion requires both FFmpeg and FFprobe (both are bundled in the Windows and Linux desktop installers).
- Cancellation takes effect at the next download progress update; slow connections or active conversions can delay it briefly.

### CLI Examples

Launch the GUI:
```bash
ytd
```

Download a video at up to 1080p to your `Downloads` folder:
```bash
ytd "https://youtu.be/dQw4w9WgXcQ"
```

Download at up to 720p to a custom folder:
```bash
ytd "https://youtu.be/dQw4w9WgXcQ" -q 720 -o "./Videos"
```

Download to the current working directory:
```bash
ytd "https://youtu.be/dQw4w9WgXcQ" -o .
```

Download audio only (MP3):
```bash
ytd "https://youtu.be/dQw4w9WgXcQ" -a
```

Download an entire playlist:
```bash
ytd "https://youtube.com/playlist?list=PLXXX" --playlist -o "./Playlists"
```

---

## Upgrade

Close YTD before upgrading. Your downloads and chosen folders stay intact.

- **In-app updater** — Standalone desktop builds check GitHub Releases on launch and show an update banner at the bottom of the window when a newer version is available (with SHA-256 verification and automatic restart).
- **Windows Setup** — Run the new `ytd-setup.exe` in the same directory to update the app and its Windows uninstall entry.
- **Earlier Windows PowerShell installs** — Run Windows Setup in the default location (`%LOCALAPPDATA%\Programs\YTD`), or rerun the PowerShell install command above (which routes through Setup). This registers the app in Windows Settings.
- **Linux** — Rerun the Bash install command above (or use the in-app updater). It replaces the earlier launcher while keeping any old Python virtual environment.
- **Existing portable copies** — Portable builds leave shortcut creation to Windows Setup. To switch to a managed installation, run the platform installer, verify it opens, then remove your old portable file and any old shortcut pointing to it.

## Uninstall

Close YTD first. Your downloaded videos, audio, personal files, and developer environments are preserved.

| Platform | Removal |
| --- | --- |
| **Windows** | Open **Settings → Apps**, find **YouTube Downloader**, and choose **Uninstall** (or run `ytd --uninstall` to launch the registered uninstaller). |
| **Linux** | Run `ytd --uninstall` and confirm (or `~/.local/share/ytd/ytd --uninstall`). Use `ytd --uninstall --yes` for unattended removal. |

Windows Setup removes its shortcuts and PATH entry if it added them. Linux removes the installed binary, matching symlink, `.desktop` launchers, icon, launch log, and unchanged YTD shell PATH blocks (reopen your terminal afterward). For an unmanaged portable copy, delete the executable and its shortcut.

---

<details>
<summary><strong>Developers — install from source, test, and build</strong></summary>

Requires **Python 3.11+** with Tk, **Node.js 24**, and **FFmpeg + FFprobe**. On Debian/Ubuntu, install the matching `python3-venv` and `python3-tk` packages.

```bash
git clone https://github.com/jayantpatel06/ytd.git
cd ytd
python -m venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash, then install in editable mode:

```bash
python -m pip install -e .
python -m pip check
ytd --version
python -m ytd.cli
```

To upgrade a source checkout, run `git pull --ff-only` and repeat `python -m pip install -e .`. To uninstall, run `python -m pip uninstall ytd` in that environment.

### Testing and Building from Source

Release builds run on Windows (`x64`) and native Linux (`x86_64` and `aarch64`). Build on the target OS and architecture using Python 3.11+ with Tk. Place standalone `ffmpeg`, `ffprobe`, and `node` binaries on `PATH` or in `assets/`. On Windows, [Inno Setup](https://jrsoftware.org/inno-setup/downloads) (`ISCC.exe`) builds `ytd-setup.exe`, and `pywin32` is only required for `tests/smoke_setup.py`.

```bash
python -m pip install -e . pyinstaller ruff==0.17.8
python -m ruff check ytd tests build_exe.py
python -m unittest discover -s tests -v
python -m unittest discover -s tests -p smoke_gui.py
python tests/smoke_bundle.py --source
python build_exe.py
```

On Windows, run `ISCC.exe installer.iss` after `python build_exe.py`. To verify the standalone executable (replace `dist/ytd.exe` with `dist/ytd` on Linux, and prefix GUI / `--check-bundle` commands with `xvfb-run -a` on headless Linux):

```bash
dist/ytd.exe --check-bundle
python tests/smoke_bundle.py dist/ytd.exe
```

The GitHub Actions release workflow verifies installed Python modules, lint, unit tests, GUI startup, DASH merge, MP3 extraction, invalid inputs, repeat downloads, and live installer verification. A version tag matching `ytd.__version__` (`vX.Y.Z`) publishes after all build jobs pass.

</details>

## License

[MIT](LICENSE)
