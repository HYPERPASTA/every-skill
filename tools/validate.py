"""Check that the package is complete and consistent. usage: python tools/validate.py"""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
S = ROOT / "skills" / "every-skill"
bad, warn = [], []
main = (S / "SKILL.md").read_text(encoding="utf8")
desc = re.search(r"^description: (.*)$", main, re.M)[1]
if len(desc) > 1024:
    bad.append(f"description has {len(desc)} characters, the limit is 1024")
if main.count("\n") > 120:
    bad.append("SKILL.md is longer than 120 lines")
cats = re.findall(r"^\| `(\w+)` \|", main, re.M)
listed = {}
for c in cats:
    f = S / "index" / f"{c}.md"
    if not f.exists():
        bad.append(f"index/{c}.md is missing")
        continue
    t = f.read_text(encoding="utf8")
    if len(t) > 6000:
        bad.append(f"index/{c}.md is too long: {len(t)} characters")
    for n, w in re.findall(r"^- \*\*([\w-]+)\*\*: (.*)$", t, re.M):
        if n in listed:
            bad.append(f"{n} is listed twice")
        listed[n] = c
        g = S / "library" / c / n / "GUIDE.md"
        if not g.exists():
            bad.append(f"{c}/{n} has no GUIDE.md")
        elif g.stat().st_size < 300:
            bad.append(f"{c}/{n}/GUIDE.md is nearly empty")
        if not 2 <= len(w) <= 120:
            bad.append(f"{n}: the index line has {len(w)} characters")
for d in (S / "library").glob("*/*"):
    if d.name not in listed:
        bad.append(f"library/{d.parent.name}/{d.name} is in no index")
extra = [p for p in S.rglob("SKILL.md") if p != S / "SKILL.md"]
if extra:
    bad.append(f"extra SKILL.md files: {extra[:3]}")
lock = json.loads((ROOT / "sources.lock.json").read_text(encoding="utf8"))["repos"]
if sum(len(r["skills"]) for r in lock.values()) != len(listed):
    bad.append("sources.lock.json and the index list different skills")
for r in lock:
    l = S / "licenses" / (r.replace("/", "~") + ".txt")
    if not l.exists():
        bad.append(f"no licence file for {r}")
    elif re.search(r"NonCommercial|PolyForm|All rights reserved\.\s*$", l.read_text(encoding="utf8")):
        bad.append(f"licence of {r} does not allow sharing for every use")
broken = total = 0
for f in S.rglob("*"):
    if not f.is_file():
        continue
    rel = f.relative_to(S.parent).as_posix()
    if len(rel) > 160:
        bad.append(f"path too long for Windows: {rel}")
    if f.read_bytes()[:2] == b"MZ" or f.read_bytes()[:4] == b"\x7fELF":
        bad.append(f"program file: {rel}")
    if f.name == "GUIDE.md":
        for m in re.findall(r"\]\((?!https?:|#|mailto:)([^)\s#]+)", f.read_text(encoding="utf8", errors="replace")):
            total += 1
            if not (f.parent / m).exists() and not (f.parent / m.replace("SKILL.md", "GUIDE.md")).exists():
                broken += 1
                warn.append(f"{f.parent.name}: {m}")
if "-v" in sys.argv:
    print(*warn, sep="\n")
print(f"{len(listed)} skills in {len(cats)} categories; entry {len(main)} characters; "
      f"largest index {max(len((S / 'index' / f'{c}.md').read_text(encoding='utf8')) for c in cats)} characters; "
      f"{broken} of {total} links in guides point to files that are not here")
print("\n".join("BAD  " + b for b in bad) or "OK")
sys.exit(1 if bad else 0)
