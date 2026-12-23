"""Pure practice planner for the gap between the two ore belts. No game calls."""

from collections import Counter
from math import ceil

AM = "assembling-machine-1"
ARM = "inserter"
LONG = "long-handed-inserter"
POLE = "small-electric-pole"
RED = "automation-science-pack"
GREEN = "logistic-science-pack"


def entity(name, x, y, direction=0):
    return dict(name=name, anchor=dict(x=x, y=y), direction=direction)


def footprint(e):
    side = (
        3
        if e["name"] in (AM, "lab", "electric-mining-drill")
        else 2
        if e["name"] in ("stone-furnace", "burner-mining-drill")
        else 1
    )
    x, y = e["anchor"]["x"], e["anchor"]["y"]
    return {(x + dx, y + dy) for dx in range(side) for dy in range(side)}


def costs(kit, pairs=0):
    """Integer costs, batching the two belts, poles and cables per recipe."""
    machines = kit.get(AM, 0)
    longs = kit.get(LONG, 0)
    arms = kit.get(ARM, 0) + longs + pairs
    poles = ceil(kit.get(POLE, 0) / 2)
    belts = ceil(pairs / 2)
    circuits = 3 * machines + arms
    gears = 5 * machines + arms + longs + belts + pairs
    iron = 9 * machines + arms + longs + belts
    cable = 2 * poles
    parts = {
        "iron-plate": iron,
        "copper-plate": pairs,
        "iron-gear-wheel": gears,
        "electronic-circuit": circuits,
        "copper-cable": cable,
        "wood": poles,
    }
    plates = {
        "iron-plate": iron + 2 * gears + circuits,
        "copper-plate": pairs + ceil((3 * circuits + cable) / 2),
        "wood": poles,
    }
    return dict(
        parts={k: v for k, v in parts.items() if v},
        from_plates={k: v for k, v in plates.items() if v},
    )


def plan(labs=1, pairs=8, manual=False):
    """Return a proposal, never a claim of current stock or successfully built machines.

    pairs is per lab. Manual mode assumes pre-made green packs. The red machines,
    labs, ordinary red output arms and powered poles must still be in place.
    """
    if (
        type(labs) is not int
        or labs not in (1, 2)
        or type(pairs) is not int
        or not 1 <= pairs <= 50
    ):
        raise ValueError("Use one or two labs and 1–50 pairs per lab")
    build = []
    recipes = []
    prime = []
    prerequisites = []
    for i in range(labs):
        y = 23 + 3 * i
        prerequisites.extend(
            [entity(AM, -11, y), entity("lab", -15, y), entity(ARM, -12, 25 + i, 4)]
        )
        if not manual:
            if i == 0:
                green = entity(AM, -16, 19)
                build.extend([green, entity(ARM, -14, 22, 0)])
            else:
                green = entity(AM, -20, 26)
                build.extend([entity(POLE, -16, 25), green, entity(LONG, -16, 26, 12)])
            recipes.append(dict(**green["anchor"], recipe=GREEN))
            for item in ("transport-belt", ARM):
                prime.append(dict(entity=green["anchor"], item=item, count=pairs))
        else:
            prime.append(dict(entity=dict(x=-15, y=y), item=GREEN, count=pairs))
        for item in ("iron-gear-wheel", "copper-plate"):
            prime.append(dict(entity=dict(x=-11, y=y), item=item, count=pairs))
    prerequisites.extend(
        [entity(POLE, -14, 18), entity(POLE, -12, 24), entity(POLE, -8, 27)]
    )
    kit = Counter(e["name"] for e in build)
    # No inferred machine headroom. Active prototype loads exclude electrical drain
    # on assemblers, arm movement costs, all external machines and other consumers.
    return dict(
        labs=labs,
        pairs_per_lab=pairs,
        preconditions=prerequisites,
        placements=build,
        recipes=recipes,
        target_stock=prime,
        kit=dict(kit),
        kit_cost=costs(kit),
        full_cost=costs(kit, labs * pairs),
        added_active_assembler_kw=75 * kit[AM],
        added_arm_drain_kw=round(0.4 * (kit[ARM] + kit[LONG]), 2),
        engine_pairs_per_minute=4 * labs,
        nominal_engine_seconds_after_first_feed=15 * pairs,
        checks=[
            "Unlock logistic science first. For Engine also finish steel processing.",
            "Confirm connected power, clear footprints and existing red recipes and arms.",
            "Top up only the shortfall against fresh visible inputs and routed supply.",
            "Verify successful transfers and actual consumption of both colors at each lab.",
        ],
    )


def deficits(proposal, available):
    """Shortfall of ready items before placement and priming, no recursive crafting."""
    need = Counter(proposal["kit"])
    for p in proposal["target_stock"]:
        need[p["item"]] += p["count"]
    return dict(need - Counter(available))


if __name__ == "__main__":
    import json

    print(json.dumps(plan(), indent=2))
