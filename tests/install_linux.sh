#!/usr/bin/env bash
# Run the actual installer against local release fixtures in a temporary home.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
export HOME="$work/home with spaces" SHELL=/bin/bash YTD_NO_LAUNCH=1
export XDG_DATA_HOME="$HOME/.local/share"
export fixtures="$work/fixtures"
mkdir -p "$fixtures" "$HOME/Desktop" "$work/bin"
printf '#!/bin/sh\necho ytd-test\n' > "$fixtures/ytd-linux-x86_64"
cp "$fixtures/ytd-linux-x86_64" "$fixtures/ytd-linux-aarch64"
for file in "$fixtures"/ytd-linux-*; do
    sha256sum "$file" | cut -d ' ' -f1 > "$file.sha256"
done
touch "$fixtures/ytd_icon.png"
cat > "$work/bin/uname" <<'EOF'
#!/bin/sh
echo "$arch"
EOF
cat > "$work/bin/wget" <<'EOF'
#!/bin/sh
cp "$fixtures/${3##*/}" "$2"
EOF
cat > "$work/bin/curl" <<'EOF'
#!/bin/sh
cp "$fixtures/${6##*/}" "$5"
EOF
chmod +x "$work/bin/"*
for cmd in bash mkdir mktemp sha256sum cat chmod mv ln cp grep rm rmdir readlink; do
    printf '#!/bin/sh\nexec "%s" "$@"\n' "$(command -v "$cmd")" > "$work/bin/$cmd"
    chmod +x "$work/bin/$cmd"
done
run_install() {
    PATH="$work/bin" bash install.sh
}
if [[ $# == 1 ]]; then
    export arch
    arch=$(uname -m)
    # Install the actual published version and its launcher before upgrading.
    old=https://github.com/jayantpatel06/ytd/releases/download/v1.0.10
    asset="ytd-linux-$arch"
    case "$arch" in
        x86_64) digest=b775de594e4241351ca72d5f7fbe7847c7568e49b213fac22efda884a10f8fb3 ;;
        aarch64) digest=4e2a4353c414471c3b3e87b711824903a4fdcdf3a4dc499d3040377a87725c17 ;;
    esac
    curl -fsSL --retry 3 "$old/$asset" -o "$fixtures/$asset"
    curl -fsSL --retry 3 "$old/install.sh" -o "$work/previous.sh"
    echo "ef8c78d12eb49f3d1a2d6c019e43b23ad3a01226359c8baa5fc44848fe76d723  $work/previous.sh" | sha256sum -c -
    echo "$digest" > "$fixtures/$asset.sha256"
    PATH="$work/bin" bash "$work/previous.sh"
    test "$("$HOME/.local/bin/ytd" --version)" = "ytd 1.0.10"
    touch "$HOME/.local/share/ytd/keep.mp4"
    cp "$1" "$1.sha256" "$fixtures/"
    run_install
    test "$(grep -c 'export PATH' "$HOME/.bashrc")" = 1
    test -L "$HOME/.local/bin/ytd"
    cmp "$1" "$HOME/.local/bin/ytd"
    "$HOME/.local/bin/ytd" --version
    "$HOME/.local/bin/ytd" --uninstall --yes
    test ! -L "$HOME/.local/bin/ytd"
    test ! -e "$HOME/.local/share/ytd/ytd"
    test -f "$HOME/.local/share/ytd/keep.mp4"
    test ! -e "$HOME/Desktop/ytd.desktop"
    test ! -e "$XDG_DATA_HOME/applications/ytd.desktop"
    if grep -Fq 'export PATH' "$HOME/.bashrc"; then exit 1; fi
    exit 0
fi
export arch=x86_64
mkdir -p "$HOME/.local/bin"
echo unrelated > "$HOME/.local/bin/ytd"
if run_install; then exit 1; fi
grep -qx unrelated "$HOME/.local/bin/ytd"
printf '#!/usr/bin/env bash\nexec "%s/.local/share/ytd/venv/bin/ytd" "$@"\n' "$HOME" > "$HOME/.local/bin/ytd"
run_install
test "$("$HOME/.local/bin/ytd" --version)" = ytd-test
test -f "$HOME/Desktop/ytd.desktop"
grep -Fq 'ytd" --gui %u' "$HOME/Desktop/ytd.desktop"
rm "$work/bin/curl"
# Git Bash emulates symlinks with copies. Native runners exercise real links.
if [[ ! -L "$HOME/.local/bin/ytd" ]]; then rm "$HOME/.local/bin/ytd"; fi
export arch=aarch64
run_install
test "$(grep -c 'export PATH' "$HOME/.bashrc")" = 1
echo broken > "$fixtures/ytd-linux-aarch64"
if [[ ! -L "$HOME/.local/bin/ytd" ]]; then rm "$HOME/.local/bin/ytd"; fi
if run_install; then exit 1; fi
test "$("$HOME/.local/share/ytd/ytd" --version)" = ytd-test
printf '#!/bin/sh\nexit 1\n' > "$fixtures/ytd-linux-aarch64"
sha256sum "$fixtures/ytd-linux-aarch64" | cut -d ' ' -f1 > "$fixtures/ytd-linux-aarch64.sha256"
if run_install; then exit 1; fi
test "$("$HOME/.local/share/ytd/ytd" --version)" = ytd-test
export arch=unsupported
if run_install; then exit 1; fi
echo "Linux installer checks passed."
