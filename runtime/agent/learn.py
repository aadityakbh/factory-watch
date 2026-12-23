"""Offline practice only. Turn our own actor's checked jobs into a portable opening."""

import hashlib
import json
from pathlib import Path

ROUTE = "bc154b2b1ba3e9dd077336ec5655dbda2933b076a8a479b8138b2b3cf6ba2a7d"
END = 842
ALLOWED = {
    "build": {"entities"},
    "mine": {"targets"},
    "craft": {"item", "count"},
    "extract": {"entity", "item", "count"},
    "insert": {"entity", "item", "count"},
    "research": {"technology"},
    "set-recipe": {"targets"},
}


def read(path):
    with path.open() as f:
        for line in f:
            yield json.loads(line)


def compile_prefix(folder):
    # Only the local practice player's actions and their receipts. No map queries,
    # statistics, times, inventory states, keys or external operator observations.
    plan = folder / "workspace" / "route.jsonl"
    if hashlib.sha256(plan.read_bytes()).hexdigest() != ROUTE:
        raise ValueError("wrong practice plan")
    prefix = {r["input_no"]: r for r in read(plan) if r["input_no"] <= 8150}
    marked = {
        i
        for i, r in prefix.items()
        if r["action"] == "build" and r.get("build_mode") != "normal"
    }
    receipts = {
        x["job_id"]: x
        for x in read(folder / "workspace" / "links.jsonl")
        if x["stage"] == "finished"
    }
    jobs = (j for j in read(folder / "jobs.jsonl") if j["phase"] == "finished")
    compiled = []
    for k in range(END):
        j = next(jobs)
        if k < 20:
            continue  # common wreck, first rock and first smelter
        action, p, results = j["action"], j["payload"], j["results"]
        link = receipts[j["job_id"]]
        if (
            link["results"] != results
            or link["action"] != action
            or link["status"] != j["status"]
        ):
            raise ValueError(f"Inconsistent receipts at {k}")
        inputs = link["inputs"]
        if (
            set(p) != ALLOWED[action]
            or not results
            or not all(type(i) is int for i in inputs)
        ):
            raise ValueError(f"Unexpected job {k}")
        bad = [i for i, x in enumerate(results) if x.get("ok") is not True]
        if bad != {
            46: [0],
            87: [2],
            158: [1],
            180: [0],
            517: list(range(7)),
            779: [0],
            804: [0],
        }.get(k, []):
            raise ValueError(f"Unexpected demonstration outcome {k}")
        if k in (46, 180, 779, 804):
            continue  # repeated click, absent rock, empty targets
        if k == 518:
            continue  # 517 will wait for the full batch, no repeated poles
        note = "Practice order, require current game receipt"
        if action == "build":
            es = p["entities"]
            if inputs and len(inputs) != len(es):
                raise ValueError("ambiguous batch")
            if k == 514 and inputs[-1] == 5246:
                # 5256 is the identical ordinary placement after two previews.
                inputs = inputs[:-1] + [5256]
                note = "Seven pipes and the normal boiler placement"
            if marked.intersection(inputs):
                if k != 40 or marked.intersection(inputs) != {659, 662}:
                    raise ValueError("extra marker")
                keep = [(i, e) for i, e in zip(inputs, es) if i not in marked]
                inputs = [i for i, e in keep]
                p = {"entities": [e for i, e in keep]}
                note = "Leave both planned drill sites empty"
            if k in (87, 158):
                note = "Try the drill previously blocked by a planning marker"
        if (
            action == "insert"
            and p["item"] == "coal"
            and p["entity"] == {"x": -23, "y": 42}
        ):
            # In the demonstration a planning marker blocked the next drill.
            # Disambiguate both sites from the public drop coordinates.
            drops = [prefix[i] for i in inputs]
            if len(drops) != p["count"] or not all(
                r["action"] == "drop_item" and -23 <= r["x"] < -21 and 42 <= r["y"] < 46
                for r in drops
            ):
                raise ValueError("unresolved drill fuel target")
            targets = {42 if r["y"] < 44 else 44 for r in drops}
            if len(targets) != 1:
                raise ValueError("split mixed fuel jobs before export")
            if 44 in targets:
                p = dict(p, entity={"x": -23, "y": 44})
                note = "Direct fuel to the restored drill at the recorded drop location"
        if k in (510, 520, 694, 773, 774):
            note = "Recovery from our earlier autonomous practice"
        if (
            action == "craft"
            and compiled
            and compiled[-1]["action"] == "craft"
            and compiled[-1]["payload"]["item"] == p["item"]
        ):
            compiled[-1]["inputs"].extend(inputs)
            compiled[-1]["payload"]["count"] += p["count"]
            continue
        compiled.append(dict(step=k, inputs=inputs, action=action, payload=p, why=note))
    if compiled[0]["inputs"] != [237] or compiled[-1]["inputs"] != [8150]:
        raise ValueError("prefix mismatch")
    # Gather wood and order poles before the red science queue occupies the hand.
    # The stone-only detours have no consumers through this horizon.
    early = [r for r in compiled if r["step"] in (510, 511)]
    compiled = [r for r in compiled if r["step"] not in (392, 465, 466, 510, 511)]
    start = next(i for i, r in enumerate(compiled) if r["step"] == 467)
    compiled[start:start] = early
    return compiled


if __name__ == "__main__":
    import sys

    result = compile_prefix(Path(sys.argv[1]))
    data = "".join(json.dumps(x, separators=(",", ":")) + "\n" for x in result).encode()
    if (
        hashlib.sha256(data).hexdigest()
        != "84ef3fb93d79d335eaeea3c678c52e32ba61b54b419efa58bf852a02640d4891"
    ):
        raise ValueError(
            "Demonstration changed. Review the modified plan before export."
        )
    Path(sys.argv[2]).write_bytes(data)
    print(len(result), hashlib.sha256(data).hexdigest())
