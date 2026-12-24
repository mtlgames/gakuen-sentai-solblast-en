-- Phase-1 proof run (needs --debugger):
--   1. every BIOS font read (0x8008E120, a0 = Shift-JIS code) and the routine that asked for it
--   2. every text-box start (0x8001E65C: a0 text, a1 speed, a2 flags, a3 right-shifted layout) with its caller
--   3. trap fill of the RAM thought to be free (TRAP_LO..TRAP_HI) at TRAP_AT, checked at every CHECK_EVERY frames
local ffi = require("ffi")
local mem = PCSX.getMemPtr()
local LO, HI = TRAP_LO or 0x197000, TRAP_HI or 0x1E8000
local AT, EVERY = TRAP_AT or 1000, CHECK_EVERY or 600
local fonts, filled = {}, false
-- NOHOOKS=true: trap check only, at full speed without --debugger. TRAP_AT must be after the BIOS shell (~frame 600).

if not NOHOOKS then L.on_exec(0x8008E120, function()
  local r = PCSX.getRegisters().GPR.n
  local k = string.format("caller %08x", bit.band(tonumber(r.ra), 0xFFFFFFFF) % 0x100000000)
  fonts[k] = (fonts[k] or 0) + 1
end)

L.on_exec(0x8001E65C, function()
  local r = PCSX.getRegisters().GPR.n
  local a = bit.band(tonumber(r.a0), 0x1FFFFF)
  local s = {}
  for i = 0, 39 do
    local c = mem[a + i]
    if c == 0 then break end
    s[#s + 1] = string.format("%02x", c)
  end
  L.log(string.format("BOX ra=%08x a0=%08x a1=%d a2=%d a3=%d %s", tonumber(r.ra) % 0x100000000,
    tonumber(r.a0) % 0x100000000, tonumber(ffi.cast("int32_t", r.a1)), tonumber(ffi.cast("int32_t", r.a2)),
    tonumber(ffi.cast("int32_t", r.a3)), table.concat(s)))
end) end

L.on_frame(function(n)
  if n == AT then
    ffi.fill(mem + LO, HI - LO, 0xA5)
    filled = true
    L.log(string.format("TRAP filled %06x-%06x", LO, HI))
  elseif filled and n % EVERY == 0 then
    local first, last, bad
    for a = LO, HI - 1 do
      if mem[a] ~= 0xA5 then first = first or a; last = a; bad = (bad or 0) + 1 end
    end
    L.log(string.format("TRAP f=%d mode=%d touched=%d first=%s last=%s", n, mem[0xC6BD0], bad or 0,
      first and string.format("%06x", first) or "-", last and string.format("%06x", last) or "-"))
    for k, v in pairs(fonts) do L.log("FONT f=" .. n .. " " .. k .. " x" .. v) end
  end
end)
