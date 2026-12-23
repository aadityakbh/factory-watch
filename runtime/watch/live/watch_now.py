"""Adapt recorded action traces or explicit one-engineer output folders for the wall."""

import json
import re
from pathlib import Path

from stream_data import clean, move, number, read_frames, read_plan, rows, tick

ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "runs/data"


def recording_stamp():
    """Invalidate on edits, omissions, or file replacements, including renames."""
    paths = [
        DATA / name for name in ("checkpoint.json", "trials.json", "controls.json")
    ]
    paths.extend(sorted((DATA / "traces").glob("*.jsonl")))
    stamp = []
    for path in paths:
        info = path.stat()
        stamp.append(
            (
                path,
                info.st_dev,
                info.st_ino,
                info.st_size,
                info.st_mtime_ns,
                info.st_ctime_ns,
            )
        )
    return tuple(stamp)


def recorded():
    """Load the 68-minute comparison. A cut can have an earlier supply measurement."""
    checkpoint = json.loads((DATA / "checkpoint.json").read_bytes())
    batches = {}
    for manifest in ("trials", "controls"):
        for run in json.loads((DATA / f"{manifest}.json").read_bytes()):
            name = run["name"]
            if not re.fullmatch("[a-z0-9-]+", name):
                raise ValueError("unexpected trace name")
            if run["group"] == "tree":
                group = "Tree search · round " + name.split("-")[1]
            elif run["group"] == "preset":
                group = "Presets · " + name.split("-")[-1] + " inputs"
            else:
                group = "Controls"
            events = []
            sample = None
            with (DATA / "traces" / f"{name}.jsonl").open() as source:
                for line in source:
                    row = json.loads(line)
                    if row["event"] == "measurement":
                        sample = row
                        continue
                    point = row["position"]
                    events.append(
                        dict(
                            tick=row["raw_tick"],
                            step=row["step"],
                            action=move(row, row),
                            phase=row["event"],
                            reason=row.get("why"),
                            coords=[point["x"], point["y"]],
                        )
                    )
            batches.setdefault(group, []).append(
                dict(
                    name=name,
                    events=events,
                    measurement=sample if run["state"] == "passed" else None,
                    state=run["state"],
                    route=run["route"],
                )
            )
    return dict(
        mode="recorded",
        start=checkpoint["after_tick"],
        target=checkpoint["target_tick"],
        version=checkpoint["game_version"],
        batches=batches,
    )


def observe(folder, lane):
    """Read telemetry only. A quiet or finished folder stays visible."""
    output = folder / "profile/script-output"
    frames = read_frames(output / "decision.txt")
    route = (rows(output / "route.jsonl") or [{}])[-1]
    supply = (rows(output / "supply.jsonl") or [{}])[-1]
    gates = (rows(output / "gates.jsonl") or [{}])[-1]
    stats = {
        "Iron": supply.get("iron"),
        "Copper": supply.get("copper"),
        "Circuits": supply.get("circuits"),
        "Drills": supply.get("mining"),
    }
    if tick(gates.get("tick")) and gates["tick"] == tick(supply.get("tick")):
        stats.update(
            {"Green used": gates.get("greenUsed"), "Blue made": gates.get("blue")}
        )
    step = route.get("step")
    if type(step) is not int:
        step = None
    plan = read_plan(folder, step, step).get(step, {}) if step is not None else {}
    return dict(
        name=f"Folder {lane}",
        tick=max(
            tick(supply.get("tick")),
            tick(route.get("raw_tick")),
            frames[-1][0] if frames else 0,
        ),
        step=step,
        action=move(plan, route),
        phase=clean(route.get("event")),
        reason=clean(route.get("why")),
        frame=frames[-1][0] if frames else None,
        coords=frames[-1][3] if frames else [],
        trail=[entry[3] for entry in frames],
        sample=tick(supply.get("tick")),
        research=clean(supply.get("research")),
        progress=supply.get("progress") if number(supply.get("progress")) else None,
        stats={key: value for key, value in stats.items() if number(value)},
    )


def snapshot(folders):
    return dict(
        mode="folders",
        lanes=[observe(folder, i) for i, folder in enumerate(folders, 1)],
    )
