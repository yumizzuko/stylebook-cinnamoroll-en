#!/usr/bin/env python3
"""Privacy check: scan tracked files and git history before every push.

Checks the files tracked by git and every commit reachable from any branch
or tag for:
  - private paths (user folders, home folders and local drive folder paths)
  - email addresses (GitHub, Codebuff/Freebuff and example.* addresses are allowed)
  - keys and tokens (private key blocks, secret files, GitHub/AWS tokens)
  - game files (ROMs, saves and emulator state)

Run from any folder:   python tools/check_private.py
Exit code: 0 = clean, 1 = problems found, 2 = cannot run (git error).

Only the Python standard library is needed.
"""

import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GIT = ["git", "-c", "safe.directory=" + ROOT, "-C", ROOT]

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ALLOWED_EMAILS = ("noreply@github.com",)
ALLOWED_EMAIL_DOMAINS = ("github.com", "codebuff.com", "freebuff.com",
                         "example.com", "example.org", "example.net")

DRIVE_PATH_RE = re.compile(
    r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]+"
    r"(?!(?:Windows(?:\.old)?|Program Files(?: \(x86\))?|ProgramData|Recovery|PerfLogs|"
    r"MSOCache|\$Recycle\.Bin|System Volume Information|Users)(?![A-Za-z0-9_]))"
    r"[^\s\"'<>|]+",
    re.IGNORECASE,
)

TEXT_RULES = [
    ("email address", EMAIL_RE),
    ("private path", re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+", re.IGNORECASE)),
    ("private path", re.compile(r"(?<![\w.])/[cC]/Users/")),
    ("private path", re.compile(r"(?<![\w.])/(?:home|Users)/[A-Za-z0-9._-]+")),
    ("private path", re.compile(r"AppData[\\/](?:Local|Roaming)[\\/]")),
    ("private path", DRIVE_PATH_RE),
    ("private key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("token", re.compile(r"\b(?:gh[pousr]|github_pat)_[A-Za-z0-9_]{20,}")),
    ("token", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("token", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}")),
]

GAME_EXTS = (".nds", ".sav", ".dsv", ".ml1", ".ml2", ".xci", ".cia", ".3ds", ".gba")
KEY_EXTS = (".pem", ".key", ".p12", ".pfx", ".ppk", ".kdbx", ".keystore")
KEY_NAMES = (".env", ".netrc", ".npmrc", ".pypirc", "id_rsa", "id_ed25519", "id_ecdsa", "id_dsa")


def git(*args, inp=None):
    p = subprocess.run(GIT + list(args), input=inp,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        sys.stderr.write("git %s failed:\n%s\n"
                         % (" ".join(args), p.stderr.decode("utf-8", "replace")))
        sys.exit(2)
    return p.stdout


def allowed_email(addr):
    low = addr.lower()
    if low in ALLOWED_EMAILS:
        return True
    domain = low.rpartition("@")[2]
    return any(domain == d or domain.endswith("." + d) for d in ALLOWED_EMAIL_DOMAINS)


def file_reason(path):
    name = os.path.basename(path).lower()
    if name.endswith(GAME_EXTS):
        return "game file"
    if name.endswith(KEY_EXTS):
        return "key or secret file"
    if name in KEY_NAMES or name.startswith(".env."):
        return "key or secret file"
    for prefix in ("id_rsa", "id_ed25519", "id_ecdsa", "id_dsa"):
        if name.startswith(prefix):
            return "key or secret file"
    return None


def is_binary(data):
    return b"\x00" in data[:8192]


def short(s):
    return s.replace("\t", " ").strip()[:110]


def scan_text(text, where, path, findings, seen):
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    for lineno, line in enumerate(text.splitlines(), 1):
        for label, rx in TEXT_RULES:
            for m in rx.finditer(line):
                sample = m.group(0)
                if label == "email address" and allowed_email(sample):
                    continue
                key = (where if not path else path, lineno, label, sample)
                if key in seen:
                    continue
                seen.add(key)
                loc = ("%s:%d" % (path, lineno)) if path else ("line %d" % lineno)
                findings.append("%s: %s: %s: %s" % (where, loc, label, short(sample)))


def read_blobs(shas):
    if not shas:
        return {}
    out = git("cat-file", "--batch", inp=("\n".join(shas) + "\n").encode("ascii"))
    blobs = {}
    pos = 0
    for sha in shas:
        nl = out.find(b"\n", pos)
        if nl < 0:
            break
        header = out[pos:nl].split()
        pos = nl + 1
        if len(header) < 3 or header[1] != b"blob":
            continue
        size = int(header[2])
        blobs[sha] = out[pos:pos + size]
        pos += size + 1
    return blobs


def main():
    findings = []
    seen_tree = set()
    seen_hist = set()

    print("Checking tracked files and git history in %s" % ROOT)

    # 1. files tracked in the working tree
    tracked = [p.decode("utf-8", "surrogateescape")
               for p in git("ls-files", "-z").split(b"\0") if p]
    for p in tracked:
        reason = file_reason(p)
        if reason:
            key = ("path", p, reason)
            if key not in seen_tree:
                seen_tree.add(key)
                findings.append("tracked file: %s: %s" % (p, reason))
        full = os.path.join(ROOT, p)
        if not os.path.isfile(full):
            continue
        try:
            with open(full, "rb") as f:
                data = f.read()
        except OSError:
            continue
        if is_binary(data):
            continue
        scan_text(data.decode("utf-8", "replace"), "tracked file", p, findings, seen_tree)

    # 2. commits: author / committer / message
    commits = git("rev-list", "--all").decode("ascii").split()
    raw = git("log", "--all", "--format=%H%x00%an%x00%ae%x00%cn%x00%ce%x00%B%x1e")
    for rec in raw.decode("utf-8", "replace").split("\x1e"):
        rec = rec.strip("\n")
        if not rec.strip():
            continue
        parts = rec.split("\x00")
        if len(parts) < 6:
            continue
        sha, an, ae, cn, ce, msg = parts[0].strip(), parts[1], parts[2], parts[3], parts[4], parts[5]
        short_sha = sha[:7]
        for role, addr in (("author", ae.strip()), ("committer", ce.strip())):
            if addr and not allowed_email(addr):
                findings.append("history commit %s: %s email: %s" % (short_sha, role, addr))
        seen_commit = set()
        for label, text in (("author name", an), ("committer name", cn), ("commit message", msg)):
            scan_text(text, "history commit %s (%s)" % (short_sha, label), "", findings, seen_commit)

    # 3. every blob in history: file names and text content
    blob_paths = {}  # blob sha -> set(paths)
    blob_commit = {}  # blob sha -> first commit that has it
    for c in commits:
        out = git("ls-tree", "-r", "-z", c)
        for entry in out.split(b"\0"):
            if not entry:
                continue
            meta, _, path = entry.partition(b"\t")
            cols = meta.split()
            if len(cols) >= 3 and cols[1] == b"blob":
                sha = cols[2].decode("ascii")
                blob_paths.setdefault(sha, set()).add(path.decode("utf-8", "surrogateescape"))
                blob_commit.setdefault(sha, c[:7])
    blobs = read_blobs(list(blob_paths))
    for sha, data in blobs.items():
        c = blob_commit[sha]
        for path in sorted(blob_paths[sha]):
            reason = file_reason(path)
            if reason:
                key = ("path", path, reason)
                if key not in seen_hist:
                    seen_hist.add(key)
                    findings.append("history commit %s: %s: %s" % (c, path, reason))
            if is_binary(data):
                continue
            scan_text(data.decode("utf-8", "replace"), "history commit " + c, path, findings, seen_hist)

    print("  tracked files: %d" % len(tracked))
    print("  commits in history: %d" % len(commits))
    print("  unique file versions in history: %d" % len(blobs))

    if findings:
        print("\nPROBLEMS FOUND (%d)\n" % len(findings))
        for line in findings[:100]:
            print("  " + line)
        if len(findings) > 100:
            print("  ... and %d more" % (len(findings) - 100))
        print("\nDo not push. Fix the files, or remove the data from history (ask for help),")
        print("then run this check again.")
        return 1

    print("\nOK: no private data found. Safe to push.")
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except Exception:
        pass
    sys.exit(main())
