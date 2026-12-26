"""Replay selected campaign checks against temporary, uncompressed copies."""
import argparse
import gzip
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CHECKS = {
    "cycle": "verify_cycle.py",
    "transport": "verify_transport.py",
    "lines": "verify-line.py",
    "grenades": "verify.py",
    "checkpoint": "verify.py",
    "steam": "verify.py",
}


def check(name):
    source = ROOT / name
    print(f"Checking {name}", flush=True)
    with tempfile.TemporaryDirectory(prefix="factory-watch-") as tmp:
        for path in sorted(source.rglob("*")):
            if not path.is_file() or "__pycache__" in path.parts:
                continue
            target = Path(tmp) / path.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            # The transport verifier reads its original compressed plan directly.
            if path.suffix == ".gz" and path.name != "anvil.jsonl.gz":
                with gzip.open(path, "rb") as src, target.with_suffix("").open("xb") as dst:
                    shutil.copyfileobj(src, dst)
            else:
                shutil.copyfile(path, target)
        subprocess.run([sys.executable, "-E", "-s", "-B", CHECKS[name]], cwd=tmp, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("studies", nargs="*", metavar="STUDY", help=", ".join(CHECKS))
    names = parser.parse_args().studies or list(CHECKS)
    for item in names:
        if item not in CHECKS:
            parser.error(f"Unknown study {item!r}. Choose from {', '.join(CHECKS)}.")
    for item in names:
        check(item)
    print(f"Verified {len(names)} campaign studies.")
