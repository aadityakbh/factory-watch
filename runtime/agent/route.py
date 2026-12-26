"""Recorded practice plan and normal API receipts. Safe to import offline."""

import csv
import hashlib
import itertools
import json
import math
import time
from functools import lru_cache
from pathlib import Path

KINDS = {
    "build",
    "craft",
    "begin_mining",
    "fast_entity_transfer",
    "fast_entity_split",
    "drop_item",
    "set_recipe",
    "start_research",
    "launch_rocket",
    "rotate_entity",
    "use_item",
    "paste_entity_settings",
    "cancel_research",
    "cancel_craft",
}
FIELDS = (
    "input_no",
    "tick",
    "replay_byte",
    "action",
    "subject",
    "x",
    "y",
    "direction",
    "count",
    "build_mode",
    "item_basis",
    "position_basis",
    "remote",
    "unresolved",
)
MARKS = {"zaspar": (120993, 425557, 2404836), "jehor": (85450, 368453, 1591232)}
ACTIONS = {
    "build",
    "mine",
    "move",
    "craft",
    "research",
    "insert",
    "extract",
    "set-recipe",
    "rotate",
    "launch-rocket",
}


def compile_route(record, csv_file, destination):
    """Preserve input IDs and order. Strip any unused or final-state fields."""
    dest = Path(destination)
    names = []
    with Path(csv_file).open(newline="") as source:
        launch = []
        for seq, row in enumerate(csv.DictReader(source), 1):
            if int(row["input_no"]) != seq:
                raise ValueError("input sequence mismatch")
            if row["action"] == "launch_rocket":
                launch.append((int(row["tick"]), int(row["replay_byte"])))
            if row["action"] in KINDS or row["kind"] in (
                "research",
                "recipe",
                "build",
                "craft",
            ):
                item = {k: row[k] for k in FIELDS if row.get(k)}
                for k, cast in [
                    ("input_no", int),
                    ("tick", int),
                    ("replay_byte", int),
                    ("x", float),
                    ("y", float),
                ]:
                    if k in item:
                        item[k] = cast(item[k])
                names.append(item)
    if (seq, *launch[0]) != MARKS[record] or len(launch) != 1:
        raise ValueError("wrong record or incomplete launch index")
    payload = "".join(
        json.dumps(r, separators=(",", ":")) + "\n" for r in names
    ).encode()
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_bytes(payload)
    return len(names), hashlib.sha256(payload).hexdigest()


def rows(start=0):
    with Path("route.jsonl").open() as stream:
        for line in stream:
            row = json.loads(line)
            if row["input_no"] >= start:
                yield row


def peek(start=0, count=12):
    for r in itertools.islice(rows(start), count):
        print(
            r["input_no"],
            r["tick"],
            r["action"],
            r.get("subject", "?"),
            r.get("x", ""),
            r.get("y", ""),
            r.get("direction", ""),
            r.get("count", ""),
        )


def log(data):
    with Path("links.jsonl").open("a", encoding="utf8") as f:
        f.write(json.dumps({"time": time.time(), **data}, separators=(",", ":")) + "\n")


def inventory_counts(observation):
    """Load the player client only for operations that need live inventory data."""
    from factorio import inventory_counts as count_items

    return count_items(observation)


def confirmed(job, payload):
    from factorio import action_job_ok

    if not action_job_ok(job):
        return False
    if job.get("action") in ("insert", "extract") and type(payload.get("count")) is int:
        return sum(r["inserted"] for r in job["results"]) == payload["count"]
    if job.get("action") == "craft":
        return sum(r.get("queued", 0) for r in job["results"]) == payload["count"]
    return True


def await_mining(client, job, target=None):
    """A single inferred mine can miss the rock or get stuck behind new machines."""
    previous = None
    unchanged = 0
    current = job
    checks = 2
    while True:
        try:
            return client.wait_for_job(job["job_id"], initial=current, timeout=6.0)
        except TimeoutError:
            current = client.job_status(job["job_id"])
            if current["status"] not in ("queued", "running"):
                return current
            if current["status"] == "queued":
                previous = None
                unchanged = 0
                continue
            obs = client.observe_player()["data"]["player"]
            position = (obs["x"], obs["y"])
            unchanged = unchanged + 1 if previous == position else 0
            previous = position
            if unchanged == 2 and target:
                # Mining a huge rock took 362 game ticks after walking in two
                # prior runs. At 15 UPS that is over 24 wall seconds in place.
                tile = {k: target[k] for k in ("x", "y")}
                seen = client.observe_entities([tile])
                rows = seen.get("data", {}).get("results", [])
                if (
                    seen.get("ok")
                    and not seen.get("truncated")
                    and len(rows) == 1
                    and rows[0].get("ok")
                    and rows[0].get("name") == "huge-rock"
                ):
                    checks = 6
                    log(
                        dict(
                            stage="mining-grace",
                            job_id=job["job_id"],
                            why="Still mining a visible huge rock. Allow for slow game updates.",
                        )
                    )
            if unchanged >= checks:
                # Cancel only our current single-target job. Always wait for a terminal receipt.
                client.job_cancel(job["job_id"])
                log(
                    {
                        "stage": "cancel-request",
                        "job_id": job["job_id"],
                        "why": f"Single mine pending at the same position across {checks} six-second checks",
                    }
                )
                return client.wait_for_job(job["job_id"])


@lru_cache(maxsize=1)
def nonphysical_builds():
    # Each player workspace holds one frozen plan. Shift/ghost markers can
    # reserve future sites. Never translate one directly into a real machine.
    return frozenset(
        r["input_no"]
        for r in rows()
        if r["action"] == "build" and r.get("build_mode") != "normal"
    )


def act(client, ids, action, payload, why, *, attempt=1):
    """One job, mapped to the recorded source IDs. Never mark queueing as production."""
    if isinstance(ids, int):
        ids = [ids]
    if (
        action not in ACTIONS
        or not why
        or not all(type(i) is int and i > 0 for i in ids)
    ):
        raise ValueError("expected an ordinary action, numeric inputs and a reason")
    if action == "build" and any(i in nonphysical_builds() for i in ids):
        raise ValueError(
            "Non-normal placement in batch. Split it and log the marker as unissued."
        )
    key = (
        "route-"
        + hashlib.sha256(
            json.dumps([ids, action, payload, attempt], sort_keys=True).encode()
        ).hexdigest()[:28]
    )
    job = client.submit_action(action, payload, detach=True, idempotency_key=key)
    entry = {
        "inputs": ids,
        "job_id": job["job_id"],
        "action": action,
        "why": why,
        "attempt": attempt,
    }
    log(dict(entry, stage="submitted"))
    if action == "mine" and len(payload.get("targets", [])) == 1:
        done = await_mining(client, job, payload["targets"][0])
    else:
        done = client.wait_for_job(job["job_id"], initial=job)
    log(
        dict(
            entry,
            stage="finished",
            ok=confirmed(done, payload),
            results=done.get("results", []),
            status=done.get("status"),
        )
    )
    return done


def tile(r):
    return {k: math.floor(r[k]) for k in ("x", "y")}


def opening(client, record):
    """Execute the opening only until uncertainty. The adaptive agent takes over in-place."""
    from factorio import inventory_counts

    cutoff = {"jehor": 237, "zaspar": 333}[record]
    first = list(itertools.takewhile(lambda r: r["input_no"] < cutoff, rows()))
    seen = set()

    def key(r):
        if r["action"] == "drop_item":
            return ("fuel", *tile(r).values())
        if r["action"] == "craft" and r.get("subject") == "iron-gear-wheel":
            return ("gears",)
        return (r["input_no"],)

    for _, group in itertools.groupby(first, key):
        batch = list(group)
        r = batch[0]
        ids = [e["input_no"] for e in batch]
        no = ids[0]
        kind = r["action"]
        if kind == "fast_entity_transfer":
            pos = tile(r)
            if tuple(pos.values()) in seen:
                log(
                    dict(
                        inputs=ids,
                        stage="unissued",
                        why="Repeat salvage request at same wreck",
                    )
                )
                continue
            seen.add(tuple(pos.values()))
            item = (
                "firearm-magazine" if record == "zaspar" and no == 32 else "iron-plate"
            )
            action = "extract"
            payload = {"entity": pos, "item": item, "count": "all"}
            why = "Inferred wreck pickup. Check the actual amount."
        elif kind == "craft":
            item = r["subject"]
            count = len(ids)
            if item == "stone-furnace" and r["count"] == "max":
                stock = inventory_counts(client.observe_player())
                count = stock.get("stone", 0) // 5
                if not count:
                    return no, "No stone available to craft furnaces"
            if item not in ("stone-furnace", "iron-gear-wheel"):
                return no, "Review recipe"
            action = "craft"
            payload = {"item": item, "count": count}
            why = "Recorded hand craft. Use actual stock for craft-all."
        elif kind == "begin_mining":
            action = "mine"
            payload = {"targets": [tile(r)]}
            why = "Mine the rock selected at the recorded click"
        elif kind == "build" and r.get("subject") in (
            "stone-furnace",
            "burner-mining-drill",
        ):
            entity = {
                "name": r["subject"],
                "anchor": {"x": int(r["x"]) - 1, "y": int(r["y"]) - 1},
                "direction": int(r["direction"]),
            }
            if r.get("build_mode") != "normal":
                return no, "Review placement mode without building"
            client.observe_placement([entity])
            action = "build"
            payload = {"entities": [entity]}
            why = "First iron pair, recorded center converted to a 2x2 top left anchor"
        elif kind == "drop_item":
            action = "insert"
            payload = {"entity": tile(r), "item": "coal", "count": len(ids)}
            why = "Infer first fuel from single-item drops"
        else:
            return no, "Review unsupported command"
        done = act(client, ids, action, payload, why)
        if not confirmed(done, payload):
            if (
                record == "zaspar"
                and no == 51
                and any(
                    x.get("error") == "source_empty" for x in done.get("results", [])
                )
            ):
                continue
            return no, "Verify failed or partial result before resuming"
    return (
        cutoff,
        "Opening submitted. Verify production and continue with the next rock.",
    )


def advance(client, start, stop=10**9):
    """Zaspar first 10m. Stop on unresolved inputs. Return control to the adaptive player."""
    from factorio import inventory_counts

    last_craft = None
    for raw in Path("opening.jsonl").read_text().splitlines():
        r = json.loads(raw)
        i = r["input_no"]
        if i < start:
            continue
        if i > stop:
            return i, "Requested stop"
        if r.get("skip"):
            log(dict(inputs=[i], stage="unissued", why=r["skip"]))
            continue
        action, p = r["action"], r["payload"]
        if r["confidence"] == "hole":
            mode = r.get("driver_can_resolve")
            stock = inventory_counts(client.observe_player())
            if mode == "craft-max" and p.get("item") == "stone-furnace":
                count = stock.get("stone", 0) // 5
            elif mode == "insert-held":
                count = min(stock.get(p["item"], 0), r.get("resolve_cap", 50))
            else:
                return i, r
            if count <= 0:
                if (
                    i == 578
                    and last_craft == (577, "stone-furnace")
                    and mode == "craft-max"
                ):
                    log(
                        dict(
                            inputs=[i],
                            stage="unissued",
                            why="Immediate duplicate craft-all with no stone left",
                        )
                    )
                    continue
                return i, "No stock, review the actual state"
            p = dict(p, count=count)
        if action not in ACTIONS:
            return i, r
        if i == 397:
            for attempt in range(1, 9):
                if inventory_counts(client.observe_player()).get("iron-plate", 0) >= 3:
                    break
                time.sleep(0.45)
                act(
                    client,
                    [],
                    "extract",
                    {
                        "entity": {"x": 26, "y": -75},
                        "item": "iron-plate",
                        "count": "all",
                    },
                    "Recovery for 397, wait for the first smelted plate",
                    attempt=attempt,
                )
            if inventory_counts(client.observe_player()).get("iron-plate", 0) < 3:
                return i, "Need 3 accessible iron plates to craft the second drill"
        if (
            action == "build"
            and last_craft
            and last_craft[1] == p["entities"][0]["name"]
        ):
            # A craft receipt only means the queue accepted the order.
            # Observe completion without placing a duplicate order.
            deadline = time.monotonic() + 4
            while not inventory_counts(client.observe_player()).get(last_craft[1]):
                if time.monotonic() >= deadline:
                    return i, "Queued item not in inventory yet, inspect the queue"
                time.sleep(0.15)
        job = act(client, i, action, p, r["note"][:160])
        if confirmed(job, p):
            if action == "craft":
                last_craft = (i, p["item"])
            elif (
                action == "build"
                and last_craft
                and last_craft[1] == p["entities"][0]["name"]
            ):
                last_craft = None
            continue
        results = job.get("results") or []
        if (
            action == "extract"
            and r.get("soft_fail")
            and len(results) == 1
            and results[0].get("error") == "source_empty"
        ):
            continue
        return i, results
    return (
        None,
        "End of prepared action hints. Continue from the last input via route.rows.",
    )


if __name__ == "__main__":
    import sys

    if sys.argv[1:2] == ["compile"]:
        print(compile_route(*sys.argv[2:]))
    else:
        peek(*map(int, sys.argv[1:]))
