-- String viewer: any text in the game's own box, from a cold boot, without playing to it.
--   python -X utf8 "$SKILL/scripts/emu.py" DISC.cue --out work/qa/view --script tools/debug/viewer.lua --var "TEXT='S_01A:1-5,S_05D:12,0x800A8B10'" --frames 30000
-- Ids: <story file>:<n> or :<n>-<m> or :all, n = the n-th box (T command) of the file, counted from 1 in disc order;
--      0x8....... = the address of an EXE string.
-- The box opens at the speed the game uses. One shot each time a row is finished from the second on, and one at the end:
-- <id>_r<row>.png, <id>_end.png; so a box longer than its 3 visible rows is seen whole. log.txt gets
-- "TEXT <id> rows=<n>" for each one shown and "VIEWED <count>" at the end.
local S = dofile(ROOT .. "tools/debug/sol.lua")
local BUF = 0x80197000            -- free RAM (docs/re/text-engine.md)
local ROW = 0x800C6824            -- the row being written
local INLINE = { S = 1, C = 3, M = 1, V = 6, W = 2, X = 0 }   -- voice, music, waits, portraits: not part of the text

-- Copy a box's text to BUF without its inline commands.
local function copy(a)
  local o = BUF
  while true do
    local c = S.u8(a)
    if (c >= 0x81 and c <= 0x9F) or c >= 0xE0 then
      S.p8(o, c); S.p8(o + 1, S.u8(a + 1)); a = a + 2; o = o + 2
    elseif c == 0x45 or c == 0 then break
    elseif INLINE[string.char(c)] then a = a + 1 + INLINE[string.char(c)]
    else S.p8(o, c); a = a + 1; o = o + 1 end
    if o > BUF + 0x4000 then error("text without an end", 0) end
  end
  S.p8(o, 0x45); S.p8(o + 1, 0)
end

-- What the box-start routine 0x8001E65C does: only RAM writes.
local function open_box(speed)
  S.w16(0x800C681E, speed); S.w16(0x800C681A, 0); S.w32(0x800C682C, 0)
  S.w16(0x800C6834, 1); S.w16(0x800C6836, 0); S.w16(0x800C683A, 0)
  S.w32(0x800C6B04, BUF); S.w32(0x800C6B00, BUF)
  for i, a in ipairs({ 0x801887B3, 0x801887D7, 0x801887FB, 0x8018881F }) do S.p8(a, 0x10 * i) end
  S.p8(0x8018878F, 0); S.p8(0x80188843, 0x50)
  for _, a in ipairs({ 0x80188788, 0x801887AC, 0x801887D0, 0x801887F4, 0x80188818, 0x8018883C }) do S.w16(a, 0) end
  S.w16(0x800C6826, 0); S.w16(0x800C6838, 0)
  S.w16(S.BOXBUSY, 1)
end

local shown = 0
local function show(id, addr)
  copy(addr)
  open_box(SPEED or 1)
  S.sleep(1)
  local file, row, n = id:gsub("[^%w]", "_"), 0, 0
  while S.r16(S.BOXBUSY) ~= 0 do
    local r = S.r16(ROW)
    if r ~= row then row = r; if r >= 2 then L.shot(string.format("%s_r%d.png", file, r)) end end
    n = n + 1
    if n > 4000 then error("box never finished: " .. id .. " " .. S.where(), 0) end
    S.sleep(1)
  end
  S.sleep(3)
  L.shot(file .. "_end.png")
  L.log("TEXT " .. id .. " rows=" .. (S.r16(ROW) + 1))
  shown = shown + 1
end

local function view(list)
  local loaded, ops
  for id in list:gmatch("[^,%s]+") do
    if not loaded or (id:match("^S_") and id:sub(1, 5) ~= loaded) then
      loaded = id:match("^(S_%w+)") or "S_12A"        -- an EXE string needs some story file for its box
      S.party(true); S.date(6, 7, 0)
      S.story(S.file_no(loaded))
      -- the script itself fades in and draws the box frame: let it get to its first box, unless a battle comes first
      for _, e in ipairs(S.parse()) do
        if e.op == "P" then break end      -- S_26A: the text shows without the frame
        if e.op == "T" then S.wait(function() return S.r16(S.BOXBUSY) == 1 end, "first box", 3000); S.sleep(90); break end
      end
      S.freeze(); S.p8(0x800C685E, 1)
      S.wait(function() return S.r16(S.BOXBUSY) == 0 end, "box end", 900)
      S.p8(0x800C685E, 0)
      ops = {}
      for _, e in ipairs(S.parse()) do if e.op == "T" then ops[#ops + 1] = e.text end end
      L.log("FILE " .. loaded .. " boxes=" .. #ops)
    end
    if id:match("^0x") then
      show(id, tonumber(id))
    else
      local a, b = id:match(":(%d+)%-?(%d*)$")
      if id:match(":all$") then a, b = 1, #ops end
      a = tonumber(a); b = tonumber(b) or a
      if not a or a < 1 or b > #ops then error("no text " .. id .. ": the file has " .. #ops .. " boxes", 0) end
      for n = a, b do show(loaded .. ":" .. n, S.r32(S.CODE) + ops[n]) end
    end
  end
end

local started
L.on_frame(function()
  if not started then
    started = true
    S.run(function()
      if not TEXT then error("viewer.lua needs --var \"TEXT='S_01A:1'\"", 0) end
      S.title(); view(TEXT)
      L.log("VIEWED " .. shown)
      L.stop()
    end)
  end
  S.step()
end)
