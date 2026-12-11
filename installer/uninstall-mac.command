#!/bin/bash
rm -rf "$HOME/Library/Application Support/Adobe/CEP/extensions/com.lab.print"
echo "[OK] LAB.PRINT removed. Restart Illustrator."
read -n 1 -s -r -p "Press any key to close"
