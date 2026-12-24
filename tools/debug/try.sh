#!/bin/sh
# Try warp scenes in parallel on the original disc and put their last frames on one sheet (work/qa/try/sheet.png):
#   sh tools/debug/try.sh [-v NAME=VALUE].. scene1 scene2 ...
SKILL="$(python tools/skill.py)"
CUE="${CUE:-rom/Gakuen Sentai Solblast (Japan).cue}"
VARS=""
while [ "$1" = "-v" ]; do VARS="$VARS --var $2"; shift 2; done
mkdir -p work/qa/try
SHOTS=""
for s in "$@"; do
  while [ "$(jobs -r | wc -l)" -ge 6 ]; do sleep 0.2; done
  python -X utf8 "$SKILL/scripts/emu.py" "$CUE" --out "work/qa/try/$s" --script tools/debug/warp.lua --var "SCENE='$s'" \
    --var TRACE=1 $VARS --frames "${FRAMES:-8000}" > "work/qa/try/$s.log" 2>&1 &
  SHOTS="$SHOTS work/qa/try/$s/final.png"
done
wait
for s in "$@"; do
  if grep -q REACHED "work/qa/try/$s/log.txt" 2>/dev/null; then echo "ok   $s $(grep REACHED "work/qa/try/$s/log.txt")"
  else echo "MISS $s $(tail -n 2 "work/qa/try/$s.log" | tr '\n' ' ' | cut -c1-300)"; fi
done
python -X utf8 "$SKILL/scripts/sheet.py" $SHOTS --out work/qa/try/sheet.png --div 1 > work/qa/try/sheet.log 2>&1 || tail -n 3 work/qa/try/sheet.log
