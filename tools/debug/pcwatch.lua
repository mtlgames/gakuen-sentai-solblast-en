-- Add beside warp.lua: logs the story interpreter's offset, the bytes there and its wait flags whenever they change.
--   emu.py DISC --script tools/debug/warp.lua --script tools/debug/pcwatch.lua --var "SCENE='battle_S_14B_1'" ...
local W = dofile(ROOT .. "tools/debug/sol.lua")
local FLAGS = { freeze = 0x800C6878, box = 0x800C6818, key = 0x800C686A, choice = 0x800C686C, wait = 0x800C686E,
                voice = 0x800C6870, voice2 = 0x800C6872, skip = 0x800C6874 }
local prev
L.on_frame(function(n)
  if W.r16(W.MODE) ~= 1 or W.r16(W.STORY) ~= 3 then return end
  local pc, base = W.r32(W.PC), W.r32(W.CODE)
  local s = { string.format("pc=%d:", pc) }
  for i = 0, 11 do s[#s + 1] = string.format("%02x", W.u8(base + pc + i)) end
  for k, a in pairs(FLAGS) do if W.r16(a) ~= 0 then s[#s + 1] = k .. "=" .. W.r16(a) end end
  local t = table.concat(s, " ")
  if t ~= prev then L.log("PC f" .. n .. " " .. t); prev = t end
end)
