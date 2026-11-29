#!/bin/bash
# Install Saturn PCB Toolkit V8.48 under Wine from an owner-supplied installer.
# Kept in the repo (docs/tools/saturn/); the Build environment setup links it as saturn-install.
# The installer itself is NOT in the repo: its EULA forbids download hosting off saturnpcb.com.
# Usage: saturn-install /path/to/Saturn_PCB_Toolkit_V8.48_Setup.exe
set -e
SHA=474763ae50d614610df5687c06d65cd4f4d462dbd542b840976b4b73fec1b959
[ -f "$1" ] || { echo "usage: saturn-install <installer.exe>"; exit 2; }
export WINEPREFIX=/root/.wine-saturn WINEDEBUG=-all WINEDLLOVERRIDES="mscoree,mshtml=" DISPLAY=:99
pgrep -x Xvfb >/dev/null || (Xvfb :99 -screen 0 1600x1000x24 >/dev/null 2>&1 &); sleep 2
[ -f "$WINEPREFIX/drive_c/windows/system32/kernel32.dll" ] || timeout 400 sh -c 'wineboot -i; wineserver -w'
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
cp "$1" "$D/saturn-setup.exe"
# Hash the copy that will run, not the original (no swap between check and use).
echo "$SHA  $D/saturn-setup.exe" | sha256sum -c - >/dev/null || { echo "installer SHA-256 mismatch"; exit 3; }
(cd "$D" && timeout 300 sh -c 'wine saturn-setup.exe /exenoui /qn; wineserver -w')
ls "$WINEPREFIX/drive_c/Program Files (x86)/Saturn PCB Design/Saturn PCB Toolkit V8.48/PCB Toolkit V8.48.exe"
