"""Check a terminal Autorio practice folder or archive without starting Factorio.

Exit codes are 0 for a corroborated practice finish, 1 for DNF and 2 for
inconsistent or missing evidence. No result qualifies for a leaderboard.
"""

import argparse
import hashlib
import json
import math
import re
import zipfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME = ROOT / "game"
RELEASE = "fadbabd25addec811066dc87251ce46053160493bc62f1e0b029bebc77a7da02"
MILESTONES = "f12c69d1b883d0333c86619f1f48ba21aabca4cb99cac09876b62b3d460ec213"
CHECKPOINT = "segments/001/checkpoint.zip"
LAUNCH = "rocket-launched"
ACTIONS = {
    "copy-ghosts",
    "build",
    "mine",
    "move",
    "rotate",
    "set-recipe",
    "launch-rocket",
    "research",
    "craft",
    "insert",
    "extract",
}
LIMITS = (
    "Checks local receipts and sampled state. No engine replay, continuous pause "
    "monitor, independent signature, or proof of sole agent control."
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def same(a, b):
    # In Python, True == 1. Keep the JSON types distinct.
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(
        b, sort_keys=True, allow_nan=False
    )


def number(value):
    require(
        type(value) in (int, float) and math.isfinite(value) and value >= 0,
        "Invalid counter",
    )
    return value


def utc(value):
    require(isinstance(value, str) and value.endswith("Z"), "Expected UTC timestamp")
    return datetime.fromisoformat(value[:-1] + "+00:00").timestamp()


def unique(fields):
    obj = dict(fields)
    require(len(obj) == len(fields), "Duplicate JSON field")
    return obj


def read(path):
    require(
        path.is_file() and path.resolve() == path, f"Missing or redirected {path.name}"
    )
    return path.read_bytes()


def load(path):
    return json.loads(read(path), object_pairs_hook=unique)


def rows(path):
    require(
        path.is_file() and path.resolve() == path, f"Missing or redirected {path.name}"
    )
    with path.open("rb") as stream:
        for line in stream:
            yield json.loads(line, object_pairs_hook=unique)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def check_file(path, digest):
    require(
        path.is_file() and path.resolve() == path, f"Missing or redirected {path.name}"
    )
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
    require(value.hexdigest() == digest, f"SHA-256 mismatch for {path.name}")


def contract(ref):
    """Use the map constants in the sealed local release, never the candidate's claims."""
    check_file(GAME / "release.json", RELEASE)
    files = load(GAME / "release.json")["files"]
    for name, digest in files.items():
        check_file(GAME / name, digest)
    source = GAME / "runner/src"
    draw = read(source / "draw.ts").decode()
    maps, _ = json.JSONDecoder().raw_decode(draw.split("export const maps=", 1)[1])
    control = re.search(r'export const controlHash="([a-f0-9]{64})"', draw).group(1)
    names = ("server.ts", "runtime.ts", "runs.ts", "benchmarks.ts")
    harness = sha(
        b"\n".join(name.encode() + b"\n" + read(source / name) for name in names)
    )
    return maps[ref], {
        "client": files["runner/factorio.py"],
        "instructions": files["runner/runs/run_template/AGENTS.md"],
        "harness": harness,
        "control_mod": control,
        "baseline_save": maps[ref]["baseline"],
    }


def locate(path):
    path = Path(path).resolve(strict=True)
    if (path / "run.json").is_file():
        return path
    if not (path / "practice.json").is_file():
        lanes = list(path.glob("test10[1-6]"))
        require(
            len(lanes) == 1, "Expected a run folder, one practice lane or one archive"
        )
        path = lanes[0]
    folders = list((path / "runs").iterdir())
    require(len(folders) == 1, "Expected exactly one practice run")
    return folders[0]


def registration(folder, run):
    lane = folder.parents[1]
    key = lane.name
    require(
        re.fullmatch(r"test10[1-6]", key)
        and folder.parent.name == "runs"
        and folder.name == run["id"]
        and not (lane / "start.json").exists(),
        "Run identity mismatch",
    )
    ref = "jehor" if key in ("test101", "test102", "test105") else "zaspar"
    role = "reference" if key in ("test105", "test106") else "challenger"
    m, hashes = contract(ref)
    meta, roster = load(lane / "practice.json"), load(lane / "roster.json")
    expected = dict(
        key=key,
        category="practice",
        reference=ref,
        role=role,
        agents=1,
        record_eligible=False,
        version="2.1.28",
        source_version=m["version"],
        target_seconds=m["target"],
        baseline_sha256=m["baseline"],
        raw_init_sha256=m["initial"],
    )
    require(
        all(same(roster[k], v) for k, v in expected.items())
        and all(same(meta[k], v) for k, v in roster.items()),
        "Invalid practice roster",
    )
    require(
        meta["release_sha256"] == RELEASE
        and meta["source_sha256"] == m["source"]
        and meta["control_mod_sha256"] == hashes["control_mod"],
        "Unrecognized release or source",
    )
    require(
        run["agent"] == "codex"
        and run["versions"]["factorio"].startswith("Version: 2.1.28 "),
        "Unexpected game version or agent",
    )
    check_file(lane / "roster.json", meta["roster_sha256"])
    stamp = load(lane / "practice-clock.json")
    check_file(lane / "practice.json", stamp["practice_sha256"])
    check_file(lane / "practice-clock.json", run["practice_sha256"])
    require(
        stamp["started_at"] == run["practice_started_at"]
        and int(stamp["start_hr_ns"]) > 0
        and re.fullmatch("[0-9a-f]{64}", stamp["actor_sha256"]),
        "Invalid registration clock",
    )
    for path in (lane / "baseline.zip", folder / "game.zip"):
        check_file(path, m["baseline"])

    if lane.parent.name == "lanes":
        specs = lane.parents[1] / "runner/benchmarks"
    else:
        require(lane.parent.name == run["id"], "Wrong archive ID")
        specs = lane.parent
    spec_path = specs / f"rocket-{key}.json"
    check_file(spec_path, meta["benchmark_sha256"])
    spec = load(spec_path)
    check_file(GAME / "milestones.json", MILESTONES)
    require(
        spec["id"] == f"rocket-{key}"
        and spec["completion"] == LAUNCH
        and same(spec["map_gen"], {"seed": m["seed"]})
        and spec["always_day"] is False
        and spec["starting_items"] == "freeplay"
        and spec["sample_seconds"] == 2
        and spec["max_seconds"] == run["max_seconds"] == 57600
        and same(spec["milestones"], load(GAME / "milestones.json")),
        "Benchmark settings changed",
    )
    for kind in (
        "automation",
        "logistic",
        "military",
        "chemical",
        "production",
        "utility",
        "space",
    ):
        name = kind + "-science-pack"
        spec["milestones"].append(
            dict(
                id="research:" + name,
                kind="research",
                name=name,
                label=kind.title() + " science research",
            )
        )
    require(
        same(spec, run["benchmark"]) and same(spec, load(folder / "benchmark.json")),
        "Run and registered benchmark differ",
    )
    hashes["benchmark"] = sha(
        json.dumps(spec, ensure_ascii=False, separators=(",", ":")).encode()
    )
    require(same(run["hashes"], hashes), "Run hashes differ from pinned inputs")
    check_file(folder / "workspace/factorio.py", hashes["client"])
    check_file(folder / "workspace/AGENTS.md", hashes["instructions"])
    return ref, m


def baseline(run, m):
    b = run["baseline"]
    bonuses = dict(
        reach_bonus=0, build_bonus=0, run_bonus=0, mine_bonus=0, craft_bonus=0
    )
    player = dict(
        stock={"burner-mining-drill": 1, "stone-furnace": 1, "wood": 1},
        reach=10,
        build=10,
        resource=2.7,
        resource_bonus=0,
        ammo=2,
        pistol=1,
        **bonuses,
    )
    setup = {k: m[k] for k in ("seed", "width", "height", "controls", "pollution")}
    setup.update(
        player=player,
        mods={"base": "2.1.28", "autorio-control": "1.0.0"},
        peaceful=False,
        evolution=True,
        expansion=True,
        practice_intro=True,
        practice_empty=True,
        character_destructible=True,
        tech_price=1,
        cliffs=40,
        always_day=False,
        freeze_daytime=False,
        **bonuses,
    )
    require(
        same(b["setup_audit"], setup),
        "Invalid starting map, mods, inventory or bonuses",
    )
    expected = dict(
        player="Autorio",
        connected=1,
        character=True,
        speed=1,
        paused=True,
        finished=False,
        continued=False,
        cheat_mode=False,
        rockets=0,
        production={},
        consumption={},
        fluids_produced={},
        fluids_consumed={},
        research={},
    )
    require(
        all(same(b[k], v) for k, v in expected.items())
        and b.get("launch_tick") is None
        and type(b["tick"]) is int
        and b["tick"] == run["baseline_tick"] >= 0,
        "Invalid initial state",
    )


def checkpoint(folder, run):
    cp = run["checkpoint"]
    require(len(run["segments"]) == 1, "Expected one uninterrupted segment")
    seg = run["segments"][0]
    start, saved, end = (
        utc(run["started_at"]),
        utc(cp["saved_at"]),
        utc(run["ended_at"]),
    )
    require(
        seg["state"] == run["state"]
        and seg["index"] == cp["segment"] == 1
        and seg["save_file"] == cp["file"] == CHECKPOINT
        and seg["start_seconds"] == 0
        and seg["started_at"] == run["started_at"]
        and seg["end_seconds"] == run["elapsed_seconds"]
        and utc(run["practice_started_at"])
        <= utc(run["created_at"])
        <= start
        <= saved
        <= end
        and start <= utc(seg["ended_at"]) <= end
        and start + number(run["elapsed_seconds"]) <= saved + 2,
        "Inconsistent segment or save timing",
    )
    require(
        cp["sha256"] != run["hashes"]["baseline_save"],
        "Final save repeats the starting state",
    )
    for path in (folder / CHECKPOINT, folder / "final.zip"):
        check_file(path, cp["sha256"])
    with zipfile.ZipFile(folder / "final.zip") as z:
        require(
            any(n.startswith("autorio-final/level.dat") for n in z.namelist())
            and z.testzip() is None,
            "Incomplete final save",
        )


def action_log(folder, run):
    pending, seen, launches = {}, set(), []
    counts = dict(submitted=0, completed=0, failed=0, cancelled=0, partial_failures=0)
    previous, saved = utc(run["started_at"]), utc(run["checkpoint"]["saved_at"])
    for row in rows(folder / "jobs.jsonl"):
        key, action = row["job_id"], row["action"]
        require(
            isinstance(key, str) and key and action in ACTIONS, "Unknown job or action"
        )
        now = utc(row["at"])
        require(previous <= now <= saved, "Job outside of run or out of order")
        previous = now
        if row["phase"] == "submitted":
            require(
                key not in seen
                and row["status"] == "queued"
                and not row["results"]
                and utc(run["started_at"]) <= utc(row["created_at"]) <= now,
                "Invalid submitted job",
            )
            seen.add(key)
            pending[key] = row
            counts["submitted"] += 1
            continue
        require(row["phase"] == "finished" and key in pending, "Unpaired job receipt")
        before = pending.pop(key)
        require(
            all(
                same(before[k], row[k])
                for k in ("payload", "action", "created_at", "idempotency_key")
            )
            and utc(before["at"]) <= utc(row["completed_at"]) <= now,
            "Changed job or time",
        )
        status = row["status"]
        require(
            status in ("completed", "failed", "cancelled"),
            "Job lacks a final disposition",
        )
        counts[status] += 1
        counts["partial_failures"] += sum(
            isinstance(r, dict) and r.get("ok") is False for r in row["results"]
        )
        if action != "launch-rocket" or status != "completed":
            continue
        targets = row["payload"]["targets"]
        require(
            len(targets) == len(row["results"])
            and utc(before["at"]) <= utc(row["started_at"]) <= utc(row["completed_at"]),
            "Invalid launch job",
        )
        for target, result in zip(targets, row["results"]):
            if (
                result.get("ok") is True
                and result.get("launch_initiated") is True
                and result.get("name") == "rocket-silo"
                and not row["cancel_requested"]
                and not row["error"]
                and not result.get("error")
                and all(
                    type(target[k]) in (int, float)
                    and math.isfinite(target[k])
                    and same(target[k], result[k])
                    for k in ("x", "y")
                )
            ):
                launches.append((now, key))
    require(
        not pending and same(counts, run["actions"]),
        "Job ledger incomplete or inconsistent",
    )
    return launches


def samples(folder, run):
    zero, start = utc(run["practice_started_at"]), utc(run["started_at"])
    previous = [start, 0, 0, 0, run["baseline_tick"]]
    last, first_rocket, launch_tick = None, None, None
    hits, entries = {}, []
    longest = 0
    for row in rows(folder / "telemetry.jsonl"):
        now = utc(row["observed_at"])
        active, process, full = (
            number(row[k])
            for k in ("wall_seconds", "process_wall_seconds", "practice_wall_seconds")
        )
        tick = row["tick"]
        current = [now, active, process, full, tick]
        require(
            type(tick) is int
            and all(a >= b for a, b in zip(current, previous))
            and active <= process <= full
            and abs(now - start - active) <= 2
            and abs(now - zero - full) <= 2
            and row["game_ticks"] == tick - run["baseline_tick"]
            and row["game_ticks"] <= 60 * (active + 2),
            "Invalid clock, tick rate or elapsed time",
        )
        longest = max(longest, now - previous[0])
        require(
            row["paused"] is False
            and row["continued"] is False
            and row["cheat_mode"] is False
            and same(row["connected"], 1)
            and row["player"] == "Autorio"
            and same(row["speed"], 1)
            and (
                row["character"] is True
                or (
                    row["character"] is False
                    and row.get("respawning") is True
                    and type(row["ticks_to_respawn"]) is int
                    and row["ticks_to_respawn"] > 0
                )
            ),
            "Paused, continued, disconnected or modified gameplay",
        )
        require(
            type(row["rockets"]) is int
            and row["rockets"] >= 0
            and type(row["finished"]) is bool,
            "Invalid rocket count or victory flag",
        )
        event = row.get("launch_tick")
        if event is not None:
            require(
                type(event) is int
                and run["baseline_tick"] < event <= tick
                and (
                    previous[4] <= event
                    if launch_tick is None
                    else launch_tick == event
                ),
                "Invalid or backdated launch tick",
            )
            launch_tick = event
        else:
            require(launch_tick is None, "Rocket event disappeared")
        previous = current
        if event is not None or row["rockets"] > 0 or row["finished"]:
            first_rocket = first_rocket or now
        won = row["finished"] and row["rockets"] > 0 and event is not None
        require(LAUNCH not in hits, "Samples after claimed victory")
        for milestone in run["benchmark"]["milestones"]:
            key, kind, name = milestone["id"], milestone["kind"], milestone.get("name")
            if key in hits:
                continue
            if (
                (kind == "rockets" and won)
                or (kind == "research" and row["research"].get(name) is True)
                or (
                    kind == "production"
                    and row["production"].get(name, 0) >= milestone["count"]
                )
            ):
                hits[key] = {
                    k: row[k] for k in ("wall_seconds", "game_ticks", "observed_at")
                }
                entries.append({**milestone, **hits[key]})
        last = row
    require(
        last is not None and same(hits, run["milestones"]),
        "Missing samples or incorrect milestones",
    )
    ledger = folder / "milestones.jsonl"
    recorded = list(rows(ledger)) if entries or ledger.exists() else []
    require(same(entries, recorded), "Milestone ledger mismatch")
    extras = {
        "observed_at",
        "wall_seconds",
        "game_ticks",
        "production_per_game_minute",
        "practice_wall_seconds",
        "process_wall_seconds",
    }
    require(
        same({k: v for k, v in last.items() if k not in extras}, run["latest"])
        and last["practice_wall_seconds"] == run["practice_wall_seconds"]
        and last["wall_seconds"] <= run["elapsed_seconds"]
        and previous[0] <= utc(run["checkpoint"]["saved_at"]),
        "Final sample mismatch",
    )
    elapsed = max(previous[0] - zero, last["practice_wall_seconds"])
    return elapsed, first_rocket, longest


def audit(path):
    folder = locate(path)
    run = load(folder / "run.json")
    require(
        run["state"] in ("completed", "failed", "stopped", "timed_out"),
        "Run is not finalized",
    )
    ref, m = registration(folder, run)
    baseline(run, m)
    checkpoint(folder, run)
    launches = action_log(folder, run)
    elapsed, first_rocket, longest = samples(folder, run)
    won = run["state"] == "completed"
    require(
        won == (LAUNCH in run["milestones"]), "Run state disagrees with sampled victory"
    )
    accepted = next(
        (key for at, key in launches if first_rocket and at <= first_rocket), None
    )
    if won:
        require(
            accepted and run["latest"]["research"].get("rocket-silo") is True,
            "Missing successful player launch before rocket event or missing silo research",
        )
    return dict(
        status="verified_practice_finish" if won else "dnf",
        record_eligible=False,
        run_id=run["id"],
        state=run["state"],
        reference=ref,
        target_seconds=m["target"],
        verified_finish=won,
        beat_practice_target=won and elapsed < m["target"],
        seconds_to_observed_victory=elapsed if won else None,
        last_sample_seconds=elapsed,
        setup_seconds=round(
            utc(run["started_at"]) - utc(run["practice_started_at"]), 3
        ),
        largest_sample_gap_seconds=round(longest, 3),
        launch_job=accepted,
        checkpoint_sha256=run["checkpoint"]["sha256"],
        limits=LIMITS,
    )


def check(path):
    try:
        return audit(path)
    except (
        ValueError,
        KeyError,
        TypeError,
        IndexError,
        OSError,
        OverflowError,
        AttributeError,
        zipfile.BadZipFile,
        RuntimeError,
    ) as exc:
        return dict(
            status="invalid",
            verified_finish=False,
            record_eligible=False,
            reason=str(exc),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    result = check(parser.parse_args().path)
    print(json.dumps(result, indent=2))
    raise SystemExit(
        {"verified_practice_finish": 0, "dnf": 1, "invalid": 2}[result["status"]]
    )
