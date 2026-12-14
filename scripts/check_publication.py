"""Offline checks on Git's index, including staged blobs that differ from disk."""

import hashlib
import json
import posixpath
import re
import subprocess
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "docs/public-assets.sha256"
REQUIRED = {MANIFEST, "LICENSE", "README.md", "README.ar.md", ".gitignore"}
TEXT = {".py", ".mako", ".ini", ".toml", ".txt", ".md", ".ui", ".qss", ".yml", ".yaml"}
SPECIAL = {".gitignore", ".gitattributes", ".env.example", ".gitkeep", "LICENSE"}
PATTERNS = {
    "personal path": r"(?i:[a-z]:[\\/]+users[\\/]+|/(?:home|Users)/)\w+",
    "private key": r"-----BEGIN (?:[\w -]+ )?PRIVATE KEY-----",
    "token": r"(?:gh[oprsu]_|github_pat_|sk-proj-|xox[baprs]-)[\w-]{20,}"
    r"|(?:AKIA|ASIA)[A-Z0-9]{16}|AIza[\w-]{35}|eyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}",
    "embedded credential": r"(?i:\b[a-z][\w+.-]*://[^\s/:@]+:[^\s/@]+@|bearer +[\w.-]{16,})",
    "literal secret": r"""(?i:\b(?:password|passwd|passphrase|secret|token|api[_-]?key|"""
    r"""client[_-]?secret|private[_-]?key)["']?\s*[:=]\s*["'][^"'\r\n]{4,}["']"""
    r"""|^\s*[\w-]*(?:password|secret|token|api_key)\s*=\s*[a-z0-9_-]{12,}\s*$)""",
    "protected data": r"\$argon2(?:id|i|d)\$v=\d+\$m=|AQAAANCMnd8BFdERjHoAwE/Cl\+s",
}
CHECKS = {why: re.compile(expr, re.MULTILINE) for why, expr in PATTERNS.items()}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def index_files():
    entries = {}
    for entry in git("ls-files", "--stage", "-z").decode().split("\0"):
        if entry:
            meta, path = entry.split("\t", 1)
            mode, oid, stage = meta.split()
            if mode not in {"100644", "100755"} or stage != "0":
                raise SystemExit(
                    "Resolve conflicts or remove staged links/submodules before review."
                )
            entries[path] = oid
    return entries


def blobs(entries):
    with subprocess.Popen(
        ["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE
    ) as proc:
        for path, oid in entries.items():
            proc.stdin.write((oid + "\n").encode())
            proc.stdin.flush()
            header = proc.stdout.readline().split()
            if len(header) != 3 or header[1] != b"blob":
                raise SystemExit("Unreadable Git object")
            content = proc.stdout.read(int(header[2]))
            if proc.stdout.read(1) != b"\n":
                raise SystemExit("Incomplete Git object")
            yield path, content
        proc.stdin.close()
        if proc.wait():
            raise SystemExit("Git could not read all files")


def inspect_text(path, text, entries):
    for why, check in CHECKS.items():
        for match in check.finditer(text):
            line = text.count("\n", 0, match.start()) + 1
            print(f"{path}:{line} — review {why}")
            yield why
    if path.endswith(".md"):
        for link in re.findall(r"\]\(([^)\s]+)\)", text):
            dest = link.split("#")[0]
            if not dest or dest.startswith(("https://", "http://", "mailto:")):
                continue
            target = posixpath.normpath(posixpath.join(posixpath.dirname(path), dest))
            if target not in entries and not any(p.startswith(target + "/") for p in entries):
                print(f"{path} — missing relative link")
                yield "link"


def main():
    entries = index_files()
    if not REQUIRED <= entries.keys():
        raise SystemExit("Stage the complete project, including its documentation, before review.")
    if git("ls-files", "-ci", "--exclude-standard", "-z"):
        raise SystemExit("Ignored paths in the index. Review git ls-files -ci --exclude-standard.")
    digests = {}
    for line in git("show", ":" + MANIFEST).decode().splitlines():
        digest, path = line.split("  ", 1)
        digests[path] = digest
    if not digests.keys() <= entries.keys():
        raise SystemExit("Missing reviewed assets")
    failed = False
    for path, raw in blobs(entries):
        name = PurePosixPath(path)
        if path in digests and hashlib.sha256(raw).hexdigest() != digests[path]:
            print(f"{path} — changed asset requires review")
            failed = True
        if name.suffix in {".onnx", ".png", ".xlsx", ".csv"} and path in digests:
            continue
        if name.suffix == ".json" and path.startswith(("docs/", "assets/models/")):
            if path.endswith("-manifest.json"):
                model = json.loads(raw)
                target = "assets/models/" + model["file"]
                if target not in digests or digests[target] != model["sha256"]:
                    print(f"{path} — model digest mismatch")
                    failed = True
        elif path != MANIFEST and name.suffix not in TEXT and name.name not in SPECIAL:
            print(f"{path} — unexpected file type")
            failed = True
            continue
        if b"\0" in raw:
            print(f"{path} — unexpected binary data")
            failed = True
            continue
        try:
            findings = list(inspect_text(path, raw.decode("utf-8-sig"), entries))
            failed |= bool(findings)
        except UnicodeDecodeError:
            print(f"{path} — expected UTF-8 text")
            failed = True
    if failed:
        raise SystemExit("Review flagged files before publication. Matched values were withheld.")
    print(f"Checked {len(entries)} indexed files, including {len(digests)} reviewed assets.")


if __name__ == "__main__":
    main()
