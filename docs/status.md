# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon (phase 0, setup, passed 2026-12-25). No build yet.
- **Done:** tools fetched, emulator selfcheck ok on the original disc, disc unpacked to `work/disc/`, boot route to the
  first dialogue box, first look at the formats (`docs/re/disc.md`).
- **Next:** phase 1. Confirm the script commands and the text renderer in the EXE, list the Japanese in
  `SLPS_018.52`, survey every TIM for drawn Japanese (`docs/re/graphics.md`), find free space. A standard web search
  for an earlier patch found nothing (2026-12-25); look once more at romhacking.net and GameFAQs.
- **Open bugs:** none.
- **Waiting on the user:**
  - Not blocking: keyboard input in the emulator's own window was not tried by hand (unattended run); scripted input
    works. To test: open `tools/pcsx/pcsx-redux.exe`, load the .cue and press Enter (Start) at the title.
