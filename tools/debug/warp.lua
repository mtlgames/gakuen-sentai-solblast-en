-- Debug warp: from a cold boot to any scene by name. Scene list and proof flags: tools/debug/scenes.tsv.
--   python -X utf8 "$SKILL/scripts/emu.py" DISC.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='story_S_01A'" --frames 6000
-- The run ends (final shot, state) a few frames after the scene is reached; --var HOLD=N keeps it running N frames longer.
-- Options, each --var NAME=1: GOD (party HP pinned in battle), FAST (every character at maximum stats)
local S = dofile(ROOT .. "tools/debug/sol.lua")
local SCENES = {}
-- ok must hold as well as the flag in scenes.tsv, from the moment the scene is reached. Without a SCENE (edited saves,
-- scene_states.py --sav-cases) the script only watches: a loaded save is one with the schedule open on another date than
-- the new game's 8 April.
local ok = function() return S.r16(S.MODE) == 0 and not (S.r16(S.MONTH) == 4 and S.r16(S.DAY) == 8) end
local r16, w16, wait, sleep, key, at = S.r16, S.w16, S.wait, S.sleep, S.key, S.at

local function mode_is(m, addr, v)
  return function() return r16(S.MODE) == m and (addr == nil or r16(addr) == v) end
end

-- ---- story: story_<FILE> opens the file at its first box; choice_<FILE>_<n> its n-th choice; ----
-- ---- battle_<FILE>_<n> its n-th battle ----
-- the month each story file plays in (0x80034090): the battle stage comes from it
local function month_of(f)
  if f < 5 then return 4 elseif f < 7 then return 8 elseif f < 13 then return 11 elseif f < 29 then return 12
  elseif f < 34 then return 1 elseif f < 43 then return 2 elseif f < 54 then return 3 end
  local m = { [54] = 5, [58] = 5, [59] = 5, [55] = 10, [56] = 10, [57] = 10 }
  return m[f] or 9
end
local function open_story(name, month)
  local f = S.file_no(name)
  S.party(f >= 13); S.date(month or month_of(f), 15, 0)
  S.story(f)
  ok = function() return r16(S.MODE) == 1 and r16(S.FILE) == f end
  return f
end
local function run_story(name)
  open_story(name)
  wait(function() return r16(S.BOXBUSY) == 1 or r16(S.MODE) ~= 1 end, "first box", 3000)
  sleep(60)
end
local function nth(ops, n, pred, what)
  for i, e in ipairs(ops) do
    if pred(e) then n = n - 1; if n == 0 then return i end end
  end
  error("no such " .. what .. " in " .. SCENE, 0)
end
local function run_choice(name, n)
  open_story(name)
  sleep(30)
  local ops = S.parse()
  local i = nth(ops, n, function(e) return e.op == "B" end, "choice")
  while ops[i].op ~= "T" do i = i - 1 end
  S.goto_pc(ops[i].at)
  wait(at(0x800C686C, 1), "choice cursor", 1500)
  sleep(20)
end
-- box_<FILE>_<n>: the n-th box (T command, numbered as in the string viewer), played from the last jump before it (a
-- section starts there: the compiled script has no labels), so its pictures are up; for sections behind a battle
local function run_box(name, n)
  open_story(name)
  sleep(30)
  local ops = S.parse()
  local i = nth(ops, n, function(e) return e.op == "T" end, "box")
  local from = i
  while from > 1 and ops[from - 1].op ~= "J" do from = from - 1 end
  S.goto_pc(ops[from].at)
  S.mash("circle", function() return r16(S.MODE) ~= 1 or (S.r32(S.PC) > ops[i].at and r16(S.BOXBUSY) == 1) end, "box " .. n, 400)
  sleep(90)
end
local BATTLE = { [140] = 0, [170] = 0, [171] = 1, [172] = 2, [173] = 3 }
-- battle_<FILE>_<n>_m<month> plays it on another month's stage
local function run_battle(name, n, month)
  open_story(name, month)
  local ops = S.parse()
  local i = nth(ops, n, function(e) return e.op == "P" and BATTLE[e.arg] end, "battle")
  if i > 1 then sleep(30); S.goto_pc(ops[i].at) end   -- S_26A starts with it
  ok = mode_is(2)
  wait(mode_is(2, S.BATTLE, 6), "formation", 1500)
  sleep(30)
end

-- ---- inside a battle: bt_<what>[_<unit>] in the first battle with all five, Karin on the bench ----
local CUR = 0x80189F44   -- menu or unit cursor
local function bstate(v) return at(S.BATTLE, v) end
local function skills()  -- every weapon attack (14-16) and special (19-21) learned
  for c = 0, 9 do for _, k in ipairs({ 14, 15, 16, 19, 20, 21 }) do w16(S.STATS + 62 * c + 2 * k, 1) end end
end
local function power()  -- every party unit can afford everything
  skills()
  for i = 0, 5 do local a = S.HP + 0x34 * i; w16(a + 4, 99); w16(a + 0x14, 99) end
end
local function bpick(i, state)
  w16(CUR, i); sleep(3); key("circle", 8)
  if state then wait(bstate(state), string.format("battle state %x", state), 1500); sleep(25) end
end
local function place()  -- put every unit on a free cell; ends at "is this formation OK?"
  local dirs, k = { "up", "up", "left", "down", "down", "right" }, 0
  while r16(S.BATTLE) ~= 0x82 do
    k = k + 1
    if k > 80 then error("formation never done " .. S.where(), 0) end
    local units = r16(0x800C6B70)
    if r16(S.BATTLE) == 6 then
      key("circle", 14)
      for _ = 1, units do key("down", 14) end   -- all start on the same cell: the n-th unit walks n cells on
    elseif r16(S.BATTLE) == 7 then
      key("circle", 20)
      if r16(S.BATTLE) == 7 and r16(0x800C6B70) == units then key(dirs[k % #dirs + 1], 10) end
    else sleep(5) end
  end
  sleep(40)
end
local function to_units(name, n, month)   -- formation done, first hero turn: the unit cursor
  run_battle(name or "S_14B", n or 1, month or 9)
  place()
  sleep(20); w16(CUR, 0); sleep(2); key("circle")
  wait(bstate(9), "unit choice", 3000); sleep(30)
end
local function to_command(unit)
  to_units(); power()
  bpick(unit or 0, 0xC)
end
function SCENES.bt_formation_ok() run_battle("S_14B", 1, 9); place() end
function SCENES.bt_units() to_units() end
function SCENES.bt_command() to_command() end
function SCENES.bt_move() to_command(); bpick(2, 0x10) end
function SCENES.bt_status() to_command(); bpick(3, 0x7C) end
function SCENES.bt_cursor_type() to_command(); bpick(4, 0x85) end
function SCENES.bt_support() to_command(); bpick(1, 0x18) end
function SCENES.bt_support_act() SCENES.bt_support(); key("circle", 8); sleep(40) end   -- the unit in its guard pose
function SCENES.bt_attack()to_command(); bpick(0, 0x21) end
-- Cells are 24 units deep: a unit in row 5 (front) has the normal attacks and its first set of specials, in row 6 (back)
-- the second set.
local function row_of(unit, row) w16(0x80194762 + 8 * unit, 24 * row + 12) end
function SCENES.bt_attack_normal() to_units(); row_of(0, 5); power(); bpick(0, 0xC); bpick(0, 0x21); bpick(0, 0x26) end
function SCENES.bt_attack_weapon() to_command(); bpick(0, 0x21); bpick(1); sleep(40) end
-- bt_special_<unit>_<f|b>_<n>: the special-attack list of party unit 0-4 in the front or back row, cursor on entry 0-2
-- (name, cost, description)
local function specials(unit, row, n)
  to_units(); row_of(unit, row == "f" and 5 or 6); power()
  bpick(unit, 0xC); bpick(0, 0x21); bpick(2, 0x3E)
  for _ = 1, n do key("up", 12) end
  sleep(20)
end
function SCENES.bt_special_who() specials(0, "b", 0); key("circle", 8); wait(bstate(0x44), "alone or all", 600); sleep(30) end
local function busy() local b = r16(S.BATTLE); return b >= 0x4C and b <= 0x53 end
function SCENES.bt_special_act()  -- the attack's name while it runs
  SCENES.bt_special_who(); key("circle", 8)
  S.mash("circle", busy, "special attack", 60); wait(bstate(0x52), "attack name", 3000); sleep(5)
end
-- all five below half HP with BP to spare: the joint attack
local function weak()
  for i = 0, 4 do local a = S.HP + 0x34 * i; w16(a, 5) end
  power()
end
function SCENES.bt_combo_ready() to_units(); weak(); w16(S.BATTLE, 8); sleep(60) end
function SCENES.bt_combo_menu()
  to_units(); weak(); bpick(0, 0xC); bpick(0, 0x21); bpick(2, 0x6E)
end
function SCENES.bt_combo_act() SCENES.bt_combo_menu(); bpick(1, 0x74) end
-- command 5 ends the party's turn; every unit's turn has to end
local function end_turn()
  for u = 0, 4 do
    if r16(S.BATTLE) ~= 9 then S.wait(function() local b = r16(S.BATTLE); return b == 9 or b >= 0x5A and b < 0x69 or b == 0x79 end, "next unit", 1500); sleep(10) end
    if r16(S.BATTLE) ~= 9 then return end
    bpick(u, 0xC); bpick(5); sleep(30)
  end
end
function SCENES.bt_enemy_turn() to_units(); end_turn(); wait(function() local b = r16(S.BATTLE); return b >= 0x5C and b <= 0x68 end, "enemy turn", 2000) end
function SCENES.bt_enemy_attack() SCENES.bt_enemy_turn(); wait(function() return r16(S.BATTLE) == 0x5E or r16(S.BATTLE) == 0x63 end, "enemy attack", 3000); sleep(15) end
local function kill(first, count) for i = first, first + count - 1 do w16(S.HP + 0x34 * i, 0) end end
-- a win goes back to the story script after the P command
local function win(name, n, month)
  to_units(name, n, month); kill(6, r16(S.ENEMIES)); w16(S.BATTLE, 10)
  ok = mode_is(1)
  wait(mode_is(1), "story after the win", 4000)
  wait(function() return r16(S.BOXBUSY) == 1 or r16(S.MODE) ~= 1 end, "box after the win", 3000)
  sleep(200)
end
function SCENES.bt_win() win() end
-- the first defeat brings the party back once, the second is the game over
function SCENES.bt_revive() to_units(); kill(0, 5); w16(S.BATTLE, 10); sleep(200) end
function SCENES.bt_gameover()
  to_units(); w16(0x800C6B9E, 1); kill(0, 5); w16(S.BATTLE, 10)
  ok = mode_is(3)
  wait(mode_is(3), "game over", 3000); S.title()   -- there is no game-over screen: straight back to the title
end

-- ---- schedule ----
local function schedule(m, d, wd, karin)
  S.party(karin)
  ok = mode_is(0)
  S.schedule(m, d, wd)
  sleep(20)
end
local function pick(i, state, what)  -- choose row i of the open menu
  w16(0x801888C4, i); sleep(2); key("circle")
  if state then wait(at(S.SCHED, state), what or string.format("schedule state %x", state), 1500); sleep(20) end
end
function SCENES.sched_main() schedule(6, 7) end
function SCENES.sched_main_karin() schedule(1, 11, 0, true) end
function SCENES.sched_system() schedule(6, 7); pick(0, 0x55) end
function SCENES.sched_item1() schedule(6, 7); pick(1, 0x7C) end
local function fill_week(what)  -- slots: who, what for each weekday
  for d = 0, 5 do S.p8(0x801888A8 + 2 * d, d % 5); S.p8(0x801888A9 + 2 * d, what and what[d + 1] or d) end
end
function SCENES.sched_execute() schedule(6, 7); fill_week(); pick(2, 0x3C) end
function SCENES.sched_execute_unset() schedule(6, 7); pick(2); sleep(30) end
function SCENES.sched_train_who() schedule(6, 7); pick(3, 0x12) end
function SCENES.sched_train_what() schedule(6, 7); pick(3, 0x12); pick(0, 0x18) end
function SCENES.sched_develop() schedule(6, 7); pick(4, 0x34) end

function SCENES.sched_train_day() schedule(6, 7); pick(3, 0x12); pick(0, 0x18); pick(0, 8) end
function SCENES.sched_profile_karin() schedule(1, 11, 0, true); pick(3, 0x12); pick(5, 0x18) end
-- the third entry of the training menu: raise a learned skill, or learn one (nothing learned yet)
function SCENES.sched_skill_learn() schedule(6, 7); pick(3, 0x12); pick(0, 0x18); pick(2, 0x24) end
function SCENES.sched_develop_day() schedule(6, 7); pick(4, 0x34); pick(0, 8) end
local function run_week(m, d)  -- execute the week: training days, level-ups, Saturday's story
  schedule(m or 6, d or 7); fill_week(); pick(2, 0x3C); key("circle")
  wait(at(S.SCHED, 0x42), "first day", 1500)
end
function SCENES.sched_week_day() run_week(); sleep(40) end
function SCENES.sched_week_result() run_week(); wait(function() return r16(S.SCHED) >= 0x43 and r16(S.SCHED) <= 0x45 end, "day result", 1500); sleep(30) end
-- month cards: the last week of a month, run to its end. month_<m> is the card that opens month m
local LASTDAY = { 31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31 }
local function run_month(m)
  local prev = (m + 10) % 12 + 1
  schedule(prev, LASTDAY[prev] - 3); fill_week(); pick(2, 0x3C); key("circle")
  wait(at(S.SCHED, 0xB5), "month card " .. m, 6000); sleep(30)
end

-- memory card (emu.py gives each run a fresh formatted card): save_<step>, load_<step>
local function save_to(state)
  schedule(6, 7); pick(0, 0x55); key("circle")
  local seen = {}
  S.wait(function()
    local s = r16(S.SCHED)
    if (s == 0x65 or s == 0x6D or s == 0x70) and s ~= state and not seen[s] then seen[s] = true; L.press("-", 20); L.press("circle", 5); L.press("-", 5) end
    return s == state
  end, string.format("save state %x", state), 6000)
  sleep(30)
end
function SCENES.save_create() save_to(0x65) end          -- no data on this card: create it?
function SCENES.save_slots() save_to(0x6D) end           -- which file?
function SCENES.save_overwrite()                         -- overwrite?
  save_to(0x73); wait(at(S.SCHED, 0x6D), "slots after the save", 2000); sleep(30)
  key("circle"); wait(at(S.SCHED, 0x70), "overwrite?", 1500); sleep(30)
end
function SCENES.save_writing() save_to(0x72) end
-- loading_<0-12>: the random "now loading" pictures (picture ids 0x1EC-0x1F8). The game picks one by chance, so point
-- every name in that range at the wanted file, then leave the schedule for a story file and stop while it loads.
local function run_loading(n)
  local T = 0x800ADCBC
  local p = S.r32(T + 4 * (0x1EC + n))
  for i = 0, 12 do S.w32(T + 4 * (0x1EC + i), p) end
  schedule(6, 7); w16(S.FILE, S.file_no("S_12A")); w16(S.SCHED, 0x4B)
  ok = function() return r16(S.MODE) == 1 and S.r32(T + 4 * 0x1EC) == p end
  wait(mode_is(1, S.STORY, 1), "story loading", 1500); sleep(40)
end
local function saved() save_to(0x73); wait(at(S.SCHED, 0x6D), "slots after the save", 2000); sleep(30) end
function SCENES.save_done() saved() end
local function load_slots()
  saved(); key("cross"); wait(at(S.SCHED, 0x55), "system menu", 1500); sleep(10)
  key("down"); key("circle"); wait(at(S.SCHED, 0x6D), "slots to load", 3000); sleep(30)
end
function SCENES.load_slots() load_slots() end
function SCENES.load_confirm() load_slots(); key("circle"); wait(at(S.SCHED, 0x77), "load?", 1500); sleep(30) end
function SCENES.sched_quit() schedule(6, 7); pick(0, 0x55); key("down"); key("down"); key("circle"); wait(at(S.SCHED, 0x8B), "quit?", 1500); sleep(30) end
function SCENES.quicksave_done() schedule(6, 7); pick(1, 0x7C); key("circle"); wait(at(S.SCHED, 0x7E), "quick save", 1500); sleep(30) end
function SCENES.title_load_empty() ok = mode_is(0); key("down"); key("circle"); wait(at(S.SCHED, 0x56), "no data", 4000); sleep(30) end
function SCENES.newgame() ok = mode_is(1); key("circle"); wait(mode_is(1, S.STORY, 3), "first story file", 4000); wait(at(S.BOXBUSY, 1), "first box", 3000); sleep(60) end

-- sched_keys: exploring. --var "WARPKEYS='down circle circle'" from the main menu, one shot after each key
function SCENES.sched_keys()
  S.party(true); S.max_stats(); skills()
  schedule(DATE and DATE[1] or 6, DATE and DATE[2] or 7, 0, true)
  local i = 0
  for k in (WARPKEYS or ""):gmatch("%S+") do i = i + 1; key(k); sleep(45); L.log("KEY " .. i .. " " .. k .. " " .. S.where()); L.shot(string.format("k%02d_%s.png", i, k)) end
end
function SCENES.title_keys()
  ok = function() return true end
  local i = 0
  for k in (WARPKEYS or ""):gmatch("%S+") do i = i + 1; key(k); sleep(200); L.log("KEY " .. i .. " " .. k .. " " .. S.where()); L.shot(string.format("k%02d_%s.png", i, k)) end
end

-- ---- credits_<FILE> plays the ending's credits to the last picture ----
local function run_credits(name)
  local f = S.file_no(name)
  w16(S.FILE, f); w16(S.ENDING, f - 43); w16(S.CREDITS, 0); w16(S.MODE, 4)
  ok = mode_is(4)
  wait(mode_is(4, S.CREDITS, 4), "end of the credits", 12000)
  sleep(30)
end

function SCENES.title() ok = mode_is(3) end

local function find(name)
  if SCENES[name] then return SCENES[name] end
  local s = name:match("^story_(S_%w+)$")
  if s then return function() run_story(s) end end
  local f, n = name:match("^choice_(S_%w+)_(%d+)$")
  if f then return function() run_choice(f, tonumber(n)) end end
  local bf, bn = name:match("^box_(S_%w+)_(%d+)$")
  if bf then return function() run_box(bf, tonumber(bn)) end end
  local b, k, m = name:match("^battle_(S_%d+%a)_(%d+)_?m?(%d*)$")
  if b then return function() run_battle(b, tonumber(k), tonumber(m)) end end
  local u, row, e = name:match("^bt_special_(%d)_([fb])_(%d)$")
  if u then return function() specials(tonumber(u), row, tonumber(e)) end end
  local ln = name:match("^loading_(%d+)$")
  if ln then return function() run_loading(tonumber(ln)) end end
  local mm = name:match("^month_(%d+)$")
  if mm then return function() run_month(tonumber(mm)) end end
  local c = name:match("^credits_(S_%w+)$")
  if c then return function() run_credits(c) end end
end

local last, stopAt, reached, started
L.on_frame(function(n)
  if not started and SCENE and SCENE ~= "" then
    started = true
    ok = function() return true end
    S.run(function()
      S.title()
      local fn = find(SCENE) or error("warp.lua: no scene " .. tostring(SCENE), 0)
      if FAST then S.max_stats() end
      L.log("WARP " .. SCENE .. " frame " .. L.frame)
      fn()
      if SHOW then  -- the address of a pointer to a string: put that string into this scene's text box
        S.sleep(30)
        S.open_box(S.r32(SHOW), 0xFF)
        S.sleep(40)
      end
      reached = true
      L.log("REACHED " .. S.where() .. " frame " .. L.frame)
    end)
  end
  S.step()
  if TRACE then
    local w = S.where()
    if w ~= lastw then L.log(n .. " " .. w); lastw = w end
  end
  if GOD and r16(S.MODE) == 2 then
    for i = 0, 5 do local a = S.HP + 0x34 * i; if r16(a) > 0 then w16(a, r16(a + 2)) end end
  end
  if SCENE_FLAG then
    local now = (reached or SCENE == nil) and S.u8(SCENE_FLAG) == SCENE_VAL and ok()
    if now ~= last then
      L.log((now and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last = now
    end
  end
  if reached and not stopAt then stopAt = n + (HOLD or 10) end
  if stopAt and n == stopAt then L.stop() end
end)
