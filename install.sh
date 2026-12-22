#!/usr/bin/env bash
# Per-user installation of the self-contained Linux release.
set -euo pipefail

repo=https://github.com/jayantpatel06/ytd
base="$repo/releases/latest/download"
install_dir="$HOME/.local/share/ytd"
bin_dir="$HOME/.local/bin"
menu="${XDG_DATA_HOME:-$HOME/.local/share}/applications"

case "$(uname -m)" in
    x86_64|amd64) asset=ytd-linux-x86_64 ;;
    aarch64|arm64) asset=ytd-linux-aarch64 ;;
    *) echo "YTD supports x86-64 and ARM64 Linux desktops." >&2; exit 1 ;;
esac

fetch() {
    if command -v curl >/dev/null; then
        curl -fLsS --retry 2 -o "$2" "$1"
    elif command -v wget >/dev/null; then
        wget -qO "$2" "$1"
    else
        echo "This installer needs curl or wget to download the app." >&2
        return 1
    fi
}

mkdir -p "$install_dir" "$bin_dir" "$menu"
if [[ -L "$install_dir" || -L "$install_dir/ytd" ]]; then
    echo "Refusing to install through a redirected YTD directory or binary." >&2
    exit 1
fi
if [[ -L "$bin_dir/ytd" ]]; then
    if [[ "$(readlink "$bin_dir/ytd")" != "$install_dir/ytd" ]]; then
        echo "Another program owns $bin_dir/ytd. Move it aside first." >&2
        exit 1
    fi
elif [[ -e "$bin_dir/ytd" ]]; then
    # Recognize the launcher from the former virtual-environment installer.
    if ! grep -Fqx "exec \"$install_dir/venv/bin/ytd\" \"\$@\"" "$bin_dir/ytd"; then
        echo "Another program owns $bin_dir/ytd. Move it aside first." >&2
        exit 1
    fi
fi
desktop="$HOME/Desktop"
if command -v xdg-user-dir >/dev/null; then
    desktop=$(xdg-user-dir DESKTOP || echo "$desktop")
fi
for entry in "$menu/ytd.desktop" "$desktop/ytd.desktop"; do
    if [[ -L "$entry" ]] || { [[ -e "$entry" ]] && ! grep -Fqx 'Name=YouTube Downloader' "$entry"; }; then
        echo "Refusing to overwrite an unrelated launcher at $entry." >&2
        exit 1
    fi
done
stage=$(mktemp -d "$install_dir/.install.XXXXXXXX")
trap 'rm -f "$stage/checksum" "$stage/ytd" "$stage/icon.png"; rmdir "$stage"' EXIT

echo "Downloading $asset with Python, FFmpeg and Node.js..."
fetch "$base/$asset.sha256" "$stage/checksum"
fetch "$base/$asset" "$stage/ytd"
actual=$(sha256sum < "$stage/ytd")
if [[ "${actual%% *}" != "$(cat "$stage/checksum")" ]]; then
    echo "Download checksum mismatch. Keeping the previous installation." >&2
    exit 1
fi
chmod 755 "$stage/ytd"
"$stage/ytd" --version || {
    echo "This build cannot run here. Check your Linux architecture, glibc and temporary directory permissions." >&2
    exit 1
}
if [[ -d "$bin_dir/ytd" || -d "$install_dir/ytd" ]]; then
    echo "Cannot install over an existing ytd directory. Move it aside and retry." >&2
    exit 1
fi
mv -f "$stage/ytd" "$install_dir/ytd"
ln -sfn "$install_dir/ytd" "$bin_dir/ytd"

icon=video-x-generic
if fetch "$base/ytd_icon.png" "$stage/icon.png"; then
    mv -f "$stage/icon.png" "$install_dir/ytd_icon.png"
    icon="$install_dir/ytd_icon.png"
fi
cat > "$menu/ytd.desktop" <<EOF
[Desktop Entry]
Name=YouTube Downloader
Exec="${bin_dir//%/%%}/ytd" --gui %u
Icon=$icon
Terminal=false
Type=Application
Categories=AudioVideo;Video;Network;
EOF
chmod +x "$menu/ytd.desktop"
if [[ -d "$desktop" && "$desktop" != "$HOME" ]]; then
    cp "$menu/ytd.desktop" "$desktop/ytd.desktop" || true
    if command -v gio >/dev/null; then
        gio set "$desktop/ytd.desktop" metadata::trusted true 2>/dev/null || true
    fi
fi

# A piped script cannot change its parent shell. Persist the command for
# future terminals, and launch directly by absolute path in this session.
if [[ ":$PATH:" != *":$bin_dir:"* ]]; then
    path_line='export PATH="$HOME/.local/bin:$PATH"'
    case "${SHELL:-}" in
        */zsh) rc="${ZDOTDIR:-$HOME}/.zshrc" ;;
        */fish) rc="$HOME/.config/fish/config.fish"
                mkdir -p "$(dirname "$rc")"
                path_line='fish_add_path "$HOME/.local/bin"' ;;
        *) rc="$HOME/.bashrc" ;;
    esac
    if ! grep -Fqx "$path_line" "$rc" 2>/dev/null; then
        printf '\n# YouTube Downloader\n%s\n' "$path_line" >> "$rc" ||
            echo "Could not edit $rc. Run $bin_dir/ytd directly." >&2
    fi
fi

echo "Installed $bin_dir/ytd. Open YouTube Downloader from Applications or run ytd in a new terminal."
if [[ "${YTD_NO_LAUNCH:-0}" != 1 && -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
    nohup "$bin_dir/ytd" --gui </dev/null >"$install_dir/launch.log" 2>&1 &
fi
