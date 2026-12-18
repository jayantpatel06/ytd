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
- Supports YouTube and all sites supported by yt-dlp

---

## Installation

### Option 1: Install and open the app with one command

Use a normal user terminal with internet access. The installer downloads the standalone app, verifies its SHA-256 checksum, creates shortcuts and opens the GUI. These commands require release v1.0.9 or later. Close YTD before rerunning the command to update an existing installation.

**Windows x64 (PowerShell)**

```powershell
irm https://raw.githubusercontent.com/jayantpatel06/ytd/main/install.ps1 | iex
```

Find YouTube Downloader on the Desktop or Start menu, or run `ytd`. The executable lives in `%LOCALAPPDATA%\Programs\YTD`.

**Linux x86-64 or ARM64 (Bash)**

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
- Automatically creates a Desktop shortcut on first run

---

### Option 4: Run from Source

```bash
git clone https://github.com/jayantpatel06/ytd.git
cd ytd
pip install -r requirements.txt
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

Release builds run on Windows and native Linux x86-64 and ARM64 runners. To build locally, use Python 3.11 with Tk and put standalone FFmpeg, FFprobe and Node.js 24 binaries on PATH or in `assets/`. On Windows install `pywin32` as well.

```bash
python -m pip install -r requirements.txt pyinstaller pillow
python build_exe.py
```

Run `dist/ytd.exe --check-bundle` on Windows or `dist/ytd --check-bundle` on a Linux desktop to test the packaged dependencies. The release workflow runs this check before publishing any artifacts. Manual workflow runs build and test without publishing. Pushing a version tag such as `v1.0.9` triggers publication after all three jobs pass.

---

## License

[MIT](LICENSE)
