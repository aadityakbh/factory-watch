"""Verify recorded Factorio actions and compare how feedback affects route selection."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from factorio_search.evidence import check_files, verify_traces
from factorio_search.experiment import BATCH_SIZE, propose, replay
from factorio_search.planner import Route
from factorio_search.results import compare, summarize

DATA = Path(__file__).resolve().parent / "runs" / "data"


def describe(route: Route) -> str:
    inputs, sites, *stops = route
    return f"{inputs} inputs, {sites} furnaces | " + " > ".join(stops)


def analyze(data_dir: Path, scores: list[float] | None = None) -> dict:
    """Verify the archive first. Custom proposals cannot change recorded results."""
    check_files(data_dir)

    def read(name):
        return json.loads((data_dir / name).read_text(encoding="utf-8"))

    positions = read("stops.json")
    trials, controls = read("trials.json"), read("controls.json")
    groups = {k: [r for r in trials if r["group"] == k] for k in ("preset", "tree")}
    if len(trials) != 24 or any(len(rows) != 12 for rows in groups.values()):
        raise ValueError("Expected 12 preset and 12 search trials")
    if any(r["group"] != "control" for r in controls):
        raise ValueError("Unexpected group in follow-up trials")
    events = verify_traces(data_dir, trials + controls)
    result = replay(positions, trials)
    comparison = compare(result, trials, controls)
    return {
        "events": events,
        "trial_count": len(trials) + len(controls),
        "groups": {k: summarize(v) for k, v in groups.items()},
        **asdict(result),
        "comparison": comparison,
        "custom": propose(positions, tuple(scores)) if scores is not None else None,
    }


def report(data: dict) -> None:
    print(
        f"Checked {data['events']:,} action events from {data['trial_count']} distinct trials."
    )
    print(
        f"Reproduced all 12 search selections and scores across {data['visits']:,} visits "
        f"to {data['distinct_routes']:,} distinct plans."
    )
    print("First-batch scores:", ", ".join(f"{s:.3f}" for s in data["scores"]))
    print(
        "\nSecond batch at minute 68   Changed   Finished   Research    Green used       Iron"
    )
    labels = {
        "recorded": "Recorded feedback",
        "no_updates": "No updates",
        "equal_scores": "Equal scores",
        "research": "Research fraction",
    }
    for key, row in data["comparison"].items():
        finished = f"{row['completed']}/{row['total']}"
        metrics = (
            f"{row['mean_research_pct']:>9.3f}% {row['mean_green_used']:>13.2f} {row['mean_iron']:>10.2f}"
            if row["completed"]
            else "   No completed trials"
        )
        print(f"{labels[key]:<25}{row['changed']:>9}{finished:>11} {metrics}")
    print(
        "Changed counts route replacements versus recorded feedback. Means use completed runs."
    )
    print("A route shared by two batches uses the same observation in both.")
    print("\nRecorded first experiment (12 trials per group)")
    for group, stats in data["groups"].items():
        print(
            f"  {group:<8} {stats['completed']}/{stats['total']} completed, "
            f"best advanced circuit research {stats['best_research_pct']:.3f}%"
        )
    print(
        "\nSingle assisted checkpoint. These results do not measure rocket launch time."
    )
    if data["custom"] is not None:
        print("\nProposals from your scores (no game executed)")
        for route in data["custom"]:
            print(" ", describe(route))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--json", action="store_true", help="include the routes and their trial IDs"
    )
    parser.add_argument(
        "--scores",
        nargs=BATCH_SIZE,
        type=float,
        metavar="S",
        help="try six alternative first-batch scores from 0 to 1",
    )
    args = parser.parse_args()
    try:
        data = analyze(DATA, args.scores)
    except (KeyError, TypeError, ValueError, OSError) as error:
        parser.error(str(error))
    if args.json:
        print(json.dumps(data, indent=2, allow_nan=False))
    else:
        report(data)


if __name__ == "__main__":
    main()
