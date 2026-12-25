"""Build, gate and package one release (the skill's references/pipeline.md §Release). Never publishes.

    python -X utf8 tools/release.py --version 1.0 [--force] [--skip-tour]

Stops at the first failure: build, tests, smoke, jp_left, qa_gate on every work/qa/**/manifest.tsv (plus zero scope),
textcover, boxes, docs/polish.md all ticked, README.md filled in, debug off, Track 1 slice + Track-1/original-CUE boot,
xdelta3 patch, re-apply to the clean original, patchaudit (no original data in the patch), zip (patch + README).
Copied from the skill's assets/release.py and configured for Gakuen Sentai Solblast (PS1 multi-track: Track 1 patch).
"""
import argparse, filecmp, glob, hashlib, os, re, shutil, subprocess, sys, tempfile, zipfile, zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = [sys.executable, "-X", "utf8"]

# ---- CONFIG: this game's files and commands (paths from the repo root) ----
GAME = "Gakuen_Sentai_Solblast_EN"
ORIGINAL = "rom/Gakuen Sentai Solblast (Japan) (Track 1).bin"
FULL_BUILT = "build/solblast_en.bin"       # full 7-track disc built by tools/build.py (booted by smoke & qa_gate)
BUILT = "build/solblast_en_track1.bin"     # Track 1 sliced from FULL_BUILT in finalize (tracks 2-7 are identical to dump)
ZIP_README = "docs/release-README.md"      # written into the zip as README.md with {VERSION}, {BASE}, {PATCHED} filled in
XDELTA = "xdelta3"
MAX_CARRY_MB = 16
STEPS = {
    "build": PY + ["tools/build.py"],
    "tests": PY + ["tools/check.py"],
    "smoke": PY + ["{scripts}/emu.py", "build/solblast_en.cue", "--out", "work/qa/release-smoke",
                   "--route", "tools/routes/boot.txt", "--smoke"],
    "jp_left": PY + ["tools/check_jp_left.py"],
    "textcover": PY + ["{scripts}/textcover.py", "work/qa/cover", "build/strings.tsv", "--waive", "docs/text_unshown.tsv"],
    "boxes": PY + ["tools/check_boxes.py"],
    "debug_off": PY + ["tools/release.py", "--check-debug-off"],
    "finalize": PY + ["tools/release.py", "--slice-track1"],
}
# ---- end of CONFIG ----


def images():
    """[(original, built)]: Track 1 pair for Gakuen Sentai Solblast."""
    orig, built = ([x] if isinstance(x, str) else list(x) for x in (ORIGINAL, BUILT))
    if len(orig) != len(built) or any(Path(p).suffix.lower() == ".cue" for p in orig + built):
        sys.exit("CONFIG: ORIGINAL and BUILT need one image per disc, in the same order (the .bin, never the .cue)")
    return list(zip(orig, built))


def sums(path):
    """(size, CRC32, SHA-1) read in chunks: disc images are hundreds of MB."""
    crc, sha = 0, hashlib.sha1()
    with open(ROOT / path, "rb") as f:
        while chunk := f.read(1 << 24):
            crc, _ = zlib.crc32(chunk, crc), sha.update(chunk)
    return (ROOT / path).stat().st_size, f"{crc:08X}", sha.hexdigest()


def run(name, scripts):
    cmd = STEPS[name]
    if cmd is None:
        return f"STEPS[{name!r}] is not filled in: set its command, or [] if this game has none"
    if not cmd:
        print(f"-- {name}: none for this game")
        return None
    r = subprocess.run([str(c).replace("{scripts}", scripts) for c in cmd], cwd=ROOT)
    return r.returncode and f"exit {r.returncode}"


def check_debug_off():
    """Confirm no debug tool, warp, cheat, or marker strings are compiled into the built disc."""
    sys.path.append(str(ROOT / "tools"))
    import build, exetext, vwf  # noqa: E402
    built_exe = (build.DISC / "patched/solblast_en" / exetext.NAME).read_bytes()
    expected = build.edits()[exetext.NAME]
    if built_exe != expected:
        sys.exit("patched SLPS_018.52 does not match clean build.edits()")
    if b"The quick brown fox" in built_exe:
        sys.exit("marker build text found in SLPS_018.52")
    # Also confirm no debug/cheat Lua scripts were packed onto the disc
    for p in (build.DISC / "patched/solblast_en").rglob("*.lua"):
        sys.exit(f"debug lua found in patched disc tree: {p}")
    print(f"debug_off ok: SLPS_018.52 ({len(built_exe):,} bytes) matches clean build.edits(), debug tool is Lua-only")


def slice_track1():
    """Extract Track 1 from FULL_BUILT into BUILT, assert Tracks 2-7 tail equals the dump byte-for-byte,
    and smoke-boot a temporary .cue pairing BUILT (Track 1) + original Tracks 2-7."""
    sys.path.append(str(ROOT / "tools"))
    import build  # noqa: E402
    from skill import SCRIPTS  # noqa: E402

    tracks = build.tracks()
    audio_tracks = tracks[1:]
    audio_len = sum(t.stat().st_size for t in audio_tracks)
    full = ROOT / FULL_BUILT
    full_len = full.stat().st_size
    t1_len = full_len - audio_len
    if t1_len <= 0 or t1_len % build.SECTOR != 0:
        sys.exit(f"invalid Track 1 size {t1_len} from {full_len} - {audio_len}")

    out = ROOT / BUILT
    with open(full, "rb") as src, open(out, "wb") as dst:
        rem = t1_len
        while rem > 0:
            chunk = src.read(min(rem, 1 << 24))
            if not chunk:
                sys.exit("unexpected EOF reading Track 1")
            dst.write(chunk)
            rem -= len(chunk)
        # Verify the remainder matches original audio tracks 2-7 byte for byte
        for t in audio_tracks:
            with open(t, "rb") as af:
                while orig_chunk := af.read(1 << 24):
                    got = src.read(len(orig_chunk))
                    if got != orig_chunk:
                        sys.exit(f"audio track {t.name} differs from original in {FULL_BUILT}")
        if src.read(1):
            sys.exit("extra trailing bytes past Track 7")

    # Smoke-boot Track 1 + original Tracks 2-7 via an original-style multi-file .cue (what players actually use!)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        cue_lines = [f'FILE "{out.resolve()}" BINARY\n', "  TRACK 01 MODE2/2352\n", "    INDEX 01 00:00:00\n"]
        for idx, t in enumerate(audio_tracks, 2):
            cue_lines += [
                f'FILE "{t.resolve()}" BINARY\n',
                f"  TRACK {idx:02d} AUDIO\n",
                "    INDEX 00 00:00:00\n",
                "    INDEX 01 00:02:00\n",
            ]
        test_cue = tmp_dir / "track1_verify.cue"
        test_cue.write_text("".join(cue_lines), encoding="utf-8", newline="\n")
        r = subprocess.run(
            PY + [f"{SCRIPTS}/emu.py", str(test_cue), "--out", str(ROOT / "work/qa/release-track1-smoke"),
                  "--route", "tools/routes/boot.txt", "--smoke"],
            cwd=ROOT,
        )
        if r.returncode != 0:
            sys.exit(f"Track 1 + original Tracks 2-7 multi-file .cue smoke test failed (exit {r.returncode})")
    print(f"finalize ok: {BUILT} ({t1_len:,} bytes), audio tracks 2-7 byte-identical, multi-file .cue smoke ok")


def tour(scripts):
    mans = sorted(glob.glob(str(ROOT / "work/qa/**/manifest.tsv"), recursive=True))  # manifest.tsv.retired is skipped
    if not mans:
        return "no work/qa/**/manifest.tsv: run the visual tour and story pass first"
    story = ROOT / "work/qa/story/manifest.tsv"
    if story.exists() and (ROOT / "tools/batches.py").exists():
        for cmd in (PY + ["tools/batches.py", "chapters"],
                    PY + [f"{scripts}/qa_gate.py", "init", str(story), "work/qa/story/chapters", "--glob", "*.txt"]):
            if subprocess.run(cmd, cwd=ROOT).returncode:
                return f"regenerating the story pass parts failed: {' '.join(map(str, cmd[3:5]))}"
    ok = {p for _, b in images() for p in ((ROOT / b).resolve(), (ROOT / b).resolve().with_suffix(".cue"))}
    ok |= {(ROOT / FULL_BUILT).resolve(), (ROOT / FULL_BUILT).resolve().with_suffix(".cue")}
    for m in mans:
        rec = Path(m + ".build")
        named = rec.exists() and (Path(m).parent / rec.read_text(encoding="utf-8").rstrip("\n").split("\t", 1)[-1]).resolve()
        if named and named not in ok:
            return f"{os.path.relpath(rec, ROOT)} names {named.name}, not {FULL_BUILT}: re-run qa_gate.py init --build <BUILT>"
        if subprocess.run(PY + [f"{scripts}/qa_gate.py", "check", m, str(Path(m).parent / "verdicts")], cwd=ROOT).returncode:
            return f"qa_gate.py check fails on {os.path.relpath(m, ROOT)}"
        if rec.exists():
            sc = subprocess.run(PY + [f"{scripts}/qa_gate.py", "scope", m],
                                cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            if sc.returncode != 0 or sc.stdout.strip():
                return f"qa_gate.py scope non-empty on {os.path.relpath(m, ROOT)}: {sc.stdout.strip() or sc.stderr.strip()}"
            print(sc.stderr.strip() or "0 scenes to re-tour")


def polish(_):
    p = ROOT / "docs/polish.md"
    left = re.findall(r"(?m)^\s*[-*]\s*\[ \].*$", p.read_text(encoding="utf-8")) if p.exists() else []
    return left and f"{len(left)} unticked in docs/polish.md, first: {left[0].strip()}"


def readme(scripts):
    sys.path.insert(0, os.path.join(scripts, "hooks"))
    from guard_bash import PLACEHOLDER
    for name in {"README.md", ZIP_README}:
        if not (ROOT / name).exists():
            return f"no {name}"
        left = sorted(set(PLACEHOLDER.findall((ROOT / name).read_text(encoding="utf-8"))))
        if left:
            return f"{name} still has template placeholders: {' '.join(f'<{x}>' for x in left[:8])}"


def patch_kind(orig, built):
    orig, built = ROOT / orig, ROOT / built
    big = max(orig.stat().st_size, built.stat().st_size) > 16 << 20
    return "xdelta" if orig.suffix.lower() in (".iso", ".bin", ".img", ".cso", ".nds") or big else "bps"


def xdelta():
    local = [ROOT / XDELTA] + sorted((ROOT / "tools/xdelta3").glob("xdelta3*"))
    exe = next((str(p) for p in local if p.is_file()), None) or shutil.which(XDELTA)
    if not exe:
        sys.exit(f"release stopped at patch: no {XDELTA}: run fetch_emu.py xdelta3, or set XDELTA")
    return exe


def make_patch(scripts, orig, built, out):
    pins = (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines() if (ROOT / "rom.sha1").exists() else []
    want = {l.split()[0].lower() for l in pins if l.strip() and not l.startswith("#")}
    if want and sums(orig)[2] not in want:
        return f"{orig} is not a dump rom.sha1 pins"
    kind, orig, built = patch_kind(orig, built), ROOT / orig, ROOT / built
    if kind == "bps":
        cmd = PY + [f"{scripts}/bps.py", "make", str(orig), str(built), str(out)]
    else:
        cmd = [xdelta(), "-f", "-e", "-9", "-B", str(max(orig.stat().st_size, 1 << 20)), "-C", "8,1,4,65536,8192,1024,1024",
               "-s", str(orig), str(built), str(out)]
    return subprocess.run(cmd, cwd=ROOT).returncode and "patch tool failed"


def reapply(scripts, orig, built, patch):
    with tempfile.TemporaryDirectory() as tmp:
        clean, out = Path(tmp, "clean" + Path(orig).suffix), Path(tmp, "out")
        shutil.copy(ROOT / orig, clean)
        if patch.suffix == ".bps":
            cmd = PY + [f"{scripts}/bps.py", "apply", str(clean), str(patch), str(out)]
        else:
            cmd = [xdelta(), "-f", "-d", "-B", str(max(clean.stat().st_size, 1 << 20)), "-s", str(clean), str(patch), str(out)]
        if subprocess.run(cmd, cwd=ROOT).returncode:
            return "applying the patch failed"
        if not filecmp.cmp(out, ROOT / built, shallow=False):
            return "the patch applied to a clean original does not reproduce the build"


def audit(scripts, orig, built, patch):
    cmd = PY + [f"{scripts}/patchaudit.py", str(ROOT / orig), str(patch), "--built", str(ROOT / built),
                "--max-carry", str(MAX_CARRY_MB)] + (["--xdelta", xdelta()] if patch.suffix == ".xdelta" else [])
    return subprocess.run(cmd, cwd=ROOT).returncode and "the patch carries original data (patchaudit.py above)"


def make_zip(patches, zpath, version):
    def ids(i):
        many = len(images()) > 1
        return "\n".join((f"{Path(p[i]).name}: " if many else "") + "{:,} bytes, CRC32 {}, SHA-1 {}".format(*sums(p[i]))
                         for p in images())
    text = (ROOT / ZIP_README).read_text(encoding="utf-8")
    text = text.replace("{VERSION}", version).replace("{BASE}", ids(0)).replace("{PATCHED}", ids(1))
    if left := sorted(set(re.findall(r"\{[A-Z][A-Z0-9_]*\}|@[A-Z][A-Z0-9_]*@", text))):
        sys.exit(f"release stopped at zip: {ZIP_README} has {' '.join(left)}; only {{VERSION}} {{BASE}} {{PATCHED}} are filled")
    mode = zipfile.ZIP_STORED if patches[0].suffix == ".xdelta" else zipfile.ZIP_DEFLATED
    with zipfile.ZipFile(zpath, "w", mode) as z:
        for patch in patches:
            z.write(patch, patch.name)
        z.writestr("README.md", text)
    print(f"{zpath.relative_to(ROOT).as_posix()}: {' + '.join(p.name for p in patches)} + README.md")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", help="X.Y, used in the file names")
    ap.add_argument("--force", action="store_true", help="overwrite this version's existing release files")
    ap.add_argument("--skip-tour", action="store_true", help="skip the qa_gate check, for iteration only: not a release")
    ap.add_argument("--check-debug-off", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--slice-track1", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.check_debug_off:
        check_debug_off()
        return
    if a.slice_track1:
        slice_track1()
        return
    if not a.version:
        ap.error("--version is required")
    out_dir = ROOT / "release"
    stem = f"{GAME}_v{a.version}"
    existing = [p for x in ("bps", "xdelta", "zip") for p in out_dir.glob(f"{stem}*.{x}")]
    if existing and not a.force:
        sys.exit(f"{', '.join(p.name for p in existing)} already exist: pick a new --version, or --force to overwrite")
    sys.path.insert(0, str(ROOT / "tools"))
    from skill import SCRIPTS
    scripts = SCRIPTS.replace("\\", "/")

    chain = [(n, lambda s, n=n: run(n, s)) for n in ("build", "tests", "smoke", "jp_left")]
    chain += [("qa_gate", tour)] if not a.skip_tour else []
    chain += [(n, lambda s, n=n: run(n, s)) for n in ("textcover", "boxes")]
    chain += [("polish", polish), ("readme", readme), ("debug_off", lambda s: run("debug_off", s)),
              ("finalize", lambda s: run("finalize", s))]
    for name, step in chain:
        print(f"== {name}", flush=True)
        err = step(scripts)
        if err:
            sys.exit(f"release stopped at {name}: {err}")

    out_dir.mkdir(exist_ok=True)
    pairs, patches = images(), []
    for n, (orig, built) in enumerate(pairs, 1):
        patch = out_dir / f"{stem}{f'_Disc{n}' if len(pairs) > 1 else ''}.{patch_kind(orig, built)}"
        for name, step in [("patch", lambda: make_patch(scripts, orig, built, patch)),
                           ("re-apply", lambda: reapply(scripts, orig, built, patch)),
                           ("audit", lambda: audit(scripts, orig, built, patch))]:
            print(f"== {name} {built}", flush=True)
            err = step()
            if err:
                sys.exit(f"release stopped at {name}: {err}")
        patches.append(patch)
    make_zip(patches, out_dir / f"{stem}.zip", a.version)
    if a.skip_tour:
        print("--skip-tour: the QA gate did not run, so this is not a release to ship")


if __name__ == "__main__":
    main()
