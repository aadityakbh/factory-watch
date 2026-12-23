"""Refresh the offline report from the archived snapshot and search replay.

Run as python3 -m analysis.swarm.build from the repository root. The report
keeps its data inline so it works on file URLs without a server or packages.
"""

import argparse
import json
from pathlib import Path

from replay import DATA, analyze

HERE = Path(__file__).resolve().parent
START = '<script type="application/json" id="snapshot">'


def render(page: str) -> str:
    if page.count(START) != 1:
        raise ValueError("Expected one embedded snapshot")
    before, block = page.split(START)
    _, end, after = block.partition("</script>")
    if not end:
        raise ValueError("Unclosed embedded snapshot")

    snapshot = json.loads((HERE / "snapshot.json").read_text(encoding="utf-8"))
    snapshot["matched"] = json.loads(
        (HERE / "comparisons.json").read_text(encoding="utf-8")
    )
    if snapshot["matched"]["as_of"] != snapshot["captured_at"]:
        raise ValueError("Comparisons and snapshot have different cutoff dates")
    replay = analyze(DATA)
    snapshot["experiment"] = {
        key: replay[key] for key in ("comparison", "trial_count", "events")
    }
    payload = json.dumps(snapshot, indent=2, allow_nan=False).replace("<", r"\u003c")
    return before + START + "\n" + payload + "\n" + end + after


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail on stale data")
    args = parser.parse_args()
    report = HERE / "index.html"
    page = report.read_text(encoding="utf-8")
    updated = render(page)
    if page == updated:
        print("Embedded swarm snapshot and search results match the source files.")
    elif args.check:
        parser.error("Outdated report. Run python3 -m analysis.swarm.build")
    else:
        report.write_text(updated, encoding="utf-8")
        print("Updated the embedded data in analysis/swarm/index.html")


if __name__ == "__main__":
    main()
