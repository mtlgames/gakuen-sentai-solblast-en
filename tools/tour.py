"""Phase-8 QA tour for Gakuen Sentai Solblast: cold-boot warps, graphics shots, stress saves,
all choices, widest story boxes, all EXE box strings, and full 100% story text coverage.

    python -X utf8 tools/tour.py                  # English tour -> work/qa/tour + work/qa/cover
    python -X utf8 tools/tour.py --jp             # JP reference -> work/qa/tour_jp
    python -X utf8 tools/tour.py menus graphics   # re-tour named group(s) only

Built on $SKILL/scripts/pool.py (capped workers, timeouts, retry, input-hash skip markers) and
$SKILL/scripts/sheet.py (1:1 menus, 2x zoomed graphics and text-box crops).
"""
import argparse
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
import build  # noqa: E402
import exetext  # noqa: E402
import extract  # noqa: E402
import vwf  # noqa: E402
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
sys.path.append(str(SCRIPTS))
from pool import run_cmd, run_pool  # noqa: E402

EMU = SCRIPTS / "emu.py"
SHEET = SCRIPTS / "sheet.py"
EN_ROM = "build/solblast_en.cue"
JP_ROM = "rom/Gakuen Sentai Solblast (Japan).cue"
TEXT_CROP = "8,166,304,68"
HEADER_CROP = "0,0,320,120"

# EXE boxes drawn through the standard text box (0x8001E65C); excludes save_title, system_title,
# save_menu, credits, battle_move_cells (shown in their real scenes) and blank (empty space).
EXE_VIEWER_BOXES = {
    "schedule_message", "schedule_help", "training", "points", "memory_card",
    "formation", "cursor_option", "battle_unit_title", "battle_unit_name",
    "battle_attack_name", "battle_move_line", "battle_help", "battle_bonus",
}


def sha1_file(p: Path) -> str:
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:16]


def load_scenes_tsv():
    out = []
    for line in (ROOT / "tools/debug/scenes.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            out.append(line.split("\t")[0])
    return out


def chunk_list(items, n):
    return [items[i:i + n] for i in range(0, len(items), n)]


def build_sheet(pngs, out_png, cols=3, div=1, zoom=None, crop=None, max_tiles=None):
    pngs = [str(p) for p in pngs if Path(p).is_file()]
    if not pngs:
        raise RuntimeError(f"no frames for {out_png}")
    out_png = Path(out_png)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-X", "utf8", str(SHEET), *pngs, "--cols", str(cols), "--out", str(out_png)]
    if crop:
        cmd += ["--crop", crop]
    if zoom:
        cmd += ["--zoom", str(zoom)]
    else:
        cmd += ["--div", str(div)]
    if max_tiles:
        cmd += ["--max", str(max_tiles)]
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"sheet.py failed for {out_png}: {r.stdout}\n{r.stderr}")


def exe_viewer_entries(jp_mode):
    """[(id, ram_hex_addr)] for every EXE string drawn in the standard text box."""
    orig_exe = (build.DISC / "tree" / exetext.NAME).read_bytes()
    docs = extract.load()
    if jp_mode:
        out = []
        for s in exetext.strings(orig_exe):
            if s.box in EXE_VIEWER_BOXES:
                out.append((s.id, f"0x{s.at + vwf.EXE_BASE:08X}"))
        return out
    addr_map = {}
    for line in (ROOT / "build/strings.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            i, a = line.split("\t")
            addr_map[i] = f"0x{a}"
    out = []
    for s in exetext.strings(orig_exe):
        if s.box in EXE_VIEWER_BOXES:
            out.append((s.id, addr_map[s.id]))
    return out


def widest_story_ids(limit=64):
    """Pick the longest/widest/scrolling story boxes spread across all story files."""
    docs = extract.load()
    scored = []
    for path, doc in sorted(docs.items()):
        if not path.startswith("story/"):
            continue
        best = None
        for e in doc["entries"]:
            if e["box"] != "story" or not e["en"]:
                continue
            wrapped = vwf.wrap(e["en"])
            rows = wrapped.count("[n]") + 1
            max_w = max(vwf.rows(wrapped))
            score = (rows, max_w, len(e["en"]))
            if best is None or score > best[0]:
                best = (score, e["id"])
        if best:
            scored.append(best)
    scored.sort(reverse=True)
    # Keep top `limit` (sorted by id for stable sheet layout)
    return sorted(i for _, i in scored[:limit])


def collect_jobs(jp_mode, rom, raw_dir, cover_dir, groups_filter):
    """Return (jobs_dict, sheets_spec) where jobs_dict maps job_name -> (cmd, out_dir, cov_group, key_extra)."""
    scenes_all = load_scenes_tsv()
    story_scenes = [s for s in scenes_all if s.startswith("story_")]
    choice_scenes = [s for s in scenes_all if s.startswith("choice_")]
    special_scenes = [s for s in scenes_all if s.startswith("bt_special_")]
    credits_scenes = [s for s in scenes_all if s.startswith("credits_")]

    def keep(grp):
        return not groups_filter or grp in groups_filter or any(grp.startswith(g) for g in groups_filter)

    jobs = {}
    sheets = []

    def add_warp(scene, cov_group, sav=None, frames=25000, job_name=None):
        jname = job_name or scene
        if jname in jobs:
            return jobs[jname][1]
        out = (cover_dir / cov_group / jname) if cover_dir else (raw_dir / cov_group / jname)
        cmd = [sys.executable, "-X", "utf8", str(EMU), rom, "--out", str(out),
               "--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", "--frames", str(frames)]
        if sav:
            cmd += ["--sav", str(sav)]
        jobs[jname] = (cmd, out, cov_group, f"{scene}|{sav}|{frames}")
        return out

    # 1. Menus (2x zoomed, 4 tiles per sheet so every small dialog & menu label is crisp)
    if keep("menus"):
        menu_scenes = [
            "title", "newgame", "title_load_empty", "sched_main",
            "sched_main_karin", "sched_system", "sched_item1", "sched_execute",
            "sched_execute_unset", "sched_quit", "quicksave_done", "sched_week_day",
            "sched_train_who", "sched_train_what", "sched_train_day", "sched_profile_karin",
            "sched_skill_learn", "sched_develop", "sched_develop_day", "save_create",
            "save_slots", "save_overwrite", "save_writing", "save_done",
            "load_slots", "load_confirm",
        ]
        for idx, part in enumerate(chunk_list(menu_scenes, 4), 1):
            dirs = [add_warp(sc, "menus") for sc in part]
            sheets.append((f"menus/m_{idx:02d}_sheet.png",
                           lambda ds=dirs: [d / "final.png" for d in ds],
                           dict(cols=2, zoom=2)))

    # 2. Graphics-text verification (EVERY row of docs/re/graphics.md in zoomed 2x cold-boot shots)
    if keep("graphics"):
        d_title = add_warp("title", "graphics")
        d_curry = add_warp("curry_bag", "graphics")
        d_sched = add_warp("sched_main", "graphics")
        d_story = add_warp("story_S_01A", "graphics")
        sheets.append(("graphics/title_curry_sheet.png",
                       lambda ds=(d_title, d_curry, d_sched, d_story): [d / "final.png" for d in ds],
                       dict(cols=2, zoom=2)))

        for idx, part in enumerate(chunk_list([f"loading_{i}" for i in range(13)], 4), 1):
            dirs = [add_warp(sc, "graphics") for sc in part]
            sheets.append((f"graphics/loading_{idx:02d}_sheet.png",
                           lambda ds=dirs: [d / "final.png" for d in ds],
                           dict(cols=2, zoom=2)))

        for idx, part in enumerate(chunk_list([f"month_{m}" for m in (5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3)], 4), 1):
            dirs = [add_warp(sc, "graphics") for sc in part]
            sheets.append((f"graphics/months_{idx:02d}_sheet.png",
                           lambda ds=dirs: [d / "final.png" for d in ds],
                           dict(cols=2, zoom=2)))

        d_guard = add_warp("bt_guard_all", "graphics")
        d_sup = add_warp("bt_support", "graphics")
        d_cmd = add_warp("bt_command", "graphics")
        d_atk = add_warp("bt_attack", "graphics")
        sheets.append(("graphics/battle_guards_icons_sheet.png",
                       lambda ds=(d_guard, d_sup, d_cmd, d_atk): [d / "final.png" for d in ds],
                       dict(cols=2, zoom=2)))

        d_ph = add_warp("bt_plate_heroes", "graphics")
        d_po = add_warp("bt_plate_orange", "graphics")
        d_pw = add_warp("bt_plate_white", "graphics")
        d_pd = add_warp("bt_plate_cap_d", "graphics")
        d_pa = add_warp("bt_plate_cap_ace", "graphics")
        d_pk = add_warp("bt_plate_karin", "graphics")
        sheets.append(("graphics/battle_plates_heroes_01_sheet.png",
                       lambda d=d_ph: [d / f"p_hero_{u}.png" for u in range(4)],
                       dict(cols=2, zoom=2)))
        sheets.append(("graphics/battle_plates_heroes_02_sheet.png",
                       lambda d0=d_ph, d1=d_po, d2=d_pw, d3=d_pd: [
                           d0 / "p_hero_4.png", d1 / "orange_unit.png", d2 / "white_unit.png", d3 / "cap_d_unit.png"],
                       dict(cols=2, zoom=2)))
        sheets.append(("graphics/battle_plates_heroes_03_sheet.png",
                       lambda d1=d_pa, d2=d_pk: [
                           d1 / "cap_ace_unit.png", d2 / "karin_unit.png", d2 / "karin_enemy.png", d1 / "cap_ace_enemy.png"],
                       dict(cols=2, zoom=2)))

        d_el = add_warp("bt_enemy_lackeyor", "graphics")
        d_em = add_warp("bt_enemy_mookor", "graphics")
        d_eh = add_warp("bt_enemy_henchor", "graphics")
        sheets.append(("graphics/battle_plates_enemies_01_sheet.png",
                       lambda d1=d_el, d2=d_em: [
                           d1 / "lackeyor_e0.png", d1 / "lackeyor_e2.png", d2 / "mookor_e0.png", d2 / "mookor_e2.png"],
                       dict(cols=2, zoom=2)))
        sheets.append(("graphics/battle_plates_enemies_02_sheet.png",
                       lambda d1=d_eh, d2=d_pk, d3=d_pd: [
                           d1 / "henchor_e0.png", d1 / "henchor_e2.png", d2 / "karin_enemy.png", d3 / "cap_d_enemy.png"],
                       dict(cols=2, zoom=2)))

    # 3. Battle menus, flow & all special move lists (2x zoomed, 4 tiles per sheet)
    if keep("battle"):
        bt_all = [
            "bt_formation_ok", "bt_units", "bt_command", "bt_move",
            "bt_status", "bt_cursor_type", "bt_support", "bt_support_act",
            "bt_attack", "bt_attack_normal", "bt_attack_weapon", "bt_special_who",
            "bt_special_act", "bt_combo_ready", "bt_combo_menu", "bt_combo_act",
            "bt_enemy_turn", "bt_enemy_attack", "bt_win", "bt_revive", "bt_gameover",
        ]
        for idx, part in enumerate(chunk_list(bt_all, 4), 1):
            dirs = [add_warp(sc, "battle") for sc in part]
            sheets.append((f"battle/b_{idx:02d}_sheet.png",
                           lambda ds=dirs: [d / "final.png" for d in ds],
                           dict(cols=2, zoom=2)))
        for idx, part in enumerate(chunk_list(special_scenes, 4), 1):
            dirs = [add_warp(sc, "battle") for sc in part]
            sheets.append((f"battle/sp_{idx:02d}_sheet.png",
                           lambda ds=dirs: [d / "final.png" for d in ds],
                           dict(cols=2, zoom=2)))
        # Solo hero special lists (front + back row for Orange, White, Cap D, Cap Ace, Karin)
        solo_tags = [("bt_plate_orange", "orange"), ("bt_plate_white", "white"),
                     ("bt_plate_cap_d", "cap_d"), ("bt_plate_cap_ace", "cap_ace"), ("bt_plate_karin", "karin")]
        sdirs = [(add_warp(sc, "battle"), tag) for sc, tag in solo_tags]
        solo_refs = [(d, f"{t}_sp_f.png") for d, t in sdirs] + [(d, f"{t}_sp_b.png") for d, t in sdirs]
        for idx, part in enumerate(chunk_list(solo_refs, 4), 1):
            sheets.append((f"battle/sp_solo_{idx:02d}_sheet.png",
                           lambda ps=part: [d / f for d, f in ps],
                           dict(cols=2, zoom=2)))

    # 4. Credits (all 5 pages scrolling + ending cards, 2x zoomed, 4 tiles per sheet)
    if keep("credits"):
        d_cr = add_warp("credits_roll", "credits", frames=25000)
        for idx in range(6):
            sheets.append((f"credits/roll_{idx + 1:02d}_sheet.png",
                           lambda d=d_cr, k=idx: sorted(d.glob("cred_*.png"))[k * 4:(k + 1) * 4],
                           dict(cols=2, zoom=2)))
        cdirs = [add_warp(sc, "credits", frames=25000) for sc in credits_scenes[:4]]
        sheets.append(("credits/endings_sheet.png",
                       lambda ds=cdirs: [d / "final.png" for d in ds],
                       dict(cols=2, zoom=2)))

    # 5. Stress saves (cold-boot --sav menu walk at 2x zoom + zoomed headers)
    if keep("stress"):
        cases = ["stress_max", "karin_january", "late_march", "low_stats"]
        smap = {}
        for c in cases:
            sav = f"work/saves/{c}.mcd"
            d = add_warp("stress_menu", "stress", sav=sav, frames=25000, job_name=f"stress_{c}")
            smap[c] = d
            # Key representative screens per stress save: title load, load confirm, sched main, system,
            # save slots, train who, char 0 (999/001), skill list, develop (+ char 5 Karin if present)
            key_shots = ["s01_title_load.png", "s02_load_confirm.png", "s03_sched_main.png", "s04_system.png",
                         "s05_save_slots.png", "s06_train_who.png", "s07_char_0.png", "s08_skill_list.png"]
            if c != "low_stats":
                key_shots += ["s07_char_5.png", "s09_develop.png"]
            else:
                key_shots += ["s07_char_4.png", "s09_develop.png"]
            for idx, part in enumerate(chunk_list(key_shots, 4), 1):
                sheets.append((f"stress/{c}_{idx:02d}_sheet.png",
                               lambda dd=d, ps=part: [dd / f for f in ps],
                               dict(cols=2, zoom=2)))
        sheets.append(("stress/headers_zoom_sheet.png",
                       lambda m=smap: [
                           m["stress_max"] / "s01_title_load.png", m["stress_max"] / "s03_sched_main.png",
                           m["stress_max"] / "s07_char_0.png", m["stress_max"] / "s07_char_5.png",
                           m["low_stats"] / "s03_sched_main.png", m["low_stats"] / "s07_char_0.png",
                       ],
                       dict(cols=2, zoom=2, crop=HEADER_CROP)))

    # 6. All 84 story file openings (text-box crops at 2x)
    for idx, part in enumerate(chunk_list(story_scenes, 12), 1):
        grp = f"story_{idx:02d}"
        if keep("story") or keep(grp):
            dirs = [add_warp(sc, grp) for sc in part]
            sheets.append((f"{grp}/sheet.png",
                           lambda ds=dirs: [d / "final.png" for d in ds],
                           dict(cols=2, zoom=2, crop=TEXT_CROP)))

    # 7. All 142 choice boxes (text-box crops at 2x)
    for idx, part in enumerate(chunk_list(choice_scenes, 12), 1):
        grp = f"choices_{idx:02d}"
        if keep("choices") or keep(grp):
            dirs = [add_warp(sc, grp) for sc in part]
            sheets.append((f"{grp}/sheet.png",
                           lambda ds=dirs: [d / "final.png" for d in ds],
                           dict(cols=2, zoom=2, crop=TEXT_CROP)))

    # 8. Widest/longest scrolling story boxes via viewer.lua (2x text-box crops)
    w_ids = widest_story_ids(64)
    for idx, part in enumerate(chunk_list(w_ids, 16), 1):
        grp = f"widest_{idx:02d}"
        if keep("widest") or keep(grp):
            out = (cover_dir / grp / grp) if cover_dir else (raw_dir / grp / grp)
            cmd = [sys.executable, "-X", "utf8", str(EMU), rom, "--out", str(out),
                   "--script", "tools/debug/viewer.lua", "--var", f"TEXT='{','.join(part)}'",
                   "--var", "SPEED=255", "--frames", "60000"]
            jobs[grp] = (cmd, out, grp, ",".join(part))
            sheets.append((f"{grp}/sheet.png",
                           lambda dd=out, ids=part: [dd / f"{i.replace(':', '_')}_end.png" for i in ids],
                           dict(cols=2, zoom=2, crop=TEXT_CROP)))

    # 9. All EXE standard-box strings via viewer.lua (2x text-box crops, EN|JP paired 1-to-1)
    exe_list = exe_viewer_entries(jp_mode)
    for idx, part in enumerate(chunk_list(exe_list, 16), 1):
        grp = f"exe_{idx:02d}"
        if keep("exe") or keep(grp):
            out = (cover_dir / grp / grp) if cover_dir else (raw_dir / grp / grp)
            addrs = [a for _, a in part]
            cmd = [sys.executable, "-X", "utf8", str(EMU), rom, "--out", str(out),
                   "--script", "tools/debug/viewer.lua", "--var", f"TEXT='{','.join(addrs)}'",
                   "--var", "SPEED=255", "--frames", "60000"]
            jobs[grp] = (cmd, out, grp, ",".join(addrs))
            sheets.append((f"{grp}/sheet.png",
                           lambda dd=out, addrs_=addrs: [dd / f"{a}_end.png" for a in addrs_],
                           dict(cols=2, zoom=2, crop=TEXT_CROP)))

    # 10. Full 100% story text coverage sweep (English cover only, SPEED=255, NOSHOTS=1, 8 parallel blocks)
    if cover_dir and keep("cover_story"):
        sfiles = sorted({d["file"].split("/")[-1].replace(".DAT", "") for p, d in extract.load().items() if p.startswith("story/")})
        for b in range(8):
            chunk = sfiles[b::8]
            jname = f"cover_story_{b}"
            out = cover_dir / "cover_story_all" / jname
            text_arg = ",".join(f"{f}:all" for f in chunk)
            cmd = [sys.executable, "-X", "utf8", str(EMU), rom, "--out", str(out),
                   "--script", "tools/debug/viewer.lua", "--var", f"TEXT='{text_arg}'",
                   "--var", "SPEED=255", "--var", "NOSHOTS=1", "--frames", "120000"]
            jobs[jname] = (cmd, out, "cover_story_all", text_arg)

    return jobs, sheets


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("groups", nargs="*", help="optional group names to tour (menus, graphics, battle, credits, stress, story, choices, widest, exe, cover_story)")
    ap.add_argument("--rom", help="disc image (.cue); defaults to build/solblast_en.cue (or original with --jp)")
    ap.add_argument("--out", type=Path, help="sheet output dir (default work/qa/tour, or work/qa/tour_jp with --jp)")
    ap.add_argument("--cover", type=Path, help="coverage log dir (default work/qa/cover; disabled with --jp)")
    ap.add_argument("--jp", action="store_true", help="run JP reference tour into work/qa/tour_jp")
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--force", action="store_true", help="ignore skip markers and re-run every job")
    a = ap.parse_args()

    rom = a.rom or (JP_ROM if a.jp else EN_ROM)
    out_dir = a.out or (ROOT / ("work/qa/tour_jp" if a.jp else "work/qa/tour"))
    cover_dir = None if a.jp else (a.cover or (ROOT / "work/qa/cover"))
    raw_dir = out_dir / "_raw"

    # Make sure stress saves exist (generated from English save_done if missing)
    saves = [ROOT / f"work/saves/{c}.mcd" for c in ("stress_max", "karin_january", "late_march", "low_stats")]
    if not all(s.is_file() for s in saves):
        base = ROOT / "work/qa/basecard/memcard1.mcd"
        if not base.is_file():
            subprocess.run([sys.executable, "-X", "utf8", str(EMU), rom, "--out", str(base.parent),
                            "--script", "tools/debug/warp.lua", "--var", "SCENE='save_done'", "--frames", "12000"],
                           cwd=ROOT, check=True)
        subprocess.run([sys.executable, "-X", "utf8", "tools/debug/save.py", "cases", str(base), "work/saves"],
                       cwd=ROOT, check=True)

    # Hash the actual disc .bin + scripts so markers invalidate on any rebuild or warp change
    rom_bin = (ROOT / rom).with_suffix(".bin")
    rom_tag = sha1_file(rom_bin) if rom_bin.is_file() else sha1_file(ROOT / rom)
    code_tag = hashlib.sha1(
        (ROOT / "tools/debug/warp.lua").read_bytes()
        + (ROOT / "tools/debug/viewer.lua").read_bytes()
        + (ROOT / "tools/debug/sol.lua").read_bytes()
    ).hexdigest()[:12]

    if cover_dir:
        cover_dir.mkdir(parents=True, exist_ok=True)
        if (ROOT / "build/strings.tsv").is_file():
            shutil.copyfile(ROOT / "build/strings.tsv", cover_dir / "strings.tsv")

    jobs, sheets = collect_jobs(a.jp, rom, raw_dir, cover_dir, set(a.groups))
    print(f"tour ({'JP' if a.jp else 'EN'}, {rom}): {len(jobs)} emulator jobs -> {len(sheets)} sheets", flush=True)

    def run_one(name):
        cmd, job_out, _, _ = jobs[name]
        job_out.mkdir(parents=True, exist_ok=True)
        rc = run_cmd(cmd, job_out / "pool.log", 180)
        if rc != 0:
            return rc
        log = (job_out / "log.txt").read_text(encoding="utf-8", errors="replace") if (job_out / "log.txt").is_file() else ""
        return 0 if ("REACHED" in log or "VIEWED" in log) else 2

    def key_of(name):
        if a.force:
            return ""
        return f"{rom_tag}:{code_tag}:{jobs[name][3]}"

    def marker_of(name):
        return None if a.force else str(jobs[name][1] / ".done")

    res = run_pool(list(jobs), run_one, workers=a.jobs, key=key_of, marker=marker_of)
    failed = {k: v for k, v in res.items() if v not in ("ok", "skipped")}
    if failed:
        print(f"FAILED {len(failed)} jobs: {list(failed.items())[:20]}", flush=True)
        return 1

    built = 0
    for rel, get_pngs, kw in sheets:
        pngs = get_pngs()
        if not pngs:
            print(f"WARNING: no frames for {rel}", flush=True)
            continue
        build_sheet(pngs, out_dir / rel, **kw)
        built += 1
    print(f"tour done: {built} sheets -> {out_dir.relative_to(ROOT).as_posix()}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
