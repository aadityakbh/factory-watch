"""Verify both historical restarts against the uninterrupted log, offline."""

import json
from pathlib import Path
from zipfile import ZipFile

from checkpoint import compare_log, require_prefix, rows

PACKET = (
    Path(__file__).resolve().parents[2]
    / "runs/replays/packets/Zaspar checkpoint tests.zip"
)
START_TICK = 751
WINDOWS = (("early", 16, 2728, 10047), ("late", 1055, 103367, 109846))


def check_segment(decisions, events, plan, ticks, steps):
    lines = decisions.splitlines()
    if len(lines) != len(ticks):
        raise ValueError("decision count differs from elapsed ticks")
    for tick, line in zip(ticks, lines):
        if int(line.partition(b" ")[0]) + START_TICK != tick:
            raise ValueError(f"missing or displaced decision at tick {tick}")
    done = [e["step"] for e in events if e["event"] == "done"]
    if done != list(steps) or events[-1]["raw_tick"] != ticks[-1]:
        raise ValueError("unexpected completed steps or end tick")
    for event in events:
        tick, step = event["raw_tick"], event["step"]
        if tick != event["tick"] + START_TICK or tick not in ticks:
            raise ValueError(f"invalid event clock at step {step}")
        if step not in steps or event["action"] != plan[step]["action"]:
            raise ValueError(f"action differs from plan at step {step}")


def verify_window(archive, part, cut, at, last):
    def log(name, filename):
        return archive.read(f"logs/{name}/{filename}")

    resume = part + "-resume"
    receipts = json.loads(archive.read("receipts.json"))
    if receipts[part]["save_sha256"] != receipts[resume]["save_sha256"]:
        raise ValueError("save receipts differ")

    plan = rows(log("continuous", "plan.jsonl"))
    before = rows(log(part, "plan.jsonl"))
    after = rows(log(resume, "plan.jsonl"))
    require_prefix(before, after, cut)
    if len(plan) != 1338 or before != plan or after != plan[: cut + 36]:
        raise ValueError("the archived test must also replay the unchanged suffix")

    messages = (
        (part, f"FORK cut {cut} tick {at}"),
        (resume, f"RESTORE at {at + 1} from {at} next {cut + 2} players 1 online 1"),
        (resume, f"Test passed at tick {last + 2}"),
    )
    for name, message in messages:
        if message.encode() not in log(name, "console.txt"):
            raise ValueError(f"missing console evidence for {message}")

    for filename in ("decision.txt", "route.jsonl"):
        compare_log(
            log("continuous", filename),
            log(part, filename),
            log(resume, filename),
            window=True,
        )

    saved = rows(log(part, "route.jsonl"))
    resumed = rows(log(resume, "route.jsonl"))
    check_segment(
        log(part, "decision.txt"),
        saved,
        plan,
        range(START_TICK, at + 1),
        range(cut + 1),
    )
    check_segment(
        log(resume, "decision.txt"),
        resumed,
        plan,
        range(at + 1, last + 1),
        range(cut + 1, cut + 36),
    )
    return saved[-1]["queue"], len(resumed)


def main():
    with ZipFile(PACKET) as archive:
        for part, cut, at, last in WINDOWS:
            queue, events = verify_window(archive, part, cut, at, last)
            print(
                f"Step {cut:,} at tick {at:,} with {queue} crafting queue entries. "
                f"Ticks {at + 1:,}–{last:,} matched across {last - at:,} decisions, "
                f"{events} events and 35 completed actions."
            )


if __name__ == "__main__":
    main()
