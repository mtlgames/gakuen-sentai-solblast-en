-- Human QA text hook: names the string on screen in each report (humanqa.py play --hook tools/debug/textlog.lua).
-- Same keys as build/strings.tsv and the coverage block in warp.lua (01FFNNNN = story file FF, box NNNN; else the
-- string's address), but always on and logging repeats: L.text keeps how recently each string was shown.
-- Polls RAM once a frame, no read hooks.
local S = dofile(ROOT .. "tools/debug/sol.lua")
local r16 = S.r16
local seen = {}
local function text(key)
  if not key or key == 0 then return end
  if L.text then
    L.text(key)
  elseif not seen[key] then
    seen[key] = true
    L.log(string.format("TEXT %08X", key))
  end
end

local last_ptr, file, code, boxes = 0, -1, 0, {}
local last_static
local function static(key)  -- screens drawn from a fixed string: once each time the string changes
  if key ~= last_static then last_static = key; text(key) end
end

L.on_frame(function()
  if S.u8(0x8001BF08 + 3) ~= 0x27 then return end  -- the game's EXE isn't loaded yet
  local mode = r16(S.MODE)
  local ptr = S.r32(0x800C6B00)
  if ptr ~= last_ptr and ptr >= 0x80010000 and ptr < 0x80200000 then
    last_ptr = ptr
    local base = S.r32(S.CODE)
    if mode == 1 and base >= 0x80010000 and ptr >= base and ptr < base + 65000 then
      local f = r16(S.FILE)
      if f ~= file or base ~= code or not boxes[ptr - base] then
        file, code, boxes = f, base, {}
        local ok, ops = pcall(S.parse)
        if ok then
          local k = 0
          for _, e in ipairs(ops) do if e.op == "T" then k = k + 1; boxes[e.text] = k end end
        end
      end
      local n = boxes[ptr - base]
      if n then text(0x01000000 + f * 0x10000 + n) end
    else
      text(ptr)
    end
  end
  if mode == 0 and r16(S.SCHED) == 0x6D then
    static(0x8019E980)
  elseif mode == 4 and (r16(S.CREDITS) == 3 or r16(S.CREDITS) == 4) then
    local first = S.r32(0x800AEE38)
    if first ~= last_static then
      last_static = first
      for p = 0, 4 do text(S.r32(0x800AEE38 + 4 * p)) end
    end
  elseif mode == 2 and r16(S.BATTLE) == 0x3E then
    local u, back = r16(0x800C6B72), r16(0x800C6B78)
    local hero = r16(S.PARTY + 2 * u)
    local i = (r16(0x800C6B8C) == 1 and hero == 0) and (18 + back) or (hero * 2 + back)
    if i >= 0 and i < 20 then static(0x8019DF80 + i * 128) end
  else
    last_static = nil
  end
end)
