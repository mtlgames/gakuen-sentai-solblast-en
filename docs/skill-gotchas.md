# Gotchas for the skill (one line each: reference file, then the fact)

- `emulator-qa.md` §PCSX-Redux: a RAM trap filled at frame 300 of a cold boot is overwritten by the BIOS shell and looks like the game using that RAM; fill after ~frame 1000.
- `platform-ps1.md`: a RAM trap check from `L.on_frame` needs no `--debugger` (16,000 frames in 15 s); keep it apart from exec hooks.
- `platform-ps1.md` §Decompiling: Ghidra 12.2 needs JDK 25 (21 is refused), and `analyzeHeadless` rejects a project path that starts with `.`: give it an absolute one. A raw EXE image works with `-loader BinaryLoader -loader-baseAddr` plus a list of function starts.
- `emulator-qa.md` §Debug tool: a warp that skips a screen can skip the loading that screen does (here the text box frame came from the schedule); compare a warped shot with the same scene reached through New Game.
- `emulator-qa.md` §Debug tool: a warp script cannot define a global `KEYS`: `pcsx_lib.lua` uses that name (`--var KEYS=..` breaks `L.press`).
- `emulator-qa.md` §Debug tool: a single-threaded interpreter that writes its program counter back at the end of a blocking command undoes a RAM write to it; freeze it first and wait for the flag the frozen interpreter sets.
- `emulator-qa.md` §Debug tool: `--sav-cases` runs `warp.lua` without `SCENE` on top of the route: the script must then only check the flag, not skip the title.
- `platform-ps1.md`: mkpsxiso takes `source="path"` on a `<file>` (relative to the XML): patched files need no copy of the tree and the unpacked disc stays pristine.
- `platform-ps1.md`: pad the EXE by 64 sectors, pack, and run the scene warps on that disc: it shows early whether the game holds hardcoded sector numbers.
- `graphics.md` §Survey: an 8-pixel strip at the edge of an effect sheet that looks like a cut-off leftover can be a complete small-font label; look for it in game before calling it unused.
- `platform-ps1.md` §EXE: `equ` names in armips are case-insensitive: a label `upload` next to `UPLOAD equ 0x20` becomes a number ("Parse error '0x20'").
- `platform-ps1.md` §EXE: a payload for free RAM needs no extra file: append it to the EXE (it loads over BSS), point the entry at a stub that copies it up, flushes the cache (A0:44) and jumps to the old entry.
- `platform-ps1.md` §Text: a game with 2-byte codes and unused lead bytes takes a pair of letters per code: English keeps the Japanese byte size and typewriter speed, and fixed buffers hold.
- `pipeline.md` §Width gate: a yes/no cursor on a row fixed in code relied on the Japanese question wrapping by itself; count wrapped rows, not stored breaks, before trusting the row.
- `emulator-qa.md`: `emu.py` always starts PCSX with `-fastboot`, so the console's memory card screen (save titles) can't be reached; without it and without a game disc the shell stays blue. Check the titles in the .mcd.
- `emulator-qa.md`: unicorn under pytest on Windows prints "access violation" traces for page faults it handles itself: `faulthandler.disable()`.
- `emulator-qa.md`: from Git Bash, `mapfile` or `$(...)` on Python output keeps `\r`; pipe it through `tr -d '\r'` before using it as arguments.
