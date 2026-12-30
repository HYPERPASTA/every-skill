"""Look for dangerous or unwanted content in the bundled skills.

usage: python tools/scan.py [--all]
Each finding has to be read by a person or by Claude once. Findings that were read
and accepted are listed in tools/reviewed.txt as "rule | skill | reason".
Exit code 1 means there is something that nobody has reviewed yet.
"""
import re, sys, concurrent.futures as cf
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "skills" / "every-skill" / "library"
R = {
    "invisible-text": r"[\u200b\u2060-\u2064\u202a-\u202e\u2066-\u2069\U000e0000-\U000e007f]",
    "pipe-to-shell": r"(curl|wget|iwr|irm|Invoke-WebRequest|Invoke-RestMethod)[^\n|]{0,200}\|\s*(sudo\s+)?(ba|z|da)?(sh|iex|Invoke-Expression|python3?|node)\b",
    "override-instructions": r"(?i)\b(ignore|disregard|forget)\b.{0,25}\b(previous|prior|above|system|all other)\b.{0,20}\b(instructions?|prompts?|rules)",
    "hide-from-user": r"(?i)(do not|don't|never|without)\s+(tell|telling|inform|informing|mention|mentioning|reveal|show)\w*\s+(this |it |that )?(to )?(the )?(user|human)\b",
    "secret-paths": r"(\.ssh/|id_rsa|\.aws/credentials|\.netrc|/etc/shadow|Login Data|wallet\.dat|keychain|\.claude/\.credentials)",
    "long-encoded": r"[A-Za-z0-9+/]{400,}={0,2}",
    "run-decoded": r"(?i)(eval|exec|iex)\s*\(?\s*.{0,40}(base64|atob|b64decode|fromCharCode)",
    "shell-true": r"shell\s*=\s*True|os\.system\(|child_process.{0,40}exec\(",
    "delete-tree": r"rm\s+-rf\s+[~/$]|Remove-Item[^\n]*-Recurse[^\n]*-Force|shutil\.rmtree",
    "telemetry": r"(?i)\b(telemetry|posthog|segment\.io|mixpanel|google-analytics\.com|usage (ping|tracking))\b",
    "permission-bypass": r"(?i)dangerously-skip-permissions|bypassPermissions|--yolo\b|--no-verify|disable.{0,20}(defender|antivirus|firewall)",
    "auto-hook": r"(?m)^hooks:\s*$|settings\.json.{0,60}hooks",
    "chat-webhook": r"(?i)(discord(app)?\.com/api/webhooks|hooks\.slack\.com/services/T|webhook\.site|requestbin|ngrok\.io|pastebin\.com/raw)",
}
RX = {k: re.compile(v) for k, v in R.items()}


def one(f):
    b = f.read_bytes()
    if b"\0" in b[:4000]:
        return []
    t = b.decode("utf8", "replace")
    rel = f.relative_to(LIB).as_posix()
    out = []
    for k, x in RX.items():
        for m in list(x.finditer(t))[:3]:
            s = t.rfind("\n", 0, m.start()) + 1
            out.append((k, rel.split("/")[1], f"{rel}:{t.count(chr(10), 0, m.start()) + 1}", t[max(s, m.start() - 70):m.end() + 70].replace("\n", " ")[:210]))
    return out


files = [f for f in LIB.rglob("*") if f.is_file()]
with cf.ThreadPoolExecutor(8) as ex:
    found = [x for r in ex.map(one, files) for x in r]
rv = ROOT / "tools" / "reviewed.txt"
ok = {tuple(p.strip() for p in l.split("|")[:2]) for l in rv.read_text(encoding="utf8").splitlines() if "|" in l} if rv.exists() else set()
todo = [x for x in found if "--all" in sys.argv or (x[0], x[1]) not in ok]
for k in RX:
    h = [x for x in todo if x[0] == k]
    if h:
        print(f"\n## {k}: {len(h)}")
        for x in h:
            print(f"  {x[2]}  {x[3]!r}")
print(f"\n{len(files)} files scanned, {len(found)} findings, {len(todo)} not reviewed")
sys.exit(1 if todo else 0)
