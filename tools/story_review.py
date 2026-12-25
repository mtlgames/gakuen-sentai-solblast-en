"""Story pass through the review agent: one read-only review per chapter without a current verdict.

    python -X utf8 tools/story_review.py AGENT [CHAPTER ..] [--jobs 4] [--out work/qa/story/reports]

AGENT as in docs/decisions.md D8 (agent:model:effort); CHAPTER: number prefixes such as 01 10 (default: every chapter that
`qa_gate.py todo` would list). Run `batches.py chapters` and `qa_gate.py init` first. The reviewer can't open files, so the
brief, voices, glossary, synopsis sections and the whole chapter go into the prompt. A report counts only when its
Assessment names the chapter's entry count; then `qa_gate.py verdict` writes the verdict (never edit one by hand).
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skill import SKILL

ROOT = Path(__file__).resolve().parents[1]
STORY = ROOT / "work/qa/story"
SCRIPTS = Path(SKILL) / "scripts"

TASK = """You are the story reviewer described in the brief below. Everything you need is in this message: open no files, run nothing.
Read the whole chapter at the end, then answer with the report only, in exactly this form (write "none" under an empty heading):

### Critical
- id - problem - suggested: full English line, codes included
### Important
- ...
### Minor
- ...
### Assessment
ok - {count} entries read; one sentence why        (or: issue - {count} entries read; one sentence why)

"ok" means no Critical and no Important finding. Keep the line format [codes] and speaker names as they are in the chapter.
Codes: [S4] and the like set the text speed, [W20] waits, [n] is a line break (the English is wrapped by the engine, so a
missing [n] is no finding). Lines starting with // are the developers' comments, not text.
"""


def prompt(chapter):
    text = chapter.read_text(encoding="utf-8")
    count = re.search(r"## END - (\d+) entries", text)[1]
    scenes = set(re.findall(r"^>> (S_\w+):", text, re.M))
    synopsis = (ROOT / "docs/synopsis.md").read_text(encoding="utf-8")
    parts = [p for p in re.split(r"(?m)^(?=##+ )", synopsis) if (m := re.match(r"### (S_\w+)", p)) and m[1] in scenes]
    read = lambda name: (ROOT / name).read_text(encoding="utf-8")  # noqa: E731
    return count, "\n\n".join([
        TASK.format(count=count), "# BRIEF\n" + read("docs/story-reviewer-brief.md"), "# VOICES\n" + read("docs/style-reference.md"),
        "# GLOSSARY\n" + read("glossary.md"), "# SYNOPSIS\n" + "\n".join(parts), f"# CHAPTER {chapter.stem}\n" + text])


def review(chapter, agent, out):
    count, ask = prompt(chapter)
    report = out / f"{chapter.stem}.md"
    run = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "review_agent.py"), agent, "--out", str(report)],
                         input=ask, text=True, encoding="utf-8", errors="replace", capture_output=True, cwd=ROOT)
    if run.returncode or not report.is_file():
        return f"{chapter.stem}: FAILED, exit {run.returncode}: {(run.stderr or run.stdout)[-400:]}"
    said = report.read_text(encoding="utf-8").split("### Assessment")[-1]
    if not re.search(rf"\b{count}\b", said):
        return f"{chapter.stem}: FAILED, the assessment does not name all {count} entries: {said.strip()[:300]}"
    gate = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPTS / "qa_gate.py"), "verdict", str(report),
                           str(STORY / "verdicts" / f"{chapter.stem}.tsv")], text=True, encoding="utf-8", capture_output=True)
    return f"{chapter.stem}: {gate.stdout.strip() or gate.stderr.strip()} | {said.strip()[:300]}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("agent")
    ap.add_argument("chapters", nargs="*")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--out", type=Path, default=STORY / "reports")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    todo = [c for c in sorted((STORY / "chapters").glob("*.txt"))
            if (c.name[:2] in a.chapters if a.chapters else not (STORY / "verdicts" / f"{c.stem}.tsv").is_file())]
    bad = 0
    with ThreadPoolExecutor(a.jobs) as pool:
        for line in pool.map(lambda c: review(c, a.agent, a.out), todo):
            print(line, flush=True)
            bad += "FAILED" in line
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
