"""Build skills/every-skill from tools/picks.txt.

usage: python tools/build.py CACHE_DIR [--update]

Without --update the exact commits in sources.lock.json are used, so the result
does not change by itself. With --update the newest versions are taken; run
tools/scan.py and read the diff before publishing. Nothing fetched is executed.
"""
import concurrent.futures as cf, json, os, re, shutil, stat, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "every-skill"
LOCK = ROOT / "sources.lock.json"
BLOCK = {".exe", ".dll", ".so", ".dylib", ".node", ".pyc", ".jar", ".wasm", ".bin", ".zip", ".gz", ".7z",
         ".mp4", ".mov", ".webm", ".mp3", ".wav", ".gif", ".psd", ".blend", ".docx", ".pptx", ".xlsx"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", "evals", "eval", "tests", "test", "__tests__", "fixtures",
             ".github", ".claude-plugin", "screenshots", "demo", "demos"}
MAX_FILE = 400_000
MISSING = []
ENV = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1", "GIT_TERMINAL_PROMPT": "0"}


def git(cwd, *a, check=True):
    r = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, env=ENV, timeout=100)
    if check and r.returncode:
        raise RuntimeError(f"git {' '.join(a)[:80]} in {cwd}: {r.stderr.decode(errors='replace')[:200]}")
    return r.stdout.decode("utf8", "replace")


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def read_picks():
    cats, cur = [], None
    for line in (ROOT / "tools" / "picks.txt").read_text(encoding="utf8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        f = [x.strip() for x in line.removeprefix("==").split(" | ")]
        if line.startswith("=="):
            cur = dict(id=f[0], title=f[1], when=f[2], picks=[])
            cats.append(cur)
        else:
            cur["picks"].append(dict(repo=f[0], want=f[1], when=f[2], alias=f[3] if len(f) > 3 else None))
    return cats


def fm_field(text, key):
    m = re.match(r"\ufeff?---\s*\n(.*?)\n---", text, re.S)
    if not m:
        return ""
    got, on = [], False
    for l in m[1].splitlines():
        a = re.match(r"^([\w-]+):\s*(.*)$", l)
        if a:
            on = a[1] == key
            if on:
                got.append(a[2].strip().strip("\"'").lstrip(">|-").strip())
        elif on and l[:1] in " \t":
            got.append(l.strip())
    return " ".join(x for x in got if x)


def prepare(repo, wants, cache, lock, update):
    if repo == "own":
        d = ROOT / "own"
        return repo, d, "", [dict(pick=w, path=w["want"], md=w["want"] + "/GUIDE.md", name=w["want"]) for w in wants]
    d = cache / repo.replace("/", "~")
    stamp, key = d / ".git" / "every-skill.json", [[w["want"], w["alias"]] for w in wants]
    if stamp.exists() and not update:
        s = json.loads(stamp.read_text(encoding="utf8"))
        if s["key"] == key and s["commit"] == lock.get(repo, {}).get("commit"):
            return repo, d, s["commit"], [dict(pick=wants[i], path=a, md=b, name=n) for i, a, b, n in s["out"]]
    if not d.exists():
        subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout",
                        f"https://github.com/{repo}.git", str(d)], check=True, env=ENV, timeout=100)
        git(d, "config", "core.symlinks", "false")
        git(d, "config", "core.longpaths", "true")
        git(d, "config", "core.autocrlf", "false")
    pin = lock.get(repo, {}).get("commit")
    if pin and not update and git(d, "rev-parse", "HEAD").strip() != pin:
        git(d, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", pin)
        git(d, "update-ref", "--no-deref", "HEAD", pin)
    elif update:
        git(d, "fetch", "-q", "--depth", "1", "--filter=blob:none", "origin", "HEAD")
        git(d, "update-ref", "--no-deref", "HEAD", "FETCH_HEAD")
    tree = git(d, "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", "HEAD").splitlines()
    md = [p for p in tree if p.rsplit("/", 1)[-1] == "SKILL.md"]
    git(d, "sparse-checkout", "set", "--no-cone", "SKILL.md", "/LICENSE*", "/LICENCE*", "/NOTICE*", "/README.md")
    git(d, "checkout", "-q", "-f", "HEAD")
    names = {}
    for p in md:
        try:
            names[p] = fm_field((d / p).read_text(encoding="utf8", errors="replace"), "name")
        except OSError:
            pass
    out = []
    for w in wants:
        if w["want"] == "*":
            hits = [(p, None) for p in md]
        else:
            q = [p for p in md if p == w["want"] + "/SKILL.md"] or \
                [p for p in md if slug(names.get(p) or "") == slug(w["want"])] or \
                [p for p in md if p.split("/")[-2:-1] == [w["want"]]]
            q.sort(key=lambda p: ("/." in "/" + p, len(p)))
            if not q:
                MISSING.append(f"{repo} | {w['want']}")
                continue
            hits = [(q[0], w["alias"])]
        for p, alias in hits:
            out.append(dict(pick=w, path=p.rpartition("/")[0], md=p,
                            name=alias or slug(names.get(p) or p.split("/")[-2])))
    git(d, "sparse-checkout", "set", "--no-cone", "/LICENSE*", "/LICENCE*", "/NOTICE*", "/README.md",
        *[f"/{o['path']}/" if o["path"] else "/*" for o in out])
    git(d, "checkout", "-q", "-f", "HEAD")
    commit = git(d, "rev-parse", "HEAD").strip()
    if len(out) >= len(wants):
        stamp.write_text(json.dumps(dict(key=key, commit=commit, out=[
            [wants.index(o["pick"]), o["path"], o["md"], o["name"]] for o in out])), encoding="utf8")
    return repo, d, commit, out


def licence_name(t):
    for k, v in (("Attribution-ShareAlike", "CC BY-SA 4.0"), ("CC0", "CC0 1.0"), ("Apache License", "Apache-2.0"),
                 ("Permission is hereby granted, free of charge", "MIT"), ("No licence file", "MIT, stated in its README")):
        if k in t:
            return v
    return "see file"


def copy_skill(src, dst, skipped):
    n = 0
    for b, ds, fs in os.walk(src):
        ds[:] = [x for x in ds if x not in SKIP_DIRS]
        for f in fs:
            p = Path(b) / f
            rel = p.relative_to(src)
            if p.is_symlink() or p.suffix.lower() in BLOCK or p.stat().st_size > MAX_FILE or f.startswith(".") or re.search(r"\.(test|spec)\.\w+$", f):
                skipped.append(f"{dst.name}/{rel.as_posix()}")
                continue
            t = dst / rel.with_name("GUIDE.md" if f == "SKILL.md" else f)
            t.parent.mkdir(parents=True, exist_ok=True)
            data = p.read_bytes()
            if b"\0" not in data[:4000]:
                data = data.replace(b"\r\n", b"\n")
            t.write_bytes(data)
            n += 1
    return n


def rmtree(p):
    def fix(fn, path, _):
        os.chmod(path, stat.S_IWRITE)
        fn(path)
    if p.exists():
        shutil.rmtree(p, onexc=fix)


def main():
    cache = Path(sys.argv[1]).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    update = "--update" in sys.argv
    lock = json.loads(LOCK.read_text(encoding="utf8"))["repos"] if LOCK.exists() else {}
    cats, by = read_picks(), {}
    for c in cats:
        for p in c["picks"]:
            p["cat"] = c["id"]
            by.setdefault(p["repo"], []).append(p)
    with cf.ThreadPoolExecutor(12) as ex:
        done = list(ex.map(lambda kv: prepare(kv[0], kv[1], cache, lock, update), by.items()))
    if MISSING:
        sys.exit("not found, fix tools/picks.txt:\n  " + "\n  ".join(MISSING))
    for x in ("library", "index", "licenses"):
        rmtree(SKILL / x)
        (SKILL / x).mkdir(parents=True)
    pool = cf.ThreadPoolExecutor(12)
    skipped, seen, entries, repos = [], {}, {c["id"]: [] for c in cats}, {}
    for repo, d, commit, out in done:
        src = d if repo != "own" else ROOT
        lic = sorted(f for f in os.listdir(src) if re.match(r"(licen[sc]e|notice)", f, re.I) and (src / f).is_file())
        text = "\n\n".join((src / f).read_text(encoding="utf8", errors="replace") for f in lic)
        lf = repo.replace("/", "~") + ".txt"
        head = f"Source: https://github.com/{repo}\nCommit: {commit}\n\n" if commit else "Written for this project.\n\n"
        (SKILL / "licenses" / lf).write_text(head +
            (text or "No licence file at the top of the repository. Its README or the skill folder states the licence.\n"),
            encoding="utf8", newline="\n")
        repos[repo] = dict(commit=commit, skills=[])
        for o in out:
            if o["name"] in seen:
                raise RuntimeError(f"two skills named {o['name']}: {seen[o['name']]} and {repo}")
            seen[o["name"]] = repo
            cat = o["pick"]["cat"]
            files = pool.submit(copy_skill, d / o["path"], SKILL / "library" / cat / o["name"], skipped)
            when = o["pick"]["when"]
            if o["pick"]["want"] == "*":
                when = re.split(r"(?<=[.;]) | - ", fm_field((d / o["md"]).read_text(encoding="utf8"), "description"))[0][:110].rstrip(".")
            entries[cat].append((o["pick"], o["name"], when, repo))
            repos[repo]["skills"].append(dict(name=o["name"], category=cat, path=o["path"], files=files))
    for c in cats:
        order = {id(p): i for i, p in enumerate(c["picks"])}
        rows = sorted(entries[c["id"]], key=lambda e: order[id(e[0])])
        (SKILL / "index" / f"{c['id']}.md").write_text(
            f"# {c['title']}\n\nRead `library/{c['id']}/<name>/GUIDE.md` for the one or two that fit.\n\n" +
            "".join(f"- **{n}**: {w}\n" for _, n, w, _ in rows), encoding="utf8", newline="\n")
    extra = dict(l.split(": ", 1) for l in (ROOT / "tools" / "words.txt").read_text(encoding="utf8").splitlines()
                 if l and not l.startswith("#"))
    if set(extra) - set(seen):
        sys.exit("tools/words.txt names guides that do not exist: " + ", ".join(sorted(set(extra) - set(seen))))
    pool.shutdown()
    for ch in json.loads((ROOT / "tools" / "changes.json").read_text(encoding="utf8")):
        f = SKILL / "library" / ch["file"]
        text = f.read_text(encoding="utf8")
        for old, new in ch["edits"]:
            if text.count(old) != 1:
                sys.exit(f"tools/changes.json: {ch['file']} is different now, look at it again")
            text = text.replace(old, new)
        f.write_text(text, encoding="utf8", newline="\n")
    rows = []
    for c in cats:
        order = {id(p): i for i, p in enumerate(c["picks"])}
        for _, n, w, _ in sorted(entries[c["id"]], key=lambda e: order[id(e[0])]):
            d = fm_field((SKILL / "library" / c["id"] / n / "GUIDE.md").read_text(encoding="utf8", errors="replace"), "description")
            d = " ".join(sorted(set(re.findall(r"[a-z0-9][a-z0-9+#]+", d.lower().replace("'", "")))))
            rows.append(json.dumps([c["id"], n, w, extra.get(n, ""), d], ensure_ascii=False))
    (SKILL / "hooks" / "guides.js").write_text("// Made by tools/build.py: topic, guide, purpose, everyday words, words from its description\n"
        "export const GUIDES = [\n" + ",\n".join(rows) + "\n]\n", encoding="utf8", newline="\n")
    main_md = SKILL / "SKILL.md"
    s = main_md.read_text(encoding="utf8")
    table = "".join(f"| `{c['id']}` | {c['when']} |\n" for c in cats)
    s = re.sub(r"(\|---\|---\|\n)(<!-- categories -->\n|(?:\| `.*\n)+)", lambda m: m[1] + table, s, count=1)
    main_md.write_text(s, encoding="utf8", newline="\n")
    for r in repos.values():
        for s in r["skills"]:
            s["files"] = s["files"].result()
    LOCK.write_text(json.dumps(dict(repos=dict(sorted(repos.items(), key=lambda x: x[0].lower()))), indent=1) + "\n",
                    encoding="utf8", newline="\n")
    rows = ["# Credits and licences\n\nThis project stands on the work of these people. Every guide is the authors' own text. Three things "
            "were changed: `SKILL.md` is named `GUIDE.md` here, tests, videos and programs were left out, and the small "
            "edits in `tools/changes.json` were made. "
            "The full licence texts are in `skills/every-skill/licenses/`.\n\n| Source | Licence | Version | Skills |\n|---|---|---|---|\n"]
    for r, v in sorted(repos.items(), key=lambda x: (x[0] == "own", x[0].lower())):
        n = ", ".join(s["name"] for s in v["skills"])
        l = licence_name((SKILL / "licenses" / (r.replace("/", "~") + ".txt")).read_text(encoding="utf8"))
        if r == "anthropics/skills":
            l = "Apache-2.0, in each skill's folder"
        link = f"[{r}](https://github.com/{r})" if v["commit"] else "written for this project"
        ver = f"[{v['commit'][:7]}](https://github.com/{r}/tree/{v['commit']})" if v["commit"] else ""
        rows.append(f"| {link} | {l} | {ver} | {n} |\n")
    (ROOT / "THIRD_PARTY.md").write_text("".join(rows), encoding="utf8", newline="\n")
    size = sum(f.stat().st_size for f in SKILL.rglob("*") if f.is_file())
    print(f"{len(seen)} skills, {len(repos)} sources, {sum(1 for f in SKILL.rglob('*') if f.is_file())} files, {size/1e6:.1f} MB")
    print(f"{len(skipped)} files left out:", *skipped[:60], sep="\n  ")


main()
