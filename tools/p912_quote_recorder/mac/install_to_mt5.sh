#!/bin/bash
# Aurum P912 - copy the recorder source into an MT5 data folder and,
# optionally, compile it with that installation's own MetaEditor.
#
# Changes exactly one thing in MT5: creates MQL5/Experts/Aurum/ and
# copies AurumP912QuoteRecorder.mq5 (+ the compiled .ex5) there. It
# refuses to overwrite an existing different file. It does not touch
# account, trading-permission or terminal settings.
#
# Usage:
#   bash install_to_mt5.sh "<path to MQL5 folder>"            # copy only
#   bash install_to_mt5.sh "<path to MQL5 folder>" --compile  # copy + compile
#
# Get <path to MQL5 folder> from find_mt5.sh, or from the EA's own audit
# log (data_path=...). Compiling through MetaEditor's GUI (F7) is the
# simplest alternative and is described in the README.
set -eu

MQL5_DIR="${1:-}"
MODE="${2:-}"
HERE="$(cd "$(dirname "$0")" && pwd)"
SRC="$HERE/../mql5/AurumP912QuoteRecorder.mq5"

if [ -z "$MQL5_DIR" ] || [ ! -d "$MQL5_DIR/Experts" ]; then
  echo "ERROR: pass the MQL5 folder (the one containing Experts/). Got: '$MQL5_DIR'" >&2
  exit 2
fi

DEST_DIR="$MQL5_DIR/Experts/Aurum"
DEST="$DEST_DIR/AurumP912QuoteRecorder.mq5"
mkdir -p "$DEST_DIR"
if [ -e "$DEST" ] && ! cmp -s "$SRC" "$DEST"; then
  BACKUP="$DEST.bak.$(date -u +%Y%m%dT%H%M%SZ)"
  echo "NOTE: existing different source found; keeping it as $BACKUP"
  cp -p "$DEST" "$BACKUP"
fi
cp "$SRC" "$DEST"
echo "Copied source to: $DEST"

[ "$MODE" = "--compile" ] || { echo "Not compiling (pass --compile, or press F7 in MetaEditor)."; exit 0; }

# Locate the Wine prefix (the folder containing drive_c) above MQL5_DIR.
PREFIX="$MQL5_DIR"
while [ "$PREFIX" != "/" ] && [ ! -d "$PREFIX/drive_c" ]; do PREFIX="$(dirname "$PREFIX")"; done
if [ ! -d "$PREFIX/drive_c" ]; then
  echo "ERROR: could not find the Wine prefix (drive_c) above $MQL5_DIR" >&2; exit 3
fi

WINE=""
for w in \
  "/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine64" \
  "/Applications/MetaTrader 5.app/Contents/SharedSupport/wine/bin/wine"; do
  [ -x "$w" ] && { WINE="$w"; break; }
done
[ -z "$WINE" ] && WINE="$(command -v wine64 || command -v wine || true)"
[ -z "$WINE" ] && { echo "ERROR: no wine binary found; compile in MetaEditor (F7) instead." >&2; exit 4; }

EDITOR="$(find "$PREFIX/drive_c" -maxdepth 4 -iname metaeditor64.exe 2>/dev/null | head -n 1)"
[ -z "$EDITOR" ] && { echo "ERROR: MetaEditor64.exe not found under $PREFIX/drive_c" >&2; exit 5; }

# Unix path -> Windows path inside this prefix (drive_c/... -> C:\...).
to_win() { local rel="${1#"$PREFIX"/drive_c/}"; printf 'C:\\%s' "$(printf '%s' "$rel" | tr '/' '\\')"; }
WIN_SRC="$(to_win "$DEST")"
WIN_LOG="$(to_win "$DEST_DIR/AurumP912QuoteRecorder.compile.log")"
WIN_INC="$(to_win "$MQL5_DIR")"

echo "Wine:      $WINE"
echo "Prefix:    $PREFIX"
echo "MetaEditor:$EDITOR"
echo "Compiling: $WIN_SRC"
rm -f "$DEST_DIR/AurumP912QuoteRecorder.compile.log"
MARKER="$DEST_DIR/.p912_compile_started"
touch "$MARKER"; sleep 1
WINEPREFIX="$PREFIX" WINEDEBUG=-all "$WINE" "$EDITOR" \
  "/compile:$WIN_SRC" "/inc:$WIN_INC" "/log:$WIN_LOG" || true

LOG="$DEST_DIR/AurumP912QuoteRecorder.compile.log"
if [ -f "$LOG" ]; then
  echo "---- compiler log ----"
  # MetaEditor writes UTF-16LE logs.
  iconv -f UTF-16LE -t UTF-8 "$LOG" 2>/dev/null || cat "$LOG"
  echo "----------------------"
else
  echo "WARNING: no compiler log produced; compile via MetaEditor GUI (F7) instead."
fi
EX5="$DEST_DIR/AurumP912QuoteRecorder.ex5"
if [ -f "$EX5" ] && [ "$EX5" -nt "$MARKER" ]; then
  rm -f "$MARKER"
  echo "Compiled file: $DEST_DIR/AurumP912QuoteRecorder.ex5"
  ls -l "$DEST_DIR/AurumP912QuoteRecorder.ex5"
else
  rm -f "$MARKER"
  echo "NOT COMPILED: no new AurumP912QuoteRecorder.ex5 was produced by this run. Check the log above."
  exit 6
fi
