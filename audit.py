"""Summarize a completed verification run and fingerprint its artifacts."""
import csv
import hashlib
import json
from pathlib import Path

OUT = Path("evidence")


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
    paths = [*Path(".").glob("*.py"), *Path(".").glob("requirements.*"),
             *Path(".").glob("*.md"), *Path("tests").rglob("*.py"),
             *Path("fixtures").glob("*.*"), *OUT.glob("*.*")]
    manifest = OUT / "SHA256SUMS"
    with manifest.open("w", encoding="utf8") as f:
        for path in sorted(paths):
            if path.is_file() and path != manifest:
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                f.write(f"{digest}  {path.as_posix()}\n")


if __name__ == "__main__":
    summarize()
