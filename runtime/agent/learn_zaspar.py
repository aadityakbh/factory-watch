"""Offline practice encoder. Read only a frozen plan, linked jobs and their receipts.

After the second confirmed drill (input 418), place the other 14 iron pairs
and a closed ten-drill coal loop. Leave fresh observation and recovery to
the player. Nothing in this module contacts a running game.
"""

import hashlib
import itertools
import json
import math
from collections import Counter
from pathlib import Path


ROUTE = "e6fb49630a050ead46941dbab47b45c6f3ba952600139fab6682aaf1ef85b6b1"
FIRST, LAST = 31, 451
DRILL, FURNACE = "burner-mining-drill", "stone-furnace"
REJECTED = {56: 673, 252: 1576, 271: 1610, 347: 1901, 379: 1979, 400: 2045, 416: 2110}
SHAPES = {
    "build": {"entities"},
    "craft": {"item", "count"},
    "mine": {"targets"},
    "insert": {"entity", "item", "count"},
    "extract": {"entity", "item", "count"},
}
REASONS = {
    "build": "Install funded machines and verify every placement",
    "mine": "Check the rock at the selected tile and confirm actual yield",
    "insert": "Fuel the installed machine while keeping coal for the loop",
    "extract": "Collect available iron to fund the next drills",
    "craft": "Queue funded parts and verify the order before spending again",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            yield json.loads(line)


def xy(point):
    require(
        set(point) == {"x", "y"} and all(type(n) is int for n in point.values()),
        "Invalid tile",
    )
    return point["x"], point["y"]


def check(job, link, source):
    """Require a single clear outcome. Never reinterpret a partial as success."""
    a, p, results = job["action"], job["payload"], job["results"]
    require(a in SHAPES and set(p) == SHAPES[a], "Unexpected payload")
    require(
        link["action"] == a
        and link["job_id"] == job["job_id"]
        and link["inputs"] == [source["input_no"]]
        and source["remote"] == "0",
        "Wrong source",
    )
    require(
        link["ok"] is True
        and job["status"] == link["status"] == "completed"
        and len(results) == 1
        and results[0]["ok"] is True
        and results == link["results"],
        "Incomplete receipt",
    )
    result = results[0]
    src = source["action"]
    if a == "craft":
        n = p["count"]
        require(
            src == "craft"
            and p["item"] == source["subject"] == result["recipe"]
            and p["item"] in (FURNACE, DRILL)
            and type(n) is int
            and n > 0
            and result["queued"] == n
            and source["count"] in ("max", str(n)),
            "Unfunded craft",
        )
        return
    tile = math.floor(source["x"]), math.floor(source["y"])
    if a == "build":
        require(
            src == "build"
            and source["build_mode"] == "normal"
            and source["position_basis"] == "direct_xy"
            and len(p["entities"]) == 1,
            "Unsafe build",
        )
        e = p["entities"][0]
        require(
            set(e) == {"name", "anchor", "direction"}
            and e["name"] in (FURNACE, DRILL)
            and source["subject"]
            == e["name"]
            == result["name"]
            == result["placed_with_item"]
            and e["direction"] == int(source["direction"])
            and e["anchor"] == result["requested_anchor"]
            and xy(e["anchor"]) == (source["x"] - 1, source["y"] - 1),
            "Wrong build",
        )
        # Furnaces have no directional output. The game normalizes their direction to north.
        if e["name"] == DRILL:
            require(e["direction"] == result["direction"], "Wrong drill direction")
    elif a == "mine":
        require(
            src == "begin_mining"
            and len(p["targets"]) == 1
            and xy(p["targets"][0]) == tile == (result["x"], result["y"])
            and result.get("name") in ("huge-rock", "big-rock")
            and result["status"] == "done"
            and result["items"].get("stone", 0) > 0,
            "Unconfirmed rock",
        )
    else:
        moved = result["inserted"]
        require(
            xy(p["entity"]) == tile
            and type(moved) is int
            and moved > 0
            and result["removed"] == moved,
            "Empty or partial transfer",
        )
        if a == "insert":
            require(
                src == "drop_item"
                and p["item"] == "coal"
                and moved == p["count"] == 1
                and result["entity"] in (FURNACE, DRILL),
                "Unexpected fuel transfer",
            )
        else:
            require(
                src == "fast_entity_transfer"
                and p["item"] == "iron-plate"
                and p["count"] == "all"
                and result["entity"] == FURNACE,
                "Unexpected pickup",
            )


def add_machine(tiles, entity):
    x, y = anchor = xy(entity["anchor"])
    for pos in itertools.product((x, x + 1), (y, y + 1)):
        require(pos not in tiles, "Duplicate build footprint")
        tiles[pos] = (anchor, entity["name"])


def fuel_cap(anchor, kind):
    # Limited to confirmed clicks on each machine. Avoid extracting coal from
    # working iron drills and immediately returning it. Leave eight starters
    # for the loop and enough for the longer first trip.
    x, y = anchor
    if x < 0:
        return 1
    if kind == DRILL:
        return 8 if x == 28 and y <= -71 else 5
    return 5 if x == 26 and y <= -73 else 4


def compile_prefix(folder):
    workspace = folder / "workspace"
    plan = workspace / "route.jsonl"
    require(
        hashlib.sha256(plan.read_bytes()).hexdigest() == ROUTE, "Wrong practice plan"
    )
    sources = {
        r["input_no"]: r
        for r in itertools.takewhile(lambda r: r["input_no"] <= 2298, read(plan))
    }
    # Stop reading as soon as the prefix is complete. No subsequent game state is needed.
    jobs = list(
        itertools.islice(
            (j for j in read(folder / "jobs.jsonl") if j["phase"] == "finished"),
            LAST + 1,
        )
    )
    require(len(jobs) == LAST + 1, "Incomplete run")
    expected = {j["job_id"] for j in jobs}
    require(len(expected) == len(jobs), "Duplicate job")
    links = {}
    for link in read(workspace / "links.jsonl"):
        if link["stage"] == "finished" and link["job_id"] in expected:
            require(link["job_id"] not in links, "Duplicate receipt")
            links[link["job_id"]] = link
            if len(links) == len(expected):
                break
    require(links.keys() == expected, "Missing receipt")
    tiles, used, fuel, rows = {}, set(), Counter(), []
    # Establish only the player's own successfully built 2x2 footprints.
    for k, source in ((9, 297), (11, 313), (28, 407), (30, 418)):
        j = jobs[k]
        check(j, links[j["job_id"]], sources[source])
        add_machine(tiles, j["payload"]["entities"][0])
    for k in (10, 12):
        j = jobs[k]
        p = j["payload"]
        result = j["results"][0]
        require(
            result["ok"] is True
            and p["item"] == "coal"
            and result["inserted"] == p["count"]
            and links[j["job_id"]]["results"] == j["results"],
            "Initial fuel missing",
        )
        fuel[tiles[xy(p["entity"])][0]] += p["count"]

    # Merge contiguous groups of identical crafts, normal builds and fuel
    # sweeps. Group drops anywhere on the same proven 2x2 receiver once.
    sweep = {}
    for k in range(FIRST, LAST + 1):
        job = jobs[k]
        link = links[job["job_id"]]
        a, p, ids = job["action"], job["payload"], link["inputs"]
        if k in REJECTED:
            require(
                ids == [REJECTED[k]]
                and link["ok"] is False
                and len(job["results"]) == 1
                and job["results"][0].get("ok") is False
                and link["results"] == job["results"]
                and not job["results"][0].get("queued"),
                "Unexpected rejection",
            )
            continue
        if not ids:
            # Recovery pickups and a detour. The player will collect only current deficits.
            require(
                253 <= k <= 258 or 348 <= k <= 355 or k == 401,
                "Unexpected unlinked job",
            )
            continue
        if 149 <= k <= 156 or 402 <= k <= 433:
            # No stripping miners for fuel. After 2041 there are enough drills
            # for the loop already, so skip the stockpiling trip and six spare crafts.
            continue
        require(len(ids) == 1 and ids[0] not in used, "Repeated successful input")
        i = ids[0]
        check(job, link, sources[i])
        used.add(i)
        if a != "insert":
            sweep.clear()
        prev = rows[-1] if rows and rows[-1]["action"] == a else None
        if a == "build":
            add_machine(tiles, p["entities"][0])
            if prev and len(prev["inputs"]) < 8:
                prev["inputs"].append(i)
                prev["payload"]["entities"].extend(p["entities"])
                continue
        elif a == "craft" and prev and prev["payload"]["item"] == p["item"]:
            prev["inputs"].append(i)
            prev["payload"]["count"] += p["count"]
            continue
        elif a in ("extract", "insert"):
            anchor, name = tiles[xy(p["entity"])]
            require(job["results"][0]["entity"] == name, "Unexpected transfer target")
            if a == "insert":
                if fuel[anchor] >= fuel_cap(anchor, name):
                    continue
                fuel[anchor] += 1
                if anchor in sweep:
                    sweep[anchor]["inputs"].append(i)
                    sweep[anchor]["payload"]["count"] += 1
                    continue
        row = dict(step=k, inputs=[i], action=a, payload=p, why=REASONS[a])
        rows.append(row)
        if a == "insert":
            sweep[anchor] = row
    require(
        rows[0]["inputs"][0] == 423 and rows[-1]["inputs"] == [2298],
        "Wrong prefix boundaries",
    )
    return rows


if __name__ == "__main__":
    import sys

    result = compile_prefix(Path(sys.argv[1]))
    data = "".join(json.dumps(x, separators=(",", ":")) + "\n" for x in result).encode()
    Path(sys.argv[2]).write_bytes(data)
    print(len(result), hashlib.sha256(data).hexdigest())
