# YouTube Downloader (ytd)

<p align="center">
  <img src="assets/ytd_icon.png" width="96" height="96" alt="YouTube Downloader Logo">
  <br>
  <b>A fast, minimal video and audio downloader powered by yt-dlp.</b>
  <br>
  <span>Includes both a desktop GUI and a command-line interface. Automatic FFmpeg setup included.</span>
  <br><br>
  <a href="https://github.com/jayantpatel06/ytd/releases/latest/download/ytd-setup.exe">
    <img src="https://img.shields.io/badge/Download-Windows_Installer_(.exe)-2ea44f?style=for-the-badge&logo=windows&logoColor=white" alt="Download Windows Installer">
  </a>
  &nbsp;&nbsp;
  <a href="https://github.com/jayantpatel06/ytd/releases/latest/download/ytd.exe">
    <img src="https://img.shields.io/badge/Download-Portable_ytd.exe-0969da?style=for-the-badge&logo=windows&logoColor=white" alt="Download Portable EXE">
  </a>
</p>

---

## Features

- Simple desktop GUI with quality picker, destination folder selector, and progress bar
- One-click "Play Video" button after download to watch immediately in your default player
- Full CLI for terminal usage and scripting
- Video downloads up to 4K resolution
- Audio-only extraction (MP3)
- Full playlist support
- Supports YouTube and other yt-dlp extractors. Private, restricted, removed or temporarily blocked videos may be unavailable.

---

## Installation

For Windows 10/11 x64, download the setup wizard below or use the portable EXE. Linux users can use the Bash installer or download the matching executable from [Releases](https://github.com/jayantpatel06/ytd/releases/latest). The links and one-line commands install the **published release**. For a local build, open the file in `dist/`.

The first launch may take several seconds while the standalone app extracts its bundled programs. Allow space for temporary files, the media streams and the final file. Use a writable folder with enough free space. Linux needs a glibc-based system and an executable temporary directory. The GUI needs an X11 display or XWayland. Install `xdg-utils` for Play and Open Folder.

### Option 1: Install and open the app with one command

Use a normal user terminal with internet access. The installer downloads the standalone app, verifies its SHA-256 checksum, creates shortcuts and opens the GUI. These commands require release v1.0.9 or later. Close YTD before rerunning the command to update an existing installation.

**Windows x64 (PowerShell)**

```powershell
irm https://raw.githubusercontent.com/jayantpatel06/ytd/main/install.ps1 | iex
```

Find YouTube Downloader on the Desktop or Start menu, or run `ytd`. The executable lives in `%LOCALAPPDATA%\Programs\YTD`.

**Linux x86-64 or ARM64 (Bash)**

Standalone downloads are available for [Linux x86-64](https://github.com/jayantpatel06/ytd/releases/latest/download/ytd-linux-x86_64) and [Linux ARM64](https://github.com/jayantpatel06/ytd/releases/latest/download/ytd-linux-aarch64). For a manual download, make the file executable with `chmod +x` before launching it. To install automatically, run the command below.

```bash
url=https://raw.githubusercontent.com/jayantpatel06/ytd/main/install.sh; installer=$(if command -v curl >/dev/null; then curl -fsSL "$url"; else wget -qO- "$url"; fi) && bash -c "$installer" && export PATH="$HOME/.local/bin:$PATH"
```

Use a glibc-based desktop with Bash, standard core utilities, and either curl or wget. Release builds target Ubuntu 22.04 and compatible newer desktops. The installer runs as your user without sudo. It adds YouTube Downloader to Applications and creates a Desktop launcher if the Desktop folder exists. Run `ytd` in the same terminal or use `~/.local/bin/ytd`. In a headless session the installer skips GUI launch.

Both apps include Python, Tk, yt-dlp, FFmpeg, FFprobe, Node.js and YouTube challenge scripts. The in-app updater selects the matching platform and architecture. The Linux executable lives at `~/.local/share/ytd/ytd`. Upgrading a previous Linux installation replaces its launcher and leaves its old virtual environment untouched.

---

### Option 2: Windows Setup Wizard (`ytd-setup.exe`)

[Download ytd-setup.exe](https://github.com/jayantpatel06/ytd/releases/latest/download/ytd-setup.exe)

- Standard Windows setup wizard
- Installs to user folder (no administrator privileges needed)
- Creates Desktop and Start Menu shortcuts
- Configures terminal PATH and Windows uninstaller

---

### Option 3: Portable Executable (`ytd.exe`)

[Download ytd.exe](https://github.com/jayantpatel06/ytd/releases/latest/download/ytd.exe)

- Single standalone executable; no installation required
- Tries to create a Desktop shortcut when opened in GUI mode. Move the EXE to its permanent folder first.

---

### Option 4: Run from Source

Use Python 3.11 or newer with Tk. For Ubuntu or Debian desktops, install the matching `python3-venv`, `python3-tk` and `ffmpeg` packages. On Windows, include Tcl/Tk when installing Python. Put Node.js 24 on PATH for YouTube. Use FFmpeg and FFprobe from the same installation. If either is missing the app attempts a first-run download on supported systems.

```bash
git clone https://github.com/jayantpatel06/ytd.git
cd ytd
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash. On Linux use `python3` to create the environment if `python` is unavailable. Then run

```bash
python -m pip install .
python -m pip check
ytd --version
```

Launch the GUI:
```bash
python -m ytd.cli
```

Or run via CLI:
```bash
python -m ytd.cli "https://youtu.be/dQw4w9WgXcQ"
```

---

## GUI Usage

Run `ytd` or open the shortcut from your Desktop:

| Field | Description |
|-------|-------------|
| URL | Paste any video or playlist link |
| Quality | 360p, 480p, 720p, 1080p, 1440p, or 2160p (4K) |
| Audio only (MP3) | Extract audio only as MP3 (192kbps) |
| Download playlist | Enable to download all videos/tracks in the playlist |
| Browse | Choose destination directory (defaults to Downloads folder) |
| Play Media | Appears after download to immediately launch the video or audio in your default player |

---

## CLI Usage

Quote links containing `&` or other shell characters. Quality sets a maximum height for streams with known resolution. Try a higher limit if the site offers no matching stream. Video filenames include the media ID and height. Audio uses a separate name so conversion leaves downloaded videos intact. Matching existing files are reused. If a file is damaged, move it aside before retrying.

Without FFmpeg the app can still download pre-merged media where available. MP3 conversion requires both FFmpeg and FFprobe. Cancellation takes effect at the next download progress update. A slow connection or an active conversion can delay it.

```text
ytd [URL] [options]

Options:
  -q, --quality   360|480|720|1080|1440|2160  (default: 1080)
  -o, --output    Output directory            (default: Downloads folder)
  --playlist      Download entire playlist
  -a, --audio-only  Download audio only as MP3
  --gui           Launch GUI mode
  --version       Show version
  -h, --help      Show help
```

### Examples

Launch the GUI:
```bash
ytd
```

Download video at 1080p to Downloads folder:
```bash
ytd "https://youtu.be/dQw4w9WgXcQ"
```

Download at 720p to a custom folder:
```bash
ytd "https://youtu.be/dQw4w9WgXcQ" -q 720 -o D:\Videos
```

Download to current working directory:
```bash
ytd "https://youtu.be/dQw4w9WgXcQ" -o .
```

Download audio only (MP3):
```bash
ytd "https://youtu.be/dQw4w9WgXcQ" -a
```

Download an entire playlist:
```bash
ytd "https://youtube.com/playlist?list=PLXXX" --playlist -o D:\Playlists
```

---

## Building from Source

Release builds run on Windows and native Linux x86-64 and ARM64 runners. Build on the target OS and architecture using Python 3.11+ with Tk. Put standalone FFmpeg, FFprobe and Node.js 24 binaries on PATH or in `assets/`. On Windows install `pywin32` as well. The wizard uses [Inno Setup](https://jrsoftware.org/inno-setup/downloads).

```bash
python -m pip install -r requirements.txt pyinstaller
python -m unittest discover -s tests -v
python build_exe.py
```

On Windows run `ISCC.exe installer.iss` after building the portable executable. The following checks use local media. Replace `dist/ytd.exe` with `dist/ytd` on Linux. Prefix GUI checks with `xvfb-run -a` on headless Linux runners.

```bash
python -m unittest discover -s tests -p smoke_gui.py
dist/ytd.exe --check-bundle
python tests/smoke_bundle.py dist/ytd.exe
```

The release workflow tests the installed Python command and standalone builds, including GUI startup, video merge, MP3 extraction, invalid inputs, and repeat downloads. Manual workflow runs and pull requests build and test without publishing. A matching version tag such as `v1.0.10` publishes after all three jobs pass. Before tagging, check a permitted public video and playlist against the live service. Offline tests cannot predict changes to external sites.

---

## License

[MIT](LICENSE)
