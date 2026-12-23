"""Check whether the verified four-processor route can also supply Battery.

Read-only. This checks the existing schedule and production totals. It never
edits a plan, submits a trial or assumes acid production equals fluid on hand.
"""

import argparse
from hashlib import sha256
import json
from pathlib import Path

FRESH = "checkpoint-5iwyx5te"
BRANCH = "checkpoint-7zqinhkf"
PLAN = "17a42f5d52b2669866143fb87e01f949256f298012bd9faf6d334f098a226cdc"


def require(ok):
    if not ok:
        raise ValueError(
            "Battery check needs the original weave138-rally replay and its matched checkpoint."
        )


def read(path):
    return json.loads(path.read_bytes())


def assess(root):
    folder = root / "2026-12-22/th/work/search/experiments"
    tables = root / "2026-12-21/how-does-one-win-on-factorio/work/recipes"
    fresh = folder / FRESH
    proof = read(fresh / "matches.json")
    result = read(fresh / "supply-result.json")
    require(
        result == proof["result"]
        and result["state"] == "passed"
        and result["checkpoint"] is None
        and proof["chain"][-1] == BRANCH
    )
    raw = (fresh / "plan.jsonl").read_bytes()
    require(
        sha256(raw).hexdigest() == PLAN == proof["plan_sha256"]
        and (folder / BRANCH / "plan.jsonl").read_bytes() == raw
    )
    plan = list(map(json.loads, raw.splitlines()))
    require(
        plan[8918]["request"] == {"technology": "low-density-structure"}
        and all("battery" not in r["request"].values() for r in plan)
    )

    def trace(name):
        data = (fresh / "profile/script-output" / name).read_bytes()
        require(sha256(data).hexdigest() == proof["matches"][name]["sha256"])
        return map(json.loads, data.splitlines())

    with (folder / BRANCH / "profile/script-output/flows.jsonl").open() as f:
        flows = [r for r in map(json.loads, f) if r["event"] == "done"]
    switch = next(r for r in flows if r["processing_unit"])
    route = [r for r in trace("route.jsonl") if r["event"] == "done"]
    start = route[switch["step"]]
    end = route[-1]
    last = flows[-1]
    require(
        start["raw_tick"] == switch["raw_tick"]
        and switch["r"] == "low-density-structure"
        and end["raw_tick"] == last["raw_tick"] == result["last_tick"]
        and last["cpu_made"] == end["inventory"]["processing-unit"] == 4
        and last["battery"] == 0
        and last["acid"] == 50
    )
    gates = list(trace("gates.jsonl"))[-1]
    machines = list(trace("machines.jsonl"))[-1]
    require(machines["tick"] == gates["tick"] == 640800)
    labs = [m for m in machines["machines"] if m["name"] == "lab"]
    tech = read(tables / "technology.json")["battery"]
    require(tech["packs"] == {"automation-science-pack": 1, "logistic-science-pack": 1})
    recipes = read(tables / "recipes.json")
    acid = (
        last["acid"]
        - last["cpu_made"] * recipes["processing-unit"]["inputs"]["sulfuric-acid"]
    )
    need = recipes["battery"]["inputs"]
    available = {
        "red": end["red"] - start["red_used"],
        "green": gates["green"] - start["green_used"],
    }
    short = {k: max(0, tech["count"] - v) for k, v in available.items()}
    return dict(
        source=BRANCH,
        verifiedFromStart=FRESH,
        atTick=end["raw_tick"],
        step=last["step"],
        acidMade=last["acid"],
        processorResearchObserved=switch["raw_tick"],
        processors=last["cpu_made"],
        batteries=last["battery"],
        onHand={
            k: end["inventory"].get(k, 0)
            for k in ("iron-plate", "copper-plate", "steel-plate", "chemical-plant")
        },
        acidHeader=[plan[i]["request"]["anchor"] for i in range(10947, 10953)],
        acidAfterProcessorsUpperBound=acid,
        batteryInputs=need,
        batteryResearchPairs=tech["count"],
        optimisticPacks=available,
        minimumAdditionalPacks=short,
        labs=len(labs),
        missingPacks=sum(m["status"] == "missing_science_packs" for m in labs),
        status="needs more science"
        if any(short.values())
        else "check lab distribution and acid delivery",
        assumption="Use every pack remaining after processor research, redirect the final research slot at step 8918 and keep existing production totals. The green total allows the last 106 ticks beyond the comparison. Actual delivery may be lower.",
        nextTest="Supply more paired red and green packs, then verify Battery research and all four processors by the same tick before attempting a plant on the acid line.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    print(json.dumps(assess(parser.parse_args().root), indent=2))
