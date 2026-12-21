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
for cmd in bash mkdir mktemp sha256sum cat chmod mv ln cp grep rm rmdir; do
    printf '#!/bin/sh\nexec "%s" "$@"\n' "$(command -v "$cmd")" > "$work/bin/$cmd"
    chmod +x "$work/bin/$cmd"
done
run_install() {
    PATH="$work/bin" bash install.sh
}
if [[ $# == 1 ]]; then
    export arch
    arch=$(uname -m)
    cp "$1" "$1.sha256" "$fixtures/"
    run_install
    test -L "$HOME/.local/bin/ytd"
    cmp "$1" "$HOME/.local/bin/ytd"
    "$HOME/.local/bin/ytd" --version
    exit 0
fi
export arch=x86_64
run_install
test "$("$HOME/.local/bin/ytd" --version)" = ytd-test
test -f "$HOME/Desktop/ytd.desktop"
grep -Fq 'ytd" --gui %u' "$HOME/Desktop/ytd.desktop"
rm "$work/bin/curl"
export arch=aarch64
run_install
test "$(grep -c 'export PATH' "$HOME/.bashrc")" = 1
echo broken > "$fixtures/ytd-linux-aarch64"
if run_install; then exit 1; fi
test "$("$HOME/.local/bin/ytd" --version)" = ytd-test
printf '#!/bin/sh\nexit 1\n' > "$fixtures/ytd-linux-aarch64"
sha256sum "$fixtures/ytd-linux-aarch64" | cut -d ' ' -f1 > "$fixtures/ytd-linux-aarch64.sha256"
if run_install; then exit 1; fi
test "$("$HOME/.local/bin/ytd" --version)" = ytd-test
export arch=unsupported
if run_install; then exit 1; fi
echo "Linux installer checks passed."
