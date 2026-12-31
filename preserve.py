"""Create a new verified local snapshot. Never overwrite a previous snapshot."""
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def preserve():
    report = json.loads(Path("evidence/summary.json").read_text("utf8"))
    if (not report["passed"] or report["peak_tree_rss_mib"] > report["budget_mib"]
            or report["minimum_available_mib"] < 1024 or report["screenshots"] != 6
            or report["mixed_rtl_checks"] != 2 or report["clicks"] != 23):
        raise ValueError("Incomplete verification; do not seal this trial")
    manifest = Path("evidence/SHA256SUMS")
    inventory = {}
    for line in manifest.read_text("utf8").splitlines():
        digest, relative = line.split("  ", 1)
        path = Path(relative)
        if not path.resolve().is_relative_to(Path.cwd()) or path.is_absolute():
            raise ValueError("Unexpected snapshot path")
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Evidence changed since audit: {path}")
        inventory[relative] = digest
    inventory[manifest.as_posix()] = sha256(manifest.read_bytes()).hexdigest()
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    archive = Path(f"DI-001-{stamp}.zip")
    with ZipFile(archive, "x", ZIP_DEFLATED) as z:
        for relative in inventory:
            z.write(relative)
    with ZipFile(archive) as z:
        if z.testzip() or any(sha256(z.read(name)).hexdigest() != digest
                              for name, digest in inventory.items()):
            raise ValueError("Snapshot verification failed")
    digest = sha256(archive.read_bytes()).hexdigest()
    archive.with_suffix(".zip.sha256").write_text(f"{digest}  {archive.name}\n", "ascii")
    print(f"Verified {len(inventory)} files: {archive} {digest}")


if __name__ == "__main__":
    preserve()
