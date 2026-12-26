"""Verify the recorded Factory Watch experiments without starting a game."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent


def run(*args, folder="."):
    print(f"\n[{folder}] python3 -B {' '.join(args)}", flush=True)
    subprocess.run([sys.executable, "-E", "-B", *args], cwd=ROOT / folder, check=True)


def main():
    if sys.version_info < (3, 10):
        raise SystemExit("Use Python 3.10 or newer.")
    run("replay.py")
    run("-m", "unittest", "-q")
    run("-m", "analysis.swarm.build", "--check")
    run("runtime/check.py")
    run("runs/replays/packets/verify.py")
    run("work/phases/all_checks.py", folder="analysis/phases")
    run("work/practice/feedback.py", folder="analysis/phases")
    for suite in ("work/practice", "work/grading"):
        run("-m", "unittest", "discover", "-s", suite, folder="analysis/phases")
    for check in ("check", "check_pickups", "check_clock"):
        run("-I", f"control/{check}.py", folder="analysis/preflight")
    run("analysis/campaign/verify.py")
    print("\nOffline verification completed. See individual suites for optional skips.")


if __name__ == "__main__":
    main()
