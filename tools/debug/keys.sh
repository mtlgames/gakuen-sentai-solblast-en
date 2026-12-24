#!/bin/sh
# Explore menus: one emulator per argument "scene:key key key", all at once, one shot after each key, sheets in work/qa/keys/N.png:
#   sh tools/debug/keys.sh "sched_keys:circle down circle" "title_keys:down circle"
SKILL="$(python tools/skill.py)"
CUE="${CUE:-rom/Gakuen Sentai Solblast (Japan).cue}"
mkdir -p work/qa/keys
i=0
for a in "$@"; do
  i=$((i + 1))
  rm -f work/qa/keys/$i/k*.png
  python -X utf8 "$SKILL/scripts/emu.py" "$CUE" --out "work/qa/keys/$i" --script tools/debug/warp.lua --var "SCENE='${a%%:*}'" \
    --var "WARPKEYS='${a#*:}'" $VARS --frames "${FRAMES:-8000}" > "work/qa/keys/$i.log" 2>&1 &
done
wait
i=0
for a in "$@"; do
  i=$((i + 1))
  echo "== $i $a"; grep -h "^KEY\|^REACHED" "work/qa/keys/$i/log.txt" | cut -c1-90; cat "work/qa/keys/$i/lua_error.txt" 2>/dev/null
  python -X utf8 tools/montage.py "work/qa/keys/$i.png" 4 320 work/qa/keys/$i/k*.png
done
