"""Cross-check the archived checkpoint traces against the route and trial tables."""

import hashlib
import json
import math
import re
from pathlib import Path

# Entity coordinates on this map. The travel model uses player stops instead.
FURNACES = [
    (37, -79),
    (37, -76),
    (37, -73),
    (37, -70),
    (37, -67),
    (37, -64),
    (37, -61),
    (37, -58),
    (40, -94),
    (38, -94),
    (36, -94),
    (34, -94),
    (32, -94),
    (30, -94),
    (36, -89),
    (34, -89),
    (32, -89),
    (30, -89),
    (49, -94),
    (49, -89),
    (51, -94),
    (51, -89),
    (53, -94),
    (53, -89),
]
COUNTERS = ("green_used", "iron", "engines", "sulfur", "sulfur_held")

# Controller stops an unfinished step on the first tick past this bound.
STEP_LIMIT_TICKS = 3_300


def check_files(data_dir: Path) -> None:
    """Catch missing, extra or altered data before interpreting any results."""
    lines = (data_dir / "SHA256SUMS").read_text(encoding="ascii").splitlines()
    expected = {}
    for line in lines:
        checksum, name = line.split("  ", 1)
        if name in expected or not re.fullmatch(r"[a-f0-9]{64}", checksum):
            raise ValueError(f"Invalid checksum entry for {name}")
        expected[name] = checksum
    files = {
        path.relative_to(data_dir).as_posix(): path
        for path in data_dir.rglob("*")
        if path.suffix in {".json", ".jsonl"}
    }
    differences = set(files) ^ set(expected)
    if differences or not files:
        raise ValueError(f"Archive file list differs at {sorted(differences)}")
    for name, path in files.items():
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected[name]:
            raise ValueError(f"Checksum mismatch for {name}")


def _transfer(action, item, count, x, y):
    return action, {"item": item, "count": count, "entity": {"x": x, "y": y}}


def _plan(route):
    """Expand the three route choices into the expected sequence of requests."""
    n, sites, *order = route
    if n not in range(14, 20) or sites not in (12, 14, 15, 16, 18, 20, 24):
        raise ValueError("invalid batch size or furnace count")
    blocks = {
        "steam": [_transfer("insert", "coal", 61, -26, y) for y in (41, 37, 31, 23)],
        "green": [
            _transfer("insert", item, n, x, -32)
            for x in (9, 13, 17, 21)
            for item in ("transport-belt", "inserter")
        ],
        "red": [
            _transfer("insert", item, n, x, y)
            for x in (5, 25)
            for y in (-40, -36)
            for item in ("iron-gear-wheel", "copper-plate")
        ],
        "plastic": [
            _transfer("extract", "plastic-bar", 70, 10, -84),
            _transfer("insert", "coal", 44, 10, -84),
        ],
        "sulfur": [
            ("set-recipe", {"x": 0, "y": -84, "recipe": "sulfur"}),
            _transfer("extract", "sulfur", 4, 0, -84),
        ],
        "engines": [_transfer("extract", "engine-unit", 12, x, -56) for x in (11, 14)],
        "plates": [],
    }
    if sorted(order) != sorted(blocks):
        raise ValueError("route must visit each production block once")
    base, extra = divmod(780, sites)
    for i, (x, y) in enumerate(FURNACES[:sites]):
        blocks["plates"].append(
            _transfer("insert", "coal", 6 if sites == 12 else 5, x, y)
        )
        blocks["plates"].append(
            _transfer("extract", "iron-plate", base + (i < extra), x, y)
        )
    for item, count in (
        ("inserter", 4 * n),
        ("transport-belt", 2 * n),
        ("iron-gear-wheel", 4 * n),
    ):
        yield "craft", {"item": item, "count": count}
    for block in order:
        yield from blocks[block]
    yield "research", {"technology": "chemical-science-pack"}


def _verify_one(rows, trial, checkpoint):
    if len(rows) < 2 or rows[-1]["event"] != "measurement":
        raise ValueError("expected actions followed by a measurement")
    *actions, sample = rows
    first = checkpoint["after_step"] + 1
    step, tick = first, checkpoint["after_tick"]
    target = checkpoint["target_tick"]
    plan = list(_plan(trial["route"]))
    step_started = tick
    held = 0
    for i, row in enumerate(actions, 1):
        event = row["event"]
        if row["step"] != step or step - first >= len(plan):
            raise ValueError(f"line {i} expected step {step} within the route")
        if (row["action"], row["request"]) != plan[step - first]:
            raise ValueError(f"step {step} action or request differs from route")
        if not tick < row["raw_tick"] <= target or (
            i == 1 and row["raw_tick"] != tick + 1
        ):
            raise ValueError(f"step {step} invalid raw tick")
        tick = row["raw_tick"]
        if not all(math.isfinite(row["position"][axis]) for axis in ("x", "y")):
            raise ValueError(f"step {step} invalid position")
        transfer = row["action"] in ("insert", "extract")
        if event == "blocked":
            if tick - step_started != STEP_LIMIT_TICKS + 1:
                raise ValueError(f"step {step} ended outside the recorded timeout")
        elif tick - step_started > STEP_LIMIT_TICKS:
            raise ValueError(f"step {step} continued past its time limit")
        if event == "done":
            step_started = tick
            if transfer and row.get("moved") != row["request"]["count"]:
                raise ValueError(f"step {step} transfer count differs from request")
            if row["request"].get("item") == "sulfur":
                held += row["request"]["count"]
            step += 1
        elif event in ("wait", "blocked"):
            if row.get("moved", 0) != 0 or not transfer:
                raise ValueError(f"step {step} unexpected partial transfer")
            if (event == "blocked") != (i == len(actions)):
                raise ValueError(f"step {step} unexpected {event} event")
            req = row["request"]
            short = re.fullmatch(r"short:([\w-]+):(\d+)/(\d+)", row["why"])
            if row["why"] != f"source_empty:{req['item']}" and not (
                short
                and short[1] == req["item"]
                and int(short[2]) < int(short[3]) == req["count"]
            ):
                raise ValueError(f"step {step} inconsistent shortage reason")
        else:
            raise ValueError(f"step {step} unexpected event {event!r}")

    blocked = actions[-1]["event"] == "blocked"
    if not blocked and (
        step != first + len(plan) or sample["research"] != "advanced-circuit"
    ):
        raise ValueError("incomplete route or incorrect research target")
    # A blocked trial only has the previous whole-minute production sample.
    if sample["tick"] != (tick // 3600 * 3600 if blocked else target):
        raise ValueError("incorrect measurement tick")
    if sample["sulfur_held"] != held or not 0 <= sample["research_progress"] <= 1:
        raise ValueError("invalid sulfur inventory or research progress")
    expected = dict(
        state="cut" if blocked else "passed",
        last_tick=tick,
        reason=actions[-1].get("why", ""),
        research_pct=None if blocked else 100 * sample["research_progress"],
    )
    for key in COUNTERS:
        expected[key] = None if blocked else sample[key]
    for key, value in expected.items():
        if trial[key] != value:
            raise ValueError(f"{key} expected {value!r}, found {trial[key]!r}")
    return len(actions)


def verify_traces(data_dir: Path, trials: list[dict]) -> int:
    """Return the number of action events verified, including waits and blocks."""
    label = "checkpoint.json"
    total = 0
    seen = set()
    try:
        checkpoint = json.loads((data_dir / label).read_text(encoding="utf-8"))
        if (
            checkpoint["game_version"],
            checkpoint["after_tick"],
            checkpoint["after_step"],
            checkpoint["target_tick"],
        ) != ("2.1.28", 210_757, 3712, 68 * 3600):
            raise ValueError("wrong game version, checkpoint or target tick")
        for trial in trials:
            label = trial["name"]
            if label in seen or not re.fullmatch(r"[\w-]+", label):
                raise ValueError("duplicate or invalid trial name")
            seen.add(label)
            path = data_dir / "traces" / f"{label}.jsonl"
            rows = [
                json.loads(line)
                for line in path.read_text(encoding="utf-8").splitlines()
            ]
            total += _verify_one(rows, trial, checkpoint)
    except (KeyError, ValueError, TypeError, OSError) as exc:
        raise ValueError(f"{label} — {exc}") from exc
    return total
