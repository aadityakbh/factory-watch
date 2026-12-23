"""Compose a measured fuel buffer and a measured coal delivery on the same save."""

from hashlib import sha256
from pathlib import Path

if __package__:
    from . import buffer, fuel
else:
    import buffer
    import fuel

COAL = "checkpoint-5asgtcy1"
CHEST = "checkpoint-z8kz6m_q"
COAL_PLAN = "bb0814093ae8d188f2147850b48d2fe22e3de0a26dd9086fc4675a62ccc3bc8e"


def combine(direct, chest, coal):
    """Keep the plant. Run the coal trip between building the chest and collecting."""
    fuel.require(
        buffer.identify(direct) == (0, 0) and buffer.identify(chest) == (15, 0),
        "Different fuel plans",
    )
    fuel.require(
        coal[: len(direct)] == direct, "Coal orders do not extend the direct route"
    )
    work = coal[len(direct) :]
    fuel.require(
        len(work) == 110 and all(r["action"] in ("extract", "insert") for r in work),
        "Unexpected service orders",
    )
    fuel.require(
        sum(
            x["request"]["count"]
            for x in work
            if x["action"] == "insert" and x["request"]["item"] == "coal"
        )
        == 350,
        "Missing furnace deliveries",
    )
    plan = chest[:-10] + work + chest[-10:]
    return [dict(a, step=i) for i, a in enumerate(plan)]


def candidate(controls, search):
    src = Path(search) / "experiments"
    cp = src / fuel.CHECKPOINT
    direct = buffer.control(controls)
    chest = Path(controls) / "experiments" / CHEST
    coal = src / COAL
    fuel.require(
        buffer.score(direct) == (1, 100, 0, 0, -855551)
        and buffer.score(chest) == (1, 100, 0, 100, -856711),
        "Unproven collection",
    )
    fuel.require(
        fuel.score(coal)[:2] == (1, 100)
        and sha256((coal / "plan.jsonl").read_bytes()).hexdigest() == COAL_PLAN,
        "Unproven furnace route",
    )
    for folder in (direct, chest, coal):
        info = fuel.read(folder / "metadata.json")
        fuel.require(
            info["checkpoint"] == fuel.SAVE
            and info["parent"] == cp.name
            and info["after_step"] == 12427,
            "Different save",
        )
    p = combine(*(buffer.rows(d / "plan.jsonl") for d in (direct, chest, coal)))
    return {
        "name": "joint240-refuel",
        "plan": p,
        "cp": cp,
        "minutes": 240,
        "why": "Deliver coal to 50 furnaces while the chest fills. Collect 100 solid fuel on return and check the labs at four hours.",
    }
