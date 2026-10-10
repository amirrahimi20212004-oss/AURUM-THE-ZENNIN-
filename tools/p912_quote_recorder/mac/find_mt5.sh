#!/bin/bash
# Aurum P912 - locate the MetaTrader 5 / Wine installation on this Mac.
#
# READ-ONLY: lists paths only. It never opens, prints or copies MT5
# configuration, account or password files, and changes nothing.
#
# Usage:  bash tools/p912_quote_recorder/mac/find_mt5.sh
set -u

echo "== macOS =="
sw_vers 2>/dev/null || echo "(sw_vers unavailable)"
echo "arch: $(uname -m)"
echo

echo "== MetaTrader 5 apps in /Applications and ~/Applications =="
ls -d /Applications/*MetaTrader* "$HOME"/Applications/*MetaTrader* 2>/dev/null || echo "(none found)"
echo

echo "== Wine binaries bundled with MetaTrader 5 app / CrossOver / system =="
for w in \
  "/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine64" \
  "/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine" \
  "/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wineserver"; do
  [ -e "$w" ] && echo "$w"
done
command -v wine64 2>/dev/null
command -v wine 2>/dev/null
echo

echo "== Candidate Wine prefixes =="
CANDIDATES=""
for p in \
  "$HOME/Library/Application Support/net.metaquotes.wine.metatrader5" \
  "$HOME/.wine" \
  "$HOME/.mt5"; do
  [ -d "$p/drive_c" ] && { echo "$p"; CANDIDATES="$CANDIDATES
$p"; }
done
if [ -d "$HOME/Library/Application Support/CrossOver/Bottles" ]; then
  for b in "$HOME/Library/Application Support/CrossOver/Bottles"/*; do
    [ -d "$b/drive_c" ] && { echo "$b (CrossOver bottle)"; CANDIDATES="$CANDIDATES
$b"; }
  done
fi
[ -z "$CANDIDATES" ] && echo "(no standard prefix found; searching \$HOME, this can take a minute)"
echo

echo "== terminal64.exe / MetaEditor64.exe =="
if [ -n "$CANDIDATES" ]; then
  echo "$CANDIDATES" | while IFS= read -r p; do
    [ -z "$p" ] && continue
    find "$p/drive_c" -maxdepth 4 \( -iname terminal64.exe -o -iname metaeditor64.exe \) 2>/dev/null
  done
else
  find "$HOME" -maxdepth 8 \( -iname terminal64.exe -o -iname metaeditor64.exe \) \
    -not -path "*/.Trash/*" 2>/dev/null
fi
echo

echo "== MQL5 data folders (an Experts folder marks a real data folder) =="
if [ -n "$CANDIDATES" ]; then
  echo "$CANDIDATES" | while IFS= read -r p; do
    [ -z "$p" ] && continue
    find "$p/drive_c" -maxdepth 9 -type d -name Experts -path "*/MQL5/Experts" 2>/dev/null \
      | sed 's|/Experts$||'
  done
fi
echo

echo "== Existing P912 output (if the recorder has already run) =="
if [ -n "$CANDIDATES" ]; then
  echo "$CANDIDATES" | while IFS= read -r p; do
    [ -z "$p" ] && continue
    find "$p/drive_c" -maxdepth 11 -type d -path "*/MQL5/Files/Aurum/P912" 2>/dev/null
  done
fi
echo
echo "Done. Paste this output back to Aurum/Claude. It contains paths only."
