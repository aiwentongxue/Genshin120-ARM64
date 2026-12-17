#!/bin/bash
# Outputs the verified compiler root on stdout. Keep diagnostics on stderr.
set -euo pipefail
umask 077
version=20261202
package=llvm-mingw-$version-ucrt-macos-universal
sha256=cbf33e0d169989c45f250c01e22f6db85471def1c53474a9b408419de2f2e4fa
cache="$HOME/Library/Caches/Genshin120Build/$version"
mkdir -p "$cache"
cd "$cache"
archive="$package.tar.xz"
if [[ ! -f "$archive" ]]; then
    temp="$(mktemp "$cache/download.XXXXXX")"
    trap 'rm -f "$temp"' EXIT
    curl --proto '=https' --proto-redir '=https' -fsSL --retry 3 --max-time 900 \
        "https://github.com/mstorsjo/llvm-mingw/releases/download/$version/$archive" -o "$temp"
    printf '%s  %s\n' "$sha256" "$temp" | shasum -a 256 -c - >&2
    mv "$temp" "$archive"
fi
printf '%s  %s\n' "$sha256" "$archive" | shasum -a 256 -c - >&2
if [[ ! -x "$cache/$package/bin/aarch64-w64-mingw32-clang++" ]]; then
    tar -xJf "$archive"
fi
printf '%s\n' "$cache/$package"
