#!/bin/bash
# LAB.PRINT installer for macOS — double-click to run.
cd "$(dirname "$0")" || exit 1
SRC="./com.lab.print"
[ -f "$SRC/CSXS/manifest.xml" ] || SRC="../com.lab.print"
if [ ! -f "$SRC/CSXS/manifest.xml" ]; then
  echo "[X] Cannot find the com.lab.print folder next to this installer. Unzip the whole package first."
  read -n 1 -s -r -p "Press any key to close"; exit 1
fi
DEST="$HOME/Library/Application Support/Adobe/CEP/extensions/com.lab.print"
echo "Installing LAB.PRINT to:"
echo "  $DEST"
mkdir -p "$(dirname "$DEST")" && rm -rf "$DEST" && cp -R "$SRC" "$DEST" || { echo "[X] Copy failed."; read -n 1 -s -r -p "Press any key to close"; exit 1; }
xattr -dr com.apple.quarantine "$DEST" 2>/dev/null
# Allow Illustrator to load this in-house (unsigned) panel
for v in 9 10 11 12 13 14 15; do defaults write com.adobe.CSXS.$v PlayerDebugMode 1; done
killall -u "$USER" cfprefsd 2>/dev/null
echo
echo "[OK] Installed."
echo "     Restart Illustrator, then open:  Window > Extensions > LAB.PRINT"
echo
read -n 1 -s -r -p "Press any key to close"
