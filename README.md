# YouTube Downloader (YTD)

<p align="center">
  <img src="assets/ytd_icon.png" width="96" height="96" alt="YouTube Downloader">
</p>

Save videos, playlists and MP3 audio with a desktop app or the `ytd` command. Both desktop installers include Python, yt-dlp, FFmpeg, FFprobe, Node.js and the YouTube challenge scripts. No administrator access is required.

## Install

### Windows 10 and 11 · x64

**[Download Windows Setup](https://github.com/jayantpatel06/ytd/releases/latest/download/ytd-setup.exe)**

Open `ytd-setup.exe` and follow the wizard. Launch **YouTube Downloader** from Start. Keep **Add ytd to PATH** selected to run `ytd` from a new terminal.

### Linux · x86-64 and ARM64

Paste this command into Bash. It detects your architecture, verifies the download, installs the app for your account and opens it when a graphical display is available.

```bash
url=https://raw.githubusercontent.com/jayantpatel06/ytd/main/install.sh; installer=$(if command -v curl >/dev/null; then curl -fsSL "$url"; else wget -qO- "$url"; fi) && bash -c "$installer" && export PATH="$HOME/.local/bin:$PATH"
```

Open **YouTube Downloader** from Applications or run `~/.local/bin/ytd`. Use a glibc-based system compatible with Ubuntu 22.04 or newer, Bash, curl or wget, and an executable temporary directory. The GUI needs X11 or XWayland. Install `xdg-utils` for Play and Open Folder. In a headless session, supply a URL to the CLI.

## Upgrade an existing installation

Close YTD before running an installer. Keep your current installation in place during the upgrade. Downloads stay in the folder you chose.

- **Windows Setup** — Run the new wizard in the same directory to update the app and its Windows uninstall entry.
- **Earlier Windows PowerShell installs** — Run Windows Setup in the default location (`%LOCALAPPDATA%\Programs\YTD`). The old PowerShell command also routes through Setup. This registers the app in Windows Settings. An in-app binary update alone does not register a legacy installation.
- **Linux** — Rerun the Bash command above. It replaces the earlier launcher and keeps any old Python virtual environment. If you already use the standalone installation you can also use the in-app updater.
- **Existing portable copies** — The updater and original asset names remain supported. To switch to a managed installation, run the appropriate installer, verify it opens, then remove your old portable file and any shortcut still pointing to it.

## Uninstall

Close YTD first. Your downloaded videos, audio, personal files and developer environments are preserved.

| Platform | Removal |
| --- | --- |
| Windows | Open **Settings → Apps**, find **YouTube Downloader** and choose **Uninstall**. You can also run `ytd --uninstall` to open the registered wizard. |
| Linux | Run `ytd --uninstall` and confirm. If the command is unavailable, use `~/.local/share/ytd/ytd --uninstall`. For unattended removal use `--uninstall --yes`. |

The Windows wizard removes its shortcuts and PATH entry. Linux removes the installed executable, matching symlink and desktop launchers, icon, launch log and unchanged YTD shell configuration blocks. Reopen your terminal afterward. Shared caches, old virtual environments and unrelated files may remain. For an unmanaged portable copy, delete the file and its shortcut.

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
  --uninstall     Remove the installed desktop app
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
ytd "https://youtu.be/dQw4w9WgXcQ" -q 720 -o "./Videos"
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
ytd "https://youtube.com/playlist?list=PLXXX" --playlist -o "./Playlists"
```

---

<details>
<summary><strong>Developers — install from source, test and build</strong></summary>

Use Python 3.11+ with Tk, Node.js 24 and FFmpeg with FFprobe. On Linux use `python3` to create the environment if needed. On Debian or Ubuntu install the matching `python3-venv` and `python3-tk` packages.

```bash
git clone https://github.com/jayantpatel06/ytd.git
cd ytd
python -m venv .venv
```

Activate with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash. Then run

```bash
python -m pip install -e .
python -m pip check
ytd --version
python -m ytd.cli
```

To upgrade, run `git pull --ff-only` and repeat the pip install. To uninstall, run `python -m pip uninstall ytd` in that environment.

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

The release workflow tests the installed Python command and standalone builds, including GUI startup, video merge, MP3 extraction, invalid inputs, and repeat downloads. Manual workflow runs and pull requests build and test without publishing. A matching version tag such as `v1.0.11` publishes after all three jobs pass. Before tagging, check a permitted public video and playlist against the live service. Offline tests cannot predict changes to external sites.

---

</details>

## License

[MIT](LICENSE)
