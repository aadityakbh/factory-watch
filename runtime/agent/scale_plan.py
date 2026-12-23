"""Compile a practice expansion from the player's own completed actions, offline.

Each block contains receipt-backed placements and recipes only. Cost is gross
item demand. Prime and clearance lists are inspection hints, never blind orders.
"""

import hashlib
import itertools
import json
from collections import Counter
from pathlib import Path

ROUTE = "bc154b2b1ba3e9dd077336ec5655dbda2933b076a8a479b8138b2b3cf6ba2a7d"
START, END = 842, 1938
POLE = "small-electric-pole"
# Keep independent branches selectable. An opening dependency is described
# in checks, while requires lists only named expansion blocks.
BLOCKS = {
    "steam_start": (
        [],
        "Check pump and supplied water line from 513–514, poles from 517 and steam draw under load.",
    ),
    "iron_feed": (
        ["steam_start"],
        "Keep power connected from the starter line via poles near (-14,18), (-12,24) and (-5,22). Check coal at every furnace. Collect plates directly until output arms are installed.",
    ),
    "steam_bank": (
        ["steam_start"],
        "Place the replacement pole at (-49,-17) before moving the old one if clear. Check boiler water and fuel. Six north-facing electric drills require coal underneath and power to start.",
    ),
    "iron_output": (
        ["iron_feed"],
        "Check the main output belt toward the south. Confirm continuity of power before moving the old pole.",
    ),
    "parts_start": (
        ["iron_output"],
        "Check opening assembler at (-5,29) before setting gears. Supply iron and collect gears and belts.",
    ),
    "copper_feed": (
        ["steam_bank"],
        "Check starter pole chain via (-23,19), copper under drills, power, furnace fuel and copper plates on the output belt.",
    ),
    "circuits": (
        ["parts_start", "copper_feed"],
        "Feed copper cable directly into circuit assemblers, verify iron reaches long arms and remove stored output.",
    ),
    "iron_west": (
        ["iron_feed", "steam_bank"],
        "Check ore on the west bank and free upstream belt capacity before adding miners.",
    ),
    "iron_east": (
        ["iron_output", "steam_bank"],
        "Check every furnace input arm, coal and power. Inspect belt gaps before relying on output.",
    ),
    "copper_extension": (
        ["copper_feed"],
        "Recheck all belts and power at the south end. A blocked belt request was omitted.",
    ),
    "parts_extension": (
        ["circuits", "iron_east", "copper_extension"],
        "Check power, fast inserter availability and both metal inputs before consuming the extra gears or circuits.",
    ),
}


def phase(k):
    if k == 868:
        return "steam_start"
    if 996 <= k <= 1121 or k == 1155:
        return "iron_feed"
    if 1243 <= k <= 1267:
        return "steam_bank"
    if 1356 <= k <= 1415:
        return "iron_output"
    if 1310 <= k <= 1318 or 1416 <= k <= 1420:
        return "parts_start"
    if 1431 <= k <= 1475:
        return "copper_feed"
    if 1492 <= k <= 1503 or k == 1553:
        return "circuits"
    if k in (1122, 1123) or 1529 <= k <= 1532:
        return "iron_west"
    if 1535 <= k <= 1706 or k == 1938:
        return "iron_east"
    if 1740 <= k <= 1790:
        return "copper_extension"
    if 1850 <= k <= 1868:
        return "parts_extension"
    raise ValueError(f"Unclassified order {k}")


def require(x, why):
    if not x:
        raise ValueError(why)


def read(path):
    with path.open() as f:
        for line in f:
            yield json.loads(line)


def pos(p):
    return p["x"], p["y"]


def footprint(r):
    box = r["occupied_tiles"]
    return itertools.product(
        range(box["min_x"], box["max_x"] + 1), range(box["min_y"], box["max_y"] + 1)
    )


def check_build(e, r, s):
    name = e["name"]
    require(
        set(e) == {"name", "anchor", "direction"} and set(e["anchor"]) == {"x", "y"},
        "Invalid build payload",
    )
    require(
        name == r["name"] == r["placed_with_item"]
        and e["anchor"] == r["requested_anchor"],
        "Wrong receipt",
    )
    if name not in (
        POLE,
        "stone-furnace",
        "assembling-machine-1",
        "iron-chest",
        "pipe",
    ):
        require(r["direction"] == e["direction"], "Direction mismatch")
    if s is not None:
        require(
            s["action"] == "build"
            and s["build_mode"] == "normal"
            and s["subject"] == name,
            "Marker or wrong item",
        )
        require(
            int(s["direction"]) == e["direction"] and pos(s) == pos(r["actual_center"]),
            "Source mismatch",
        )


def compile_plan(folder):
    ws = folder / "workspace"
    require(
        hashlib.sha256((ws / "route.jsonl").read_bytes()).hexdigest() == ROUTE,
        "Wrong practice plan",
    )
    sources = {x["input_no"]: x for x in read(ws / "route.jsonl")}
    jobs = list(
        itertools.islice(
            (j for j in read(folder / "jobs.jsonl") if j["phase"] == "finished"),
            END + 1,
        )
    )
    require(len(jobs) == END + 1, "Incomplete prefix")
    links = {}
    for link in read(ws / "links.jsonl"):
        if link["stage"] == "finished":
            previous = links.get(link["job_id"])
            if previous is not None:
                require(
                    all(
                        previous[k] == link[k]
                        for k in ("action", "inputs", "results", "status")
                    ),
                    "Conflicting linked receipt",
                )
                continue
            links[link["job_id"]] = link
            if link["job_id"] == jobs[-1]["job_id"]:
                break
    blocks = {
        b: dict(
            phase=b,
            requires=deps,
            cost=Counter(),
            clear=[],
            prime=[],
            jobs=[],
            checks=[check],
        )
        for b, (deps, check) in BLOCKS.items()
    }
    tiles, placed, recipes, primes = {}, {}, {}, {}
    for k, j in enumerate(jobs):
        a, p, res = j["action"], j["payload"], j["results"]
        if a not in ("build", "set-recipe", "mine", "insert"):
            continue
        link = links[j["job_id"]]
        require(
            link["results"] == res
            and link["action"] == a
            and link["status"] == j["status"],
            f"Inconsistent job {k}",
        )
        if k >= START and a in ("build", "set-recipe"):
            require(
                j["status"] == "completed"
                and len(res) == len(p.get("entities", p.get("targets", []))),
                "Incomplete job",
            )
            require(
                not link["inputs"] or len(link["inputs"]) == len(res),
                "Ambiguous inputs",
            )
        for t, r in enumerate(res):
            if r.get("ok") is not True:
                continue
            inputs = (
                [link["inputs"][t]]
                if k >= START and len(link["inputs"]) == len(res)
                else []
            )
            key = (k, t)
            if a == "build":
                e = p["entities"][t]
                if k >= START:
                    check_build(e, r, sources[inputs[0]] if inputs else None)
                for tile in footprint(r):
                    if k >= START:
                        require(tile not in tiles, f"Overlap {k}")
                    tiles[tile] = key
                placed[key] = (e, inputs)
            elif a == "mine" and pos(r) in tiles:
                old = tiles[pos(r)]
                e, _ = placed.pop(old)
                require(e["name"] == r["name"], "Removal mismatch")
                tiles = {x: v for x, v in tiles.items() if v != old}
                if old[0] < START <= k:
                    require(e["name"] == POLE, "Unexpected clearance")
                    blocks[phase(k)]["clear"].append(dict(e["anchor"], name=POLE))
            elif k >= START and a == "set-recipe":
                target = p["targets"][t]
                require(
                    set(target) == {"x", "y", "recipe"}
                    and all(r[x] == v for x, v in target.items()),
                    "Recipe mismatch",
                )
                if inputs:
                    source = sources[inputs[0]]
                    require(
                        source["action"]
                        in ("setup_assembling_machine", "paste_entity_settings")
                        and source.get("subject") in (None, target["recipe"]),
                        "Wrong recipe input",
                    )
                parent = tiles[pos(target)]
                if parent[0] == 739:
                    continue  # temporary reassignment of a starter machine
                recipes[parent] = (key, target, inputs)
            elif (
                k >= START
                and a == "insert"
                and len(res) == 1
                and pos(p["entity"]) in tiles
            ):
                require(set(p["entity"]) == {"x", "y"}, "Invalid prime target")
                parent = tiles[pos(p["entity"])]
                if parent[0] < START or p["item"] not in (
                    "coal",
                    "iron-plate",
                    "iron-gear-wheel",
                ):
                    continue
                if not (
                    r["removed"] == r["inserted"] == p["count"] and r["inserted"] > 0
                ):
                    continue
                primes.setdefault(
                    (parent, p["item"]),
                    dict(entity=p["entity"], item=p["item"], count=p["count"]),
                )
    orders = {}
    for key, (e, inputs) in placed.items():
        if key[0] >= START:
            orders[key] = ("build", e, inputs)
    for parent, (key, target, inputs) in recipes.items():
        if parent in placed:
            orders[key] = ("set-recipe", target, inputs)
    for (parent, item), prime in primes.items():
        if parent in placed:
            blocks[phase(parent[0])]["prime"].append(prime)
    for (k, t), (action, value, inputs) in sorted(orders.items()):
        b = blocks[phase(k)]
        items = b["jobs"]
        field = "entities" if action == "build" else "targets"
        if action == "build":
            b["cost"][value["name"]] += 1
        if not items or items[-1]["step"] != k:
            items.append(
                dict(
                    step=k,
                    inputs=[],
                    action=action,
                    payload={field: []},
                    why="Verify placements and flow"
                    if action == "build"
                    else "Set the final confirmed recipe",
                )
            )
        items[-1]["inputs"].extend(inputs)
        items[-1]["payload"][field].append(value)
    return list(blocks.values())


if __name__ == "__main__":
    import sys

    result = compile_plan(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(
        "".join(json.dumps(b, separators=(",", ":")) + "\n" for b in result)
    )
    for b in result:
        print(b["phase"], dict(b["cost"]), len(b["prime"]), b["clear"])
