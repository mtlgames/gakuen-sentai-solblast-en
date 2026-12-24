-- Load story files one after the other and save what the game's own compiler leaves in RAM (64 KB from 0x8015CA78).
--   emu.py DISC.cue --out DIR --script tools/debug/dump_compiled.lua --var "FILES='S_01A,S_01B'" --var "TO='work/re/compiled'"
-- One <TO>/<file>.bin each, "DUMPED <count>" in log.txt at the end. Used by tools/debug/check_compile.py.
local S = dofile(ROOT .. "tools/debug/sol.lua")
local mem = PCSX.getMemPtr()

local function dump(name)
  local t = {}
  for i = 0, 0xFFFF do t[#t + 1] = string.char(mem[0x15CA78 + i]) end
  local f = assert(io.open(ROOT .. TO .. "/" .. name .. ".bin", "wb"))
  f:write(table.concat(t)); f:close()
end

local started
L.on_frame(function()
  if not started then
    started = true
    S.run(function()
      S.title(); S.party(true); S.date(6, 7, 0)
      local n = 0
      for name in FILES:gmatch("[^,]+") do
        S.story(S.file_no(name))
        dump(name)
        S.freeze()
        n = n + 1
      end
      L.log("DUMPED " .. n)
      L.stop()
    end)
  end
  S.step()
end)
