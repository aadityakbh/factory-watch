#!/usr/bin/env python3
"""Prepare, verify, or launch one isolated practice run on a record map."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PY = [sys.executable, "-B"]


def run(*cmd):
    subprocess.run(cmd, check=True, cwd=ROOT)


def assemble(name, source):
    if sys.version_info < (3, 10):
        raise SystemExit("Use Python 3.10 or later to prepare records.")
    from practice.prepare import prepare

    with tempfile.TemporaryDirectory() as td:
        evidence = prepare(name, source, Path(td))
        new = Path(evidence["output"])
        dest = ROOT / "initial-practice" / new.name
        dest.parent.mkdir(exist_ok=True)
        if dest.exists():
            if new.read_bytes() != dest.read_bytes():
                raise SystemExit(
                    "Existing practice save differs. Use a clean checkout."
                )
        else:
            with dest.open("xb") as target:
                target.write(new.read_bytes())
        evidence["output"] = dest.name
    run(*PY, "records/export.py", name, source, "--out", "generated")
    run(
        *PY,
        "agent/route.py",
        "compile",
        name,
        "generated/wr_" + name + "_actions.csv",
        "generated/" + name + ".jsonl",
    )
    run(*PY, "records/guide.py", name, "--out", "generated/guide_" + name + ".jsonl")
    if name == "zaspar":
        run(*PY, "agent/opening.py")
    (ROOT / "generated" / (name + "-setup.json")).write_text(
        json.dumps(evidence, indent=2) + "\n"
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", choices=["jehor", "zaspar"])
    p.add_argument("source", type=Path, help="original unmodified replay ZIP")
    p.add_argument(
        "--play",
        action="store_true",
        help="launch one timed practice game and a Codex agent on macOS",
    )
    p.add_argument(
        "--challenge",
        action="store_true",
        help="Let the agent optimize the sequence instead of following it closely.",
    )
    a = p.parse_args()
    mode = ["--challenge"] if a.challenge else []
    runner = ROOT / "game/runner"
    if a.play and not runner.exists():
        p.error("--play requires the private game/runner directory.")
    assemble(a.record, a.source.resolve())
    if not runner.exists():
        print("Prepared offline. The adapter check requires the private game/runner directory.")
        return
    if not shutil.which("node"):
        if a.play:
            raise SystemExit("Install Node.js to launch.")
        print("Prepared offline. Install Node.js to run the additional adapter check.")
        return
    run("node", "agent/start.mjs", a.record, "--check", *mode)
    if not a.play:
        return
    if sys.platform != "darwin":
        raise SystemExit("Live runner requires macOS.")
    cli = os.environ.get("PRACTICE_CLI") or shutil.which("codex")
    if not cli:
        raise SystemExit("Set PRACTICE_CLI to a signed-in Codex CLI executable.")
    os.environ["PRACTICE_CLI"] = str(Path(cli).resolve())
    run(os.environ["PRACTICE_CLI"], "login", "status")
    run("node", "agent/start.mjs", a.record, "--play", *mode)


if __name__ == "__main__":
    main()
