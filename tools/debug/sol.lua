-- Gakuen Sentai Solblast: RAM map and helpers shared by warp.lua and viewer.lua (docs/re/debug-tool.md).
-- Everything is plain RAM writes from L.on_frame: no --debugger needed. Addresses are for the dump in rom.sha1.
local S = {}
local mem = PCSX.getMemPtr()
local function off(a) return a % 0x200000 end
function S.u8(a) return mem[off(a)] end
function S.p8(a, v) mem[off(a)] = v % 256 end
function S.r16(a) a = off(a); local v = mem[a] + mem[a + 1] * 256; return v >= 0x8000 and v - 0x10000 or v end
function S.w16(a, v) a = off(a); v = v % 65536; mem[a] = v % 256; mem[a + 1] = math.floor(v / 256) end
function S.r32(a) a = off(a); return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216 end
function S.w32(a, v) S.w16(a, v % 65536); S.w16(a + 2, math.floor(v / 65536)) end

S.MODE = 0x800C6BD0      -- 0 schedule, 1 story, 2 battle, 3 title, 4 credits
S.FILE = 0x800C6BCE      -- story file number (index in the table at 0x800AD7F0)
S.TITLE = 0x800C6A24     -- title state; 0x22 = menu, waiting for input
S.SCHED = 0x800C6840     -- schedule state
S.STORY = 0x800C6856     -- story state; 3 = script running
S.BATTLE = 0x800C6AD0    -- battle state; 6 = formation, 0xC = command menu
S.CREDITS = 0x800C6A30   -- credits state
S.ENDING = 0x800C6A32    -- which ending's pictures the credits show (story file - 43)
S.BTYPE = 0x800C6BCC     -- battle type from the P command
S.STAGE = 0x800C6BA2     -- battle stage, from month + type
S.MONTH, S.DAY, S.WEEKDAY, S.WEEK = 0x800C6BBA, 0x800C6C04, 0x800C6BBC, 0x800C6BB8
S.PARTY = 0x801765D8     -- 6 halfwords: character in each slot, -1 = not joined; slot 5 = Karin (6)
S.STATS = 0x80194248     -- 10 characters x 31 halfwords
S.FLAGS = 0x801766C0     -- 100 halfwords of story flags
S.LOADMODE = 0x800C6C06  -- 1 = came from LOAD GAME, 2 = NEW GAME
S.PC, S.CODE = 0x800C6864, 0x800C6B58  -- story script: offset, base pointer
S.FREEZE = 0x800C6878    -- 1 = story interpreter waits
S.BOXBUSY = 0x800C6818   -- 1 = a text box is being drawn
S.HP = 0x801948A0        -- battle units, 0x34 bytes each: 0-4 (5) party, 6.. enemies; +0 HP, +2 max HP
S.ENEMIES = 0x800C6B7A

-- read when asked for: the EXE isn't in RAM yet when the script loads
function S.file_name(i)
  local p, s = off(S.r32(0x800AD7F0 + 4 * i)), ""
  while mem[p] ~= 0 and #s < 40 do s = s .. string.char(mem[p]); p = p + 1 end
  return s:match("(S_%w+)")
end
function S.file_no(name)
  for i = 0, 84 do if S.file_name(i) == name then return i end end
  error("no story file " .. tostring(name), 0)
end

-- Coroutine runner: S.run(fn) steps fn once a frame; fn uses S.wait/S.sleep/S.key.
local co
function S.run(fn) co = coroutine.create(fn) end
function S.step()
  if not co or coroutine.status(co) == "dead" then return end
  local ok, e = coroutine.resume(co)
  if not ok then error(e, 0) end
end
function S.sleep(n) for _ = 1, n or 1 do coroutine.yield() end end
function S.wait(cond, what, limit)
  local n = 0
  while not cond() do
    n = n + 1
    if n > (limit or 6000) then error("timeout waiting for " .. (what or "?") .. " " .. S.where(), 0) end
    coroutine.yield()
  end
end
function S.where()
  return string.format("mode=%d title=%x sched=%x story=%x battle=%x credits=%x file=%d", S.r16(S.MODE), S.r16(S.TITLE),
    S.r16(S.SCHED), S.r16(S.STORY), S.r16(S.BATTLE), S.r16(S.CREDITS), S.r16(S.FILE))
end
function S.key(k, gap) L.press(k, 5); L.press("-", gap or 12); S.wait(L.route_done, "keys"); S.sleep(1) end
function S.at(addr, v) return function() return S.r16(addr) == v end end
-- press k until cond holds
function S.mash(k, cond, what, limit)
  local n = 0
  while not cond() do
    n = n + 1
    if n > (limit or 200) then error("mashing " .. k .. " never reached " .. (what or "?") .. " " .. S.where(), 0) end
    S.key(k)
  end
end

-- Cold boot to the title menu, cutting the logos short once the title's pictures are loaded (title state 4).
function S.title()
  S.wait(function() return S.r16(S.MODE) == 3 and S.r16(S.TITLE) >= 4 and S.u8(0x8001BF08 + 3) == 0x27 end, "title", 6000)
  if S.r16(S.TITLE) < 0x20 then S.w16(S.TITLE, 0x20) end
  S.wait(S.at(S.TITLE, 0x22), "title menu")
  S.sleep(4)
end

function S.party(karin)
  for i = 0, 4 do S.w16(S.PARTY + 2 * i, i) end
  S.w16(S.PARTY + 10, karin and 6 or -1)
end
function S.date(m, d, wd) S.w16(S.MONTH, m); S.w16(S.DAY, d); if wd then S.w16(S.WEEKDAY, wd) end end
S.STATMAX = { 999, 999, 999, 999, 999, 999, 999, 999, 9999 }
function S.max_stats()
  for c = 0, 9 do for k = 1, 9 do S.w16(S.STATS + 62 * c + 2 * (k - 1), S.STATMAX[k]) end end
end

-- ---- story scripts ------------------------------------------------------------------------------------------------
-- Open the schedule on date m/d with its main menu ready. 8 April runs by itself, so not that day.
function S.schedule(m, d, wd)
  S.date(m, d, wd or 0)
  S.w16(S.LOADMODE, 0); S.w16(S.SCHED, 0); S.w16(S.MODE, 0)
  S.wait(function() return S.r16(S.MODE) == 0 and S.r16(S.SCHED) == 4 end, "schedule menu", 3000)
end
-- Start a story file. From the title it goes through the schedule, like the game: that loads the text box's frame.
function S.story(file)
  if S.r16(S.MODE) ~= 1 then
    if S.r16(S.MONTH) == 4 and S.r16(S.DAY) == 8 then S.date(4, 9, 1) end
    if S.r16(S.MODE) ~= 0 or S.r16(S.SCHED) ~= 4 then S.schedule(S.r16(S.MONTH), S.r16(S.DAY), S.r16(S.WEEKDAY)) end
    S.w16(S.FILE, file); S.w16(S.SCHED, 0x4B)
    S.wait(function() return S.r16(S.MODE) == 1 end, "story mode", 1500)
    S.wait(function() return S.r16(S.STORY) == 3 end, "story file " .. file)
    return
  end
  -- leftovers of a file frozen by the viewer
  for _, a in ipairs({ S.FREEZE, 0x800C6874, 0x800C686A, 0x800C686C, 0x800C686E, 0x800C6870, 0x800C6872, 0x800C685E, 0x800C6860 }) do S.w16(a, 0) end
  S.w32(S.PC, 0)
  S.w16(S.FILE, file); S.w16(S.STORY, 0); S.w16(S.MODE, 1)
  S.sleep(2)
  S.wait(function() return S.r16(S.MODE) == 1 and S.r16(S.STORY) == 3 and S.r16(S.FILE) == file end, "story file " .. file)
end

-- Compiled script -> list of {op, at, len}; T entries also get text = offset of the first text byte.
local ARGS = { S = 1, C = 3, H = 3, M = 1, V = 6, W = 2, J = 1, B = 3, F = 1, P = 2, L = 4 }
local INLINE = { S = 1, C = 3, M = 1, V = 6, W = 2 }
function S.text_end(a)  -- a: address of a box's text; returns the address of its E
  a = off(a)
  local stop = a + 6000
  while a < stop do
    local c = mem[a]
    if (c >= 0x81 and c <= 0x9F) or c >= 0xE0 then a = a + 2
    elseif c == 0x45 then return a
    else a = a + 1 + (INLINE[string.char(c)] or 0) end
  end
  error("text without E", 0)
end
function S.parse()
  local base, pc, ops = off(S.r32(S.CODE)), 0, {}
  while true do
    local c = mem[base + pc]
    local op = string.char(c)
    local e = { op = op, at = pc }
    if op == "T" then
      e.text = pc + 1
      pc = S.text_end(base + pc + 1) - base + 1
    else
      if ARGS[op] == 2 then e.arg = mem[base + pc + 1] * 256 + mem[base + pc + 2] end
      pc = pc + 1 + (ARGS[op] or 0)
    end
    ops[#ops + 1] = e
    -- the compiled script is shorter than its source, so the source's tail follows the last Z; a real section starts
    -- with a label
    if op == "Z" and mem[base + pc] ~= 0x4C then return ops end
    if pc > 60000 then error("script end not found", 0) end
  end
end
function S.interpreter_idle()
  if S.r16(S.BOXBUSY) ~= 0 then return false end
  for _, a in ipairs({ 0x800C686A, 0x800C686C, 0x800C686E, 0x800C6870, 0x800C6872, 0x800C6874 }) do
    if S.r16(a) ~= 0 then return false end
  end
  return true
end
-- Stop the interpreter. A portrait or background command blocks inside it for up to 20 frames and moves the offset when
-- it returns, so wait for the flag the frozen interpreter itself sets.
function S.freeze()
  S.w16(0x800C6874, 0); S.w16(S.FREEZE, 1)
  S.wait(function() return S.r16(0x800C6874) == 1 end, "frozen script", 600)
end
-- Drop whatever the script is waiting for and go on at offset pc.
function S.goto_pc(pc)
  S.freeze()
  S.p8(0x800C685E, 1); S.wait(function() return S.r16(S.BOXBUSY) == 0 end, "box end", 900)
  -- the interpreter writes its offset back at its end, so a write that lands inside it is lost: repeat until it stays
  local held = 0
  while held < 4 do
    held = S.r32(S.PC) == pc and held + 1 or 0
    for _, a in ipairs({ 0x800C686A, 0x800C686C, 0x800C686E, 0x800C6870, 0x800C6872, 0x800C685E, 0x800C6860 }) do S.w16(a, 0) end
    S.w32(S.PC, pc)
    S.sleep(1)
  end
  S.w16(S.FREEZE, 0)
end

-- What the box-start routine 0x8001E65C does: only RAM writes. text: address of a string that ends in E.
function S.open_box(text, speed)
  S.w16(0x800C681E, speed); S.w16(0x800C681A, 0); S.w32(0x800C682C, 0)
  S.w16(0x800C6834, 1); S.w16(0x800C6836, 0); S.w16(0x800C683A, 0)
  S.w32(0x800C6B04, text); S.w32(0x800C6B00, text)
  for i, a in ipairs({ 0x801887B3, 0x801887D7, 0x801887FB, 0x8018881F }) do S.p8(a, 0x10 * i) end
  S.p8(0x8018878F, 0); S.p8(0x80188843, 0x50)
  for _, a in ipairs({ 0x80188788, 0x801887AC, 0x801887D0, 0x801887F4, 0x80188818, 0x8018883C }) do S.w16(a, 0) end
  S.w16(0x800C6826, 0); S.w16(0x800C6838, 0)
  S.w16(S.BOXBUSY, 1)
end

return S
