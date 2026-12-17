#!/bin/bash
# macOS. Usage: bash scripts/build.sh [output_directory]
set -euo pipefail
here="$(cd "$(dirname "$0")/.." && pwd)"
out="$here/build"
if [[ $# -gt 0 ]]; then out="$1"; fi
mkdir -p "$out"
out="$(cd "$out" && pwd)"
tool="$(bash "$here/scripts/toolchain.sh")"
export PATH="$tool/bin:$PATH"
export LC_ALL=C
export SOURCE_DATE_EPOCH=1794233673
cd "$here"
binary='原神120帧解锁器-ARM64.exe'
temp="$(mktemp -d "$out/build.XXXXXX")"
trap 'rm -rf "$temp"' EXIT
aarch64-w64-mingw32-clang++ --version | head -n 2
aarch64-w64-mingw32-windres --codepage=65001 -i src/version.rc -O coff -o "$temp/version.o"
aarch64-w64-mingw32-clang++ -std=c++17 -Wall -Wextra -Werror -O2 \
    -ffile-prefix-map="$here"=. -Wl,--no-insert-timestamp -municode -mwindows -static -s \
    src/main.cpp "$temp/version.o" -lbcrypt -lcomdlg32 -lshell32 -ladvapi32 -luser32 \
    -o "$temp/$binary"
python3 tests/audit_binary.py "$tool/bin/llvm-readobj" "$temp/$binary"
mv "$temp/$binary" "$out/$binary"
shasum -a 256 "$out/$binary"
