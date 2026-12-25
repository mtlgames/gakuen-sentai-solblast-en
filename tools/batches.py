"""Translation batches (docs/translator-brief.md): split untranslated text, check translator output, merge it back.

    python -X utf8 tools/batches.py split [--size 3500]   work/tl/bNNN.tsv and build/terms_bNNN.txt for untranslated JP
    python -X utf8 tools/batches.py check [bNNN ...] [--overflow-out FILE]   a batch's output; with no batch, the whole
                                                          script: every line has English (or is in script/keep_jp.txt)
                                                          and passes every rule; FILE: only the lines over their box, for
                                                          a fit agent to shorten and `fix` to apply
    python -X utf8 tools/batches.py lint                  the rules on the English there is, untranslated lines allowed
    python -X utf8 tools/batches.py merge bNNN ... [--overwrite]   check, then write the English into script/
    python -X utf8 tools/batches.py fix FILE [--dry] [--since PAIRS]   review fixes, id<TAB>English rows from any
                                                          batches: check, then overwrite (--dry: check only); --since:
                                                          skip and list rows whose English changed after that pairs file
                                                          (default: the work/review/ one FILE is named after, as
                                                          fix_b012.tsv for b012.txt; `--since none` turns it off)
    python -X utf8 tools/batches.py pairs bNNN ... --out FILE   reviewer pairs file, +-2 context lines
    python -X utf8 tools/batches.py chapters [--synopsis docs/synopsis.md] [--out work/qa/story/chapters]
                                                          one story-pass file per chapter, in story order
    python -X utf8 tools/batches.py fit "text" [--id ID]  the rows as the game breaks them, with their width in px;
                                                          --id: also every check on that entry
    python -X utf8 tools/batches.py terms                 names and term families in 2+ batches missing from glossary.md

Copied from the skill's assets/batches.py; the ADAPTER section is this game's text format (tools/story.py, tools/windows.py).
Twins: many story files repeat whole scenes of an earlier file (five copies of S_07, the shared parts of the endings). Only the
first copy goes into a batch; merge and fix write its English to every twin, and check fails when twins differ.
Batch TSV: id, speaker, form, rows and the developers' notes, JP. Output: work/tl/bNNN.out.tsv, id<TAB>English, every id
once, same order (or bNNN.out.json, one {"id": "English"} object in the same order).
"""
import hashlib
import json
import re
import sys
from collections import Counter
from difflib import SequenceMatcher
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import story as source  # noqa: E402
import vwf  # noqa: E402
import windows  # noqa: E402

TL = ROOT / "work/tl"
SCRIPT = ROOT / "script"
GLOSSARY = ROOT / "glossary.md"
MAX_ENTRIES = 150
STUB = 6  # a multi-line entry's last line shorter than this is an orphaned word
JAPANESE = re.compile(r"[぀-ヺー-ヿ一-鿿]")

# ---- ADAPTER: this game's text format ----
TOKEN = re.compile(r"\[[^\[\]\n]*\]")  # inline commands; must survive translation
NEWLINE = "[n]"
HONORIFICS = {"さん": "-san", "ちゃん": "-chan", "くん": "-kun", "君": "-kun", "様": "-sama", "先輩": "-senpai"}
NAME = r"(?:\[[^\]]*\])*"  # tokens before a speaker's name
TWIN_RUN = 3     # this many lines in a row that are the same as in an earlier file are the same scene
TWIN_CHARS = 40  # or a shorter run with this much text
_twins = None


def free(token):
    """Layout the English may place as it likes, and typos of the developers that draw nothing."""
    return token == NEWLINE or bool(re.fullmatch(r"\[x\d+\]", token)) or source.is_typo(token)


def docs():
    """(path, doc, entries) per script file."""
    for path in sorted(SCRIPT.rglob("*.json")):
        doc = json.loads(path.read_text(encoding="utf-8"))
        yield path, doc, doc["entries"]


def write_doc(path, doc):
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def needs_english(entry):
    """Text of its own (a row of ・・・ too: the English font has other dots); codes and blanks alone are not."""
    return bool(re.search(r"\S", TOKEN.sub("", entry["jp"]))) and not entry["en"]


def twins():
    """{id: id of the line it repeats} for runs of lines that an earlier story file already has in the same order."""
    global _twins
    if _twins is None:
        _twins, seen = {}, []
        for path, _, entries in docs():
            if path.parent.name != "story":
                continue
            jp = [e["jp"] for e in entries]
            for old_jp, old in seen:
                if len(set(jp) & set(old_jp)) < 1:
                    continue
                for a, b, size in SequenceMatcher(None, old_jp, jp, autojunk=False).get_matching_blocks():
                    if size >= TWIN_RUN or sum(map(len, jp[b:b + size])) >= TWIN_CHARS:
                        for k in range(size):
                            _twins.setdefault(entries[b + k]["id"], old[a + k]["id"])
            seen.append((jp, entries))
        for k, v in _twins.items():
            while v in _twins:
                v = _twins[v]
            _twins[k] = v
    return _twins


def with_twins(new):
    """A fix or batch row counts for the first copy of a line and all its twins."""
    masters = {twins().get(k, k): v for k, v in new.items()}
    return masters | {k: masters[v] for k, v in twins().items() if v in masters}


def limit_label(entry):
    """What the translator needs to know of the box: rows it may take, and the developers' notes before it."""
    label = f"max {windows.rows_allowed(entry)} rows" if entry["box"] in windows.ROWS else entry["box"]
    return re.sub(r"\s+", " ", " // ".join([label, *entry.get("notes", [])]))


def lines(en):
    """The English split at the breaks it asks for, one string per line."""
    return TOKEN.sub("", en.replace(NEWLINE, "\n")).split("\n")


def width_problems(entry, en):
    return windows.fit(entry, en)


def encodable(char):
    return char in vwf.GLYPH or char in vwf.SAME


def speech_problems(entry, en):
    """A line of speech is written  Name: "..."  and one without a name  "..." ."""
    jp, out = entry["jp"], []
    if entry["box"] != "story":
        return out
    if re.match(NAME + "「", jp) and not re.match(NAME + '"', en):
        out.append('speech without a name starts with "')
    if entry.get("speaker") and not re.match(NAME + r'[^":]+: ' + NAME + '"', en):
        out.append('speech is written  Name: "..."')
    if jp.count("「") == jp.count("」") and en.count('"') % 2:
        out.append('odd number of "')
    return out


def story(synopsis):
    """[(chapter, [entries in story order])]: each `## heading` of the synopsis with a `scripts: GLOB ..` line (globs
    under script/, in story order)."""
    out = []
    for line in synopsis.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            out.append((line[3:].strip(), []))
        elif out and line.lower().startswith("scripts:"):
            for g in line.split(":", 1)[1].split():
                for path in sorted(SCRIPT.glob(g)):
                    out[-1][1].extend(json.loads(path.read_text(encoding="utf-8"))["entries"])
    return [c for c in out if c[1]]
# ---- end of ADAPTER ----


def kind(char):
    if "぀" <= char <= "ゟ":
        return "hiragana"
    if "゠" <= char <= "ヿ":
        return "katakana"
    if "一" <= char <= "鿿" or char == "々":
        return "kanji"
    return "other"


def has_term(jp, term):
    """term occurs as a whole kana or kanji run (an honorific may follow): ミン isn't in タイミング, くも isn't in ぼくも."""
    if term not in jp:
        return False
    for m in re.finditer(re.escape(term), jp):
        a, b = m.start(), m.end()
        if (a == 0 or kind(jp[a - 1]) != kind(term[0])) and (
                b == len(jp) or kind(jp[b]) != kind(term[-1]) or jp[b:].startswith(tuple(HONORIFICS))):
            return True
    return False


def glossary():
    """[(JP forms, EN forms, avoid forms)] from glossary.md's | JP | EN | max | notes | Avoid | tables. The
    "## Phrasing (from play)" table (| Avoid | Prefer | why | from |, humanqa.py rule) gives ([], [prefer], avoid):
    no JP form, so its Avoid applies to every line."""
    rows = []
    if not GLOSSARY.exists():
        return rows
    phrasing = False
    for line in GLOSSARY.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            phrasing = line.strip() == "## Phrasing (from play)"
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if phrasing:
            if line.startswith("|") and cells[0] not in ("Avoid", "") and not set(cells[0]) <= set("-: "):
                rows.append(([], [cells[1]] if len(cells) > 1 and cells[1] else [],
                             [x.strip() for x in cells[0].split("/") if x.strip()]))
            continue
        if line.startswith("|") and len(cells) >= 2 and cells[0] not in ("JP", "") and not set(cells[0]) <= set("-: "):
            avoid = [x.strip() for x in re.split(r"[/,]", cells[4]) if x.strip()] if len(cells) > 4 else []
            rows.append(([x.strip() for x in cells[0].split("/")], [x.strip() for x in cells[1].split("/")], avoid))
    return rows


PRONOUN = re.compile(r"\b(he|him|his|she|her|hers|they|them|their|i|me|my|you|your|we|us|our)\b")
_people = None


def people():
    """The JP names in the glossary's Characters table."""
    global _people
    if _people is None:
        part = re.search(r"^## Characters\n(.*?)(?=^## |\Z)", GLOSSARY.read_text(encoding="utf-8"), re.M | re.S)
        _people = {n.strip() for row in re.findall(r"^\| ([^|]+) \|", part[1] if part else "", re.M) for n in row.split("/")}
    return _people


def problems(entry, en, terms):
    """Every rule, on one line of English."""
    jp = entry["jp"]
    if not en.strip():
        return ["empty English"] if needs_english({"jp": jp, "en": ""}) else []
    out = []
    plain = TOKEN.sub("", en)
    if JAPANESE.search(plain):
        out.append("Japanese left in the English")
    if bad := sorted({c for c in plain if not encodable(c) and c != "\n" and not JAPANESE.match(c)}):
        out.append(f"unencodable characters {bad}")
    if re.search(r"\\u[0-9a-fA-F]{4}|\\n", en) or "\t" in en:
        out.append("escape sequence or tab in the English (a row break is [n])")
    if re.search(r" {3,}", plain):
        out.append("run of spaces inside the English")
    want = Counter(t for t in TOKEN.findall(jp) if not free(t))
    have = Counter(t for t in TOKEN.findall(en) if not free(t))
    if want != have:
        out.append(f"control codes differ: JP {dict(want)} EN {dict(have)}")
    jp_plain = TOKEN.sub("", jp)
    en_terms = " ".join(TOKEN.sub(lambda m: " " if free(m[0]) else "", en).split()).lower()
    for jps, ens, avoid in terms:
        # staff names in the credits share kanji with the cast; the system title has 11 characters
        hit = entry["box"] not in ("credits", "system_title") and any(has_term(jp_plain, j) for j in jps)
        if entry.get("speaker") in jps and not any(re.match(NAME + re.escape(e) + ": ", en) for e in ens):
            out.append(f"the speaker's label is {ens[0]}: ")
        elif hit and not any(" ".join(e.split()).lower() in en_terms for e in ens) and not (
                jps and jps[0] in people() and PRONOUN.search(en_terms)):
            out.append(f"glossary: {jps[0]} -> {ens[0]}")
        # only where the JP names the term: "Gang" the English word is no misspelt Gangr (gloria-union-en)
        if not jps:  # a Phrasing rule from play: any case, phrases that start or end in punctuation too
            out += [f"phrasing Avoid: {a}" + (f" (prefer {ens[0]})" if ens else "") for a in avoid
                    if re.search(rf"(?<!\w){re.escape(a)}(?!\w)", en, re.I)]
            continue
        out += [f"glossary Avoid: {a}" for a in avoid if (hit or not any(jps)) and re.search(rf"\b{re.escape(a)}\b", en)]
    # only right after a glossary name: お疲れさん, みなさん, 許さん are no honorifics (52 false hits on guardian);
    # a glossary row for name + honorific (a title: 海賊王様 | Pirate King) rules that pair itself
    names = [j for jps, _, _ in terms for j in jps]
    for jp_form, en_form in HONORIFICS.items():
        if any(n + jp_form in jp_plain and n + jp_form not in names for n in names) and en_form.lower() not in en.lower():
            out.append(f"honorific {jp_form} needs {en_form}")
    return out + speech_problems(entry, en) + width_problems(entry, en) + stub(en, jp)


def stub(en, jp=""):
    """An orphaned last word after a break the translator put in. Not one: punctuation only ("...."), a line after a
    finished sentence, one not starting lowercase, or a layout whose JP last line is as short."""
    shown = [line.strip() for line in lines(en) if line.strip()]
    if len(shown) < 2 or len(shown[-1]) >= STUB:
        return []
    jp_shown = [line.strip() for line in lines(jp) if line.strip()]
    if len(jp_shown) > 1 and len(jp_shown[-1]) <= STUB:
        return []
    last, prev = shown[-1], shown[-2]
    if not re.search(r"\w", last) or prev[-1] in ".!?…:" or not last[0].islower():
        return []
    return [f"stub last line {last!r}"]


def index():
    return {e["id"]: e for _, _, entries in docs() for e in entries}


def read_tsv(path):
    return [line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def existing():
    return sorted(TL.glob("b[0-9][0-9][0-9].tsv"))


def split(size):
    """Numbers on from the last batch and leaves out ids already batched, so a repeat run can't duplicate work. A batch
    that is more than half full ends with its story file if the next file doesn't fit in it."""
    TL.mkdir(parents=True, exist_ok=True)
    (ROOT / "build").mkdir(exist_ok=True)
    taken = {r[0] for p in existing() for r in read_tsv(p)}
    n = max((int(p.stem[1:]) for p in existing()), default=0)
    batches, cur, chars = [], [], 0

    def length(entry):
        return len(TOKEN.sub("", entry["jp"]))

    for _, _, entries in docs():
        todo = [e for e in entries if needs_english(e) and e["id"] not in taken and e["id"] not in twins()]
        if cur and chars > size / 2 and (chars + sum(map(length, todo)) > size or len(cur) + len(todo) > MAX_ENTRIES):
            batches.append(cur)
            cur, chars = [], 0
        for e in todo:
            if cur and (chars + length(e) > size or len(cur) >= MAX_ENTRIES):
                batches.append(cur)
                cur, chars = [], 0
            cur.append(e)
            chars += length(e)
    if cur:
        batches.append(cur)
    terms = glossary()
    for batch in batches:
        n += 1
        name = f"b{n:03d}"
        rows = [f"{e['id']}\t{e.get('speaker', '')}\t{e['box']}\t{limit_label(e)}\t{e['jp']}" for e in batch]
        (TL / f"{name}.tsv").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
        write_terms(name, terms)
        print(f"{name}: {batch[0]['id']} - {batch[-1]['id']}, {len(batch)} entries, {sum(map(length, batch))} characters")
    print(f"{len(batches)} new batches in {TL}, {len(taken)} ids already batched")


def write_terms(name, terms):
    """build/terms_bNNN.txt: the glossary rows that batch uses, and the phrasing rulings, which every batch gets."""
    jps = " ".join(TOKEN.sub("", r[-1]) for r in read_tsv(TL / f"{name}.tsv"))
    used = [f"{j}\t{' / '.join(ens)}" + (f"\tnever: {', '.join(av)}" if av else "") for jpl, ens, av in terms for j in jpl
            if j in jps]
    never = [f"never write\t{a}" + (f"  (write: {ens[0]})" if ens else "") for jpl, ens, av in terms if not jpl for a in av]
    (ROOT / f"build/terms_{name}.txt").write_text("".join(f"{x}\n" for x in used + never) or "(no glossary terms in this batch)\n",
                                                  encoding="utf-8", newline="\n")


def read_out(batch):
    """[(id, English)] from bNNN.out.tsv, else bNNN.out.json ({"id": "English"}); [] when neither exists."""
    tsv, js = TL / f"{batch}.out.tsv", TL / f"{batch}.out.json"
    if tsv.exists():
        return [(r[0], "\t".join(r[1:])) for r in read_tsv(tsv)]
    if not js.exists():
        return []
    rows = list(json.loads(js.read_text(encoding="utf-8")).items())
    if bad := [k for k, v in rows if not isinstance(v, str)]:
        sys.exit(f"{js}: values must be strings: {bad[:8]}")
    return rows


def check_batch(batch, entries, terms):
    want = [r[0] for r in read_tsv(TL / f"{batch}.tsv")]
    rows = read_out(batch)
    bad = []
    if [r[0] for r in rows] != want:
        got = [r[0] for r in rows]
        dup = sorted(i for i, c in Counter(got).items() if c > 1)
        bad.append(f"ids differ: missing {sorted(set(want) - set(got))[:8]} extra {sorted(set(got) - set(want))[:8]} "
                   f"duplicate {dup[:8]} (order must match too)")
    for eid, en in rows:
        if eid in entries:
            bad += [f"{eid}: {p}: {en!r}" for p in problems(entries[eid], en, terms)]
    return bad, dict(rows)


def merge(new, overwrite):
    """Refuses to replace different English unless told to, before anything is written."""
    new = with_twins(new)
    if not overwrite:
        for e in index().values():
            if e["id"] in new and e["en"] and e["en"] != new[e["id"]]:
                sys.exit(f"{e['id']} would lose {e['en']!r}: pass --overwrite if that is meant")
    changed = 0
    for path, doc, entries in docs():
        touched = [e for e in entries if e["id"] in new and e["en"] != new[e["id"]]]
        for e in touched:
            e["en"] = new[e["id"]]
        if touched:
            write_doc(path, doc)
            changed += len(touched)
    print(f"merged: {changed} entries changed")


def check_all(entries, terms, strict):
    """All shipped English; strict also fails JP with no English unless script/keep_jp.txt lists it."""
    bad = [f"{i}: {p}: {e['en']!r}" for i, e in entries.items() if e["en"] for p in problems(e, e["en"], terms)]
    bad += [f"{k}: differs from its twin {v}" for k, v in twins().items() if entries[k]["en"] != entries[v]["en"]]
    todo = [i for i, e in entries.items() if needs_english(e)]
    if strict:
        path = SCRIPT / "keep_jp.txt"
        rows = [line.split(None, 1) for line in path.read_text(encoding="utf-8").splitlines()] if path.exists() else []
        keep = {r[0] for r in rows if r and not r[0].startswith("#")}
        bad += [f"keep_jp.txt: {r[0]}: no reason" for r in rows if len(r) == 1 and not r[0].startswith("#")]
        bad += [f"{i}: no English (if meant, add `{i} <reason>` to script/keep_jp.txt)" for i in todo if i not in keep]
    print(f"{len(entries)} entries, {len(todo)} without English, {len(bad)} problems")
    print("\n".join(bad[:200]))
    return 1 if bad else 0


def overflow(path, rows, entries):
    """id, limit, problem, JP, English for each line over its box: the fit agent's whole input, nothing that fits."""
    out = [f"{i}\t{limit_label(entries[i])}\t{'; '.join(w)}\t{entries[i]['jp']}\t{en}" for i, en in rows
           if i in entries and en and (w := width_problems(entries[i], en))]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(r + "\n" for r in out), encoding="utf-8", newline="\n")
    print(f"{len(out)} lines over their box to {path}")


def digest(en):
    return hashlib.sha1(en.encode("utf-8")).hexdigest()[:10]


def stale(rows, since):
    """Rows whose English changed after the pairs file `since` was written (script first, else the batch output it
    showed), and the fresh rest; a row the pairs file didn't cover counts as fresh."""
    seen = dict(r[:2] for r in read_tsv(ROOT / f"{since}.hashes"))
    now = {k: v for p in existing() for k, v in read_out(p.stem)}
    now.update((k, e["en"]) for k, e in index().items() if e["en"])
    old = [r for r in rows if r[0] in seen and now.get(r[0], "") != r[1] and digest(now.get(r[0], "")) != seen[r[0]]]
    return old, [r for r in rows if r not in old]


def reviewed(name):
    """The pairs file a fix file's name points to (fix_b012.tsv -> work/review/b012.txt), or None: story, polish and
    term fixes come from no pairs file and are never held back."""
    stems = [p.name[:-len(".txt.hashes")] for p in (ROOT / "work/review").glob("*.txt.hashes")]
    hits = [s for s in stems if re.search(rf"(?<![A-Za-z0-9]){re.escape(s)}(?![A-Za-z0-9-])", Path(name).stem)]
    return f"work/review/{max(hits, key=len)}.txt" if hits else None


def pairs(names, out):
    """Reviewer pairs file: `>> id | JP` / EN for each batch entry, neighbours within 2 lines as context."""
    want, new = set(), {}
    for b in names:
        want |= {r[0] for r in read_tsv(TL / f"{b}.tsv")}
        new.update(read_out(b))
    text, now = [], {}
    for path, _, entries in docs():
        keys = [e["id"] for e in entries]
        now.update((e["id"], e["en"]) for e in entries)
        show = sorted({j for n, k in enumerate(keys) if k in want for j in range(max(0, n - 2), min(len(keys), n + 3))})
        if show:
            text.append(f"## {path.relative_to(SCRIPT).as_posix()}")
        for j, n in enumerate(show):
            if j and n != show[j - 1] + 1:
                text.append("   ...")
            e, k = entries[n], keys[n]
            text.append(f"{'>>' if k in want else '  '} {k} | {e['jp']}")
            text.append(f"   {e['en'] or new.get(k, '')}")
    text.append(f"## END - {len(want)} entries")  # reviewers stop after one Read pass; this tells them they did
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    # the English each reviewed line had, so `fix --since` won't put a fix over a line edited after the review
    shown = {k: now.get(k) or new.get(k, "") for k in want}
    (out.parent / f"{out.name}.hashes").write_text("".join(f"{k}\t{digest(v)}\n" for k, v in sorted(shown.items())),
                                                   encoding="utf-8", newline="\n")
    print(f"{len(want)} entries to {out}")
    return 0


def chapters(synopsis, out):
    """One file per chapter for the story pass, `>> id | speaker | JP` / EN in story order (story() maps them), with the
    developers' scene notes. Scenes repeated from an earlier file are one line that says where they are."""
    out.mkdir(parents=True, exist_ok=True)
    placed, written = set(), set()
    for n, (name, entries) in enumerate(story(synopsis), 1):
        slug = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "chapter"
        path = out / f"{n:02d}_{slug}.txt"
        rows, count, run = [], 0, []
        for e in [*entries, None]:
            twin = e and twins().get(e["id"])
            if run and not (twin and twin.split(":")[0] == run[-1][1].split(":")[0]):
                rows.append(f"   ({run[0][0]} to {run[-1][0]}: the same lines as {run[0][1]} to {run[-1][1]})\n")
                run = []
            if twin:
                run.append((e["id"], twin))
            elif e:
                notes = "".join(f"   // {x}\n" for x in e.get("notes", []))
                rows.append(f"{notes}>> {e['id']} | {e.get('speaker', '')} | {e['jp']}\n   {e['en']}\n")
                count += 1
        path.write_text("".join(rows) + f"## END - {count} entries\n", encoding="utf-8", newline="\n")
        placed |= {e["id"] for e in entries}
        written.add(path.name)
    lost = [k for k in index() if k not in placed]
    stray = sorted(p.name for p in out.glob("*.txt") if p.name not in written)
    print(f"{len(written)} chapters in {out}")
    if stray:
        print(f"warning: old chapter files not written this run: {stray[:8]}")
    if lost:
        print(f"{len(lost)} entries in no chapter (add `scripts:` globs to {synopsis}): {lost[:8]}")
    return 1 if lost or not written else 0


def fit(text, key=None):
    """Dry run for translators: the rows as the build breaks them; with key, every check on that entry too."""
    entry = index().get(key) if key else {"box": "story", "jp": ""}
    if entry is None:
        sys.exit(f"no entry {key!r}")
    if entry["box"] in ("story", "choice"):
        wrapped = vwf.wrap(text)
        for row, w in zip(wrapped.split("[n]"), vwf.rows(wrapped)):
            print(f"{w:4} px  {row}")
    bad = problems(entry, text, glossary()) if key else width_problems(entry, text)
    print("; ".join(bad) or "OK")
    return 1 if bad else 0


def terms():
    """Katakana runs, 『』 names and 弱/中/強, 小/中/大 families in 2+ batches that glossary.md lacks."""
    known = {j for jps, _, _ in glossary() for j in jps}
    seen, tiers = {}, {}
    for p in existing():
        jp = "\n".join(TOKEN.sub("", r[-1]) for r in read_tsv(p))
        found = {t.strip("・") for t in re.findall(r"[ァ-ヺ][ァ-ヺー・]{2,}", jp)}
        found |= set(re.findall(r"『([^』\n]{1,12})』", jp))
        for t in found - known:
            seen.setdefault(t, set()).add(p.stem)
        for stem, tier in re.findall(r"([ァ-ヺー]{2,}|[一-鿿]{2,})([弱中強小大])", jp):
            tiers.setdefault(stem, {}).setdefault(tier, set()).add(p.stem)
    for stem, by in tiers.items():
        for family in ("弱中強", "小中大"):
            got = [t for t in family if t in by]
            if len(got) > 1 and not any(stem in j for j in known):
                seen[f"{stem}{'/'.join(got)}"] = set().union(*(by[t] for t in got))
    rows = sorted(((len(b), t, sorted(b)) for t, b in seen.items() if len(b) > 1), key=lambda r: (-r[0], r[1]))
    for n, t, b in rows:
        print(f"{t}\t{n} batches\t{' '.join(b[:6])}")
    print(f"{len(rows)} terms in 2+ batches missing from {GLOSSARY.name}")
    return 0


def opt(args, flag, default=None):
    """The value after flag; both leave args."""
    if flag not in args:
        return default
    i = args.index(flag)
    value = args[i + 1]
    del args[i:i + 2]
    return value


def main(argv):
    if "-h" in argv or "--help" in argv:  # also `batches.py split --help`: never run a subcommand by accident
        print(__doc__)
        return 0
    if not argv:
        sys.exit(__doc__)
    cmd, args = argv[0], list(argv[1:])
    if cmd == "split":
        return split(int(opt(args, "--size", 3500)))
    if cmd == "terms":
        for p in existing():  # the glossary grows between waves
            write_terms(p.stem, glossary())
        return terms()
    if cmd == "fit":
        key = opt(args, "--id")
        return fit(" ".join(args), key)
    if cmd == "chapters":
        return chapters(ROOT / opt(args, "--synopsis", "docs/synopsis.md"), ROOT / opt(args, "--out", "work/qa/story/chapters"))
    if cmd == "pairs":
        out = opt(args, "--out")
        if not out or not args:
            sys.exit(__doc__)
        return pairs(args, ROOT / out)
    if cmd == "fix":  # a reviewer's corrections across batches: merge takes only whole batches
        dry, since = "--dry" in args, opt(args, "--since")
        names = [a for a in args if a != "--dry"]
        if len(names) != 1:
            sys.exit(__doc__)
        rows = [(r[0], "\t".join(r[1:])) for r in read_tsv(ROOT / names[0])]
        since = since or reviewed(names[0])
        if since and since != "none":
            old, rows = stale(rows, since)
            if old:
                print(f"{len(old)} rows skipped, English changed since {since} was reviewed (review them again; "
                      "--since none writes them anyway):")
                print("\n".join(f"  {i}" for i, _ in old))
        entries, terms_ = index(), glossary()
        bad = [f"{i}: {p}: {en!r}" for i, en in rows
               for p in (problems(entries[i], en, terms_) if i in entries else ["unknown id"])]
        print(f"{names[0]}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if not bad and not dry:
            merge(dict(rows), True)
        return 1 if bad else 0
    overwrite = "--overwrite" in args
    over = opt(args, "--overflow-out")
    names = [a for a in args if a != "--overwrite"]
    entries, terms_ = index(), glossary()
    if over:
        overflow(ROOT / over, [r for b in names for r in read_out(b)] if names else
                 [(i, e["en"]) for i, e in entries.items()], entries)
    if cmd in ("lint", "check") and not names:
        return check_all(entries, terms_, cmd == "check")
    if cmd not in ("check", "merge") or not names:
        sys.exit(__doc__)
    failed = 0
    for batch in names:
        bad, rows = check_batch(batch, entries, terms_)
        failed += bool(bad)
        print(f"{batch}: " + ("OK" if not bad else f"{len(bad)} problems"))
        for line in bad:
            print("  " + line)
        if cmd == "merge" and not bad:
            merge(rows, overwrite)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
