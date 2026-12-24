# Gotchas for the skill (one line each: reference file, then the fact)

- `emulator-qa.md` §PCSX-Redux: a RAM trap filled at frame 300 of a cold boot is overwritten by the BIOS shell and looks like the game using that RAM; fill after ~frame 1000.
- `platform-ps1.md`: a RAM trap check from `L.on_frame` needs no `--debugger` (16,000 frames in 15 s); keep it apart from exec hooks.
