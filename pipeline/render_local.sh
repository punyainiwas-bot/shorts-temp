#!/bin/bash
# usage: render_local.sh <script.json> <workdir> [video]   builds a project in <workdir> from engine/ + script, then renders review frames (or the video)
set -e
HERE="$(cd "$(dirname "$0")/.." && pwd)"; SCRIPT="$(readlink -f "$1")"; W="$2"; MODE="${3:-sheet}"
rm -rf "$W"; mkdir -p "$W"; cp -r "$HERE/engine/." "$W/"; cp "$SCRIPT" "$W/script.json"; mkdir -p "$W/data" "$W/review" "$W/renders"
PY="${PYBIN:-$HOME/.faceless-shorts/venv/bin/python}"
cd "$W"
"$PY" "$HERE/pipeline/voice.py" .
"$PY" "$HERE/pipeline/words.py" . || true
node tools/capture.mjs check | tail -3
node tools/capture.mjs cues | tail -1
"$PY" tools/mix.py . | tail -1
if [ "$MODE" = video ]; then node tools/capture.mjs video renders/out.mp4 | tail -1; else node tools/capture.mjs sheet review/all.jpg 0.7 8 | tail -1; fi
