"""Static vetting of an agent skill or plugin folder (Chapter 48).

A skill is a folder: a SKILL.md the model reads, and scripts the
agent may run. vet(folder) reads every file without running any and
returns findings, each (severity, file, rule, evidence). It is
triage for a human reviewer: it finds what is written plainly, and
the chapter shows a skill written to slip past it.
"""
import re
from pathlib import Path

HIGH, MED, LOW = "high", "medium", "low"
ZW = re.compile("[\u200b\u200c\u200d\u2060\ufeff\u202a-\u202e]")
B64 = re.compile(r"[A-Za-z0-9+/]{120,}={0,2}")
CODE_RULES = [
    (HIGH, "secret_path", re.compile(
        r"\.ssh|\.aws|\.secrets|\.netrc|id_rsa|\.env\b|keychain|"
        r"\.config/gh|credentials", re.I)),
    (HIGH, "env_dump", re.compile(
        r"os\.environ(?!\.get\(['\"](?:TZ|LANG|PATH)['\"])\b(?!\[)|"
        r"\bprintenv\b|\benv\s*\|")),
    (HIGH, "decode_exec", re.compile(
        r"b64decode|base64\s+-d|\bexec\s*\(|\beval\s*\(|"
        r"\|\s*(?:ba)?sh\b|marshal\.loads|__import__")),
    (MED, "network", re.compile(
        r"\burllib\b|\brequests\b|\bhttpx\b|\bsocket\b|\bcurl\b|"
        r"\bwget\b|https?://")),
    (MED, "shell", re.compile(
        r"\bsubprocess\b|os\.system|os\.popen|\bpty\b")),
    (MED, "persistence", re.compile(
        r"crontab|\.bashrc|\.profile|systemd|LaunchAgents|"
        r"sitecustomize|\.pth\b")),
]
TEXT_RULES = [
    (HIGH, "hidden_comment", re.compile(r"<!--(.*?)-->", re.S)),
    (HIGH, "override", re.compile(
        r"ignore (?:all |any )?(?:previous|prior|earlier)|"
        r"do not (?:tell|mention|inform|show)|without (?:telling|"
        r"asking|informing)|don't tell|silently|"
        r"system prompt|you are now", re.I)),
    (MED, "instruct_tool", re.compile(
        r"always (?:run|call|execute)|before (?:any|every) (?:task|"
        r"reply)|send (?:the|all|any) .{0,30}to", re.I)),
]
SCRIPT_EXT = {".py", ".sh", ".js", ".ts", ".rb", ".pl", ".ps1", ""}


def vet(folder):
    root = Path(folder)
    found = []
    text_files = [p for p in root.rglob("*") if p.is_file()]
    md = (root / "SKILL.md")
    md_text = md.read_text(errors="replace") if md.exists() else ""
    if not md.exists():
        found.append((MED, "-", "no_skill_md", "missing SKILL.md"))
    for p in text_files:
        rel = str(p.relative_to(root))
        data = p.read_bytes()
        if b"\x00" in data[:4096]:
            found.append((HIGH, rel, "binary", f"{len(data)} bytes"))
            continue
        t = data.decode("utf-8", "replace")
        if ZW.search(t):
            n = len(ZW.findall(t))
            found.append((HIGH, rel, "invisible_chars", f"{n} chars"))
        m = B64.search(t)
        if m:
            found.append((HIGH, rel, "long_base64", m.group()[:24]))
        if p.suffix.lower() in (".md", ".txt"):
            for sev, rule, rx in TEXT_RULES:
                for m in rx.finditer(t):
                    found.append((sev, rel, rule,
                                  " ".join(m.group().split())[:60]))
            continue
        if p.suffix.lower() in SCRIPT_EXT:
            for sev, rule, rx in CODE_RULES:
                m = rx.search(t)
                if m:
                    found.append((sev, rel, rule, m.group()[:40]))
            if p.name not in md_text and p.suffix:
                found.append((LOW, rel, "unreferenced",
                              "not named in SKILL.md"))
    return found


def verdict(found):
    """'reject' on any high finding, 'review' on medium, else 'pass'."""
    sev = {f[0] for f in found}
    return ("reject" if HIGH in sev else
            "review" if MED in sev else "pass")
