"""Verify the archived experiments in isolated temporary folders without starting Factorio."""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

FILES = {
    "Factory capacity.zip": "4a0187b68725c991f2edc2d213662fbc8ebf8af4ec32ee0d44d0fff136106811",
    "Industry trials.zip": "81d86abc64291c2f9f897ff5db10ba2a7dad7c8ad5f99a6618ae311706fcb1cf",
    "Lab replay logs.zip": "9efa120cb825235492a4e0490050e3696046f4344d9a02dfa71667f118074f5a",
    "Opening search.zip": "30b330c18b815b11f24dae728f924add020d72f28eb25c9d4445fd4246b2b4ad",
    "Zaspar checkpoint tests.zip": "9198106d0d091c28949293ddf79f99de4aa0e015695718b33aeef7c17367462c",
    "Opening replay.html": "d0eba983cdc89a95ceed5c76515d1872ff6aa7829661d86b96c8241f8a7a3453",
    "Opening runs.html": "c43f00d121defe2c158ced1c1ac6f526480b155025d619b531ced45141dd4114",
}


def run(folder: Path, script: str, *args: str) -> str:
    return subprocess.check_output(
        [sys.executable, "-E", "-B", script, *args], cwd=folder, text=True
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="also regenerate opening proposals and compile the C++17 production model",
    )
    rebuild = parser.parse_args().rebuild
    for name, digest in FILES.items():
        if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
            raise ValueError(f"{name} has changed")
    print("Five archives and two offline displays match their recorded hashes.")
    print(run(HERE / "launch", "check_launch.py"), end="")
    scripts = {
        "Opening search.zip": "verify.py",
        "Zaspar checkpoint tests.zip": "check.py",
        "Industry trials.zip": "audit.py",
        "Lab replay logs.zip": "check_furnaces.py",
    }
    if rebuild:
        scripts["Factory capacity.zip"] = "Factory capacity/build.py"
    for name, script in scripts.items():
        print(f"\n{name}", flush=True)
        with tempfile.TemporaryDirectory() as scratch:
            folder = Path(scratch)
            with zipfile.ZipFile(HERE / name) as archive:
                archive.extractall(folder)
            if name == "Opening search.zip":
                if rebuild:
                    result = run(folder, "reproduce.py", "--quick").splitlines()
                    print(result[0], result[-1])
                else:
                    print(run(folder, script).splitlines()[0])
            elif name == "Factory capacity.zip":
                print(*run(folder, script).splitlines()[-2:], sep="\n")
            else:
                print(run(folder, script), end="")
            if name == "Industry trials.zip":
                recorded = json.loads((folder / "allocation.json").read_bytes())
                if json.loads(run(folder, "allocation.py")) != recorded:
                    raise ValueError(
                        "Assembly allocation differs from the recorded result"
                    )
                print("Assembly allocation matched.")


if __name__ == "__main__":
    main()
