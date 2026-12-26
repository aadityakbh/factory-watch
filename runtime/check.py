"""Check the practice snapshot offline without starting Factorio or a model."""

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--prepared",
        action="store_true",
        help="Also check the two prepared replay inputs and all four adapter configurations.",
    )
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        parser.error("Python 3.10 or later is required.")
    runner = ROOT / "game/runner"
    if args.prepared:
        if not runner.exists():
            parser.error("--prepared requires the private game/runner directory.")
        if not shutil.which("node"):
            parser.error("--prepared requires Node.js.")
        for record in ("jehor", "zaspar"):
            if not (ROOT / "initial-practice" / f"{record}-practice.zip").is_file():
                parser.error(f"Prepare {record} with lab.py first. See README.md.")

    from evidence.finish import GAME, RELEASE, check_file, contract

    if runner.exists():
        for record in ("jehor", "zaspar"):
            contract(record)
        print("Both map definitions and 40 release files passed verification.", flush=True)
    else:
        check_file(GAME / "release.json", RELEASE)
        print(
            "Release manifest verified. Skipping map, runner and client-dependent "
            "checks because the private game/runner directory is absent.",
            flush=True,
        )
    python = (sys.executable, "-B")
    for path in (
        "checkpoints/verify.py",
        "../runs/replays/east/verify.py",
        "../runs/replays/jehor/verify.py",
        "../runs/replays/jehor/handoff/verify.py",
        "../runs/replays/jehor/sulfur/verify.py",
        "../runs/replays/zaspar/verify.py",
        "../runs/replays/zaspar/search/check_flow.py",
    ):
        run(*python, path)
    for suite in (
        "watch",
        "watch/live",
        "watch/desktop",
        "training",
        "records",
        "practice",
        "agent",
        "evidence",
        "checkpoints",
        "concurrency",  # Discovery includes the throughput and overlap measurements.
        "concurrency/rolling",
        "coordination",
        "coordination/live",
        "coordination/continuous",
    ):
        print(f"Testing {suite}", flush=True)
        run(*python, "-m", "unittest", "discover", "-s", suite)
    if shutil.which("node"):
        run("node", "--test", "watch/desktop/score-test.cjs", "watch/desktop/header-test.cjs",
            "watch/desktop/team-test.cjs")
    else:
        print("Skipped desktop card tests because Node.js is unavailable.")
    if args.prepared:
        for record in ("jehor", "zaspar"):
            for mode in ((), ("--challenge",)):
                run("node", "agent/start.mjs", record, "--check", *mode)
    print("Offline checks passed. No game or model was launched.")


if __name__ == "__main__":
    main()
