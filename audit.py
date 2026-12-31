"""Summarize a trial or verify the DI-001 publication without rewriting evidence."""
import argparse
import csv
import hashlib
import json
import re
import subprocess
from pathlib import Path

OUT = Path("evidence")
MANIFEST = OUT / "SHA256SUMS"

# Explicit inventory: never sweep arbitrary uploads, local logs or caches into a release.
PUBLIC = {
    ".gitattributes", ".gitignore", ".github/workflows/di-001.yml", "README.md",
    "app.py", "audit.py", "document.py", "limits.py", "offline.py", "preserve.py",
    "verify.py", "requirements.in", "requirements.lock", "tests/ingestion/test_document.py",
    "fixtures/build.py", "fixtures/gold.json",
    *(f"fixtures/DEV-{i:03}.pdf" for i in range(1, 4)),
    *(f"evidence/DEV-{i:03}-p{p}.png" for i in range(1, 4) for p in (1, 2)),
    *(f"evidence/{name}" for name in (
        "acceptance.md", "browser.json", "environment.json", "initial-review.md",
        "memory.csv", "review-disposition.md", "run.log", "summary.json", "tests.xml",
    )),
}


def publication_manifest():
    rows = []
    for name in sorted(PUBLIC):
        path = Path(name)
        if path.is_symlink() or not path.resolve().is_relative_to(Path.cwd()):
            raise SystemExit(f"Unexpected publication path: {name}")
        data = path.read_bytes()
        if path.suffix not in {".pdf", ".png"}:
            text = data.decode("utf8").replace("\\", "/")
            private = re.search(r'(?i)\b[a-z]:/|/(?:users|home|tmp|private/var)/|'
                                r'(?:github_pat_|ghp_)[a-z0-9_]{16,}', text)
            if private or (path.suffix == ".xml" and "hostname=" in text):
                raise SystemExit(f"Review private metadata in {name}")
        rows.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
    return "".join(rows).encode()


def check():
    tracked = set(subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0")[:-1])
    unexpected = tracked ^ (PUBLIC | {MANIFEST.as_posix()})
    if unexpected:
        raise SystemExit(f"Publication inventory differs: {sorted(unexpected)}")
    if MANIFEST.read_bytes() != publication_manifest():
        raise SystemExit("Publication checksums differ; review the diff before updating.")
    print(f"Verified {len(PUBLIC)} checksums and {len(tracked)} tracked paths.")


def summarize():
    rows = list(csv.DictReader((OUT / "memory.csv").open(encoding="ascii")))
    report = json.loads((OUT / "browser.json").read_text("utf8"))
    peak = max(int(row["rss"]) for row in rows)
    low = min(int(row["available"]) for row in rows)
    report.update(
        initial_available_mib=int(rows[0]["available"]) / 2**20,
        minimum_available_mib=low / 2**20,
        peak_tree_rss_mib=peak / 2**20,
        memory_samples=len(rows),
        budget_mib=int(rows[0]["budget"]) / 2**20,
        preflight_allowance_mib=int(rows[0]["allowance"]) / 2**20,
        screenshots=len(list(OUT.glob("DEV-*-p*.png"))),
    )
    result = json.dumps(report, indent=2)
    print(result)
    (OUT / "summary.json").write_text(result, "utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="Check the tracked release and hashes")
    modes.add_argument("--manifest", action="store_true", help="Refresh only SHA256SUMS")
    args = parser.parse_args()
    if args.check:
        check()
    else:
        if not args.manifest:
            summarize()
        MANIFEST.write_bytes(publication_manifest())
