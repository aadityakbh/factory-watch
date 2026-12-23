"""Gross production for one base-game rocket from zero completed parts.

Only the two specified sciences, the optional silo, the rocket and any
specified silo modules are included. Counts exclude existing stock, other
science, infrastructure, smelting fuel, power and launch payloads. No other
productivity bonuses apply. One shared pool per item lets batches serve
multiple uses. Oil accounting ends at refinery outputs, with solid fuel
made from light oil. Refining, cracking and their water use are excluded.
"""

# Base 2.1.28 recipes.json subset, in consumer-before-ingredient order.
# Each entry is (units made, ingredients per craft). Tests check both
# quantities and ordering. The accumulator unlock requires no such build.
_RECIPES = {
    "production-science-pack": (
        3,
        {"electric-furnace": 1, "productivity-module": 1, "rail": 30},
    ),
    "utility-science-pack": (
        3,
        {"low-density-structure": 3, "processing-unit": 2, "flying-robot-frame": 1},
    ),
    "rocket-silo": (
        1,
        {
            "steel-plate": 1000,
            "concrete": 1000,
            "pipe": 100,
            "processing-unit": 200,
            "electric-engine-unit": 200,
        },
    ),
    "rocket-part": (
        1,
        {"processing-unit": 10, "low-density-structure": 10, "rocket-fuel": 10},
    ),
    "productivity-module-3": (
        1,
        {"productivity-module-2": 4, "advanced-circuit": 5, "processing-unit": 5},
    ),
    "productivity-module-2": (
        1,
        {"productivity-module": 4, "advanced-circuit": 5, "processing-unit": 5},
    ),
    "productivity-module": (1, {"advanced-circuit": 5, "electronic-circuit": 5}),
    "rocket-fuel": (1, {"solid-fuel": 10, "light-oil": 10}),
    "solid-fuel": (1, {"light-oil": 10}),
    "concrete": (10, {"stone-brick": 5, "iron-ore": 1, "water": 100}),
    "rail": (2, {"stone": 1, "iron-stick": 1, "steel-plate": 1}),
    "iron-stick": (2, {"iron-plate": 1}),
    "electric-furnace": (
        1,
        {"steel-plate": 10, "advanced-circuit": 5, "stone-brick": 10},
    ),
    "stone-brick": (1, {"stone": 2}),
    "accumulator": (1, {"iron-plate": 2, "battery": 5}),
    "flying-robot-frame": (
        1,
        {
            "electric-engine-unit": 1,
            "battery": 2,
            "steel-plate": 1,
            "electronic-circuit": 3,
        },
    ),
    "battery": (1, {"sulfuric-acid": 20, "iron-plate": 1, "copper-plate": 1}),
    "electric-engine-unit": (
        1,
        {"engine-unit": 1, "lubricant": 15, "electronic-circuit": 2},
    ),
    "lubricant": (10, {"heavy-oil": 10}),
    "engine-unit": (1, {"steel-plate": 1, "iron-gear-wheel": 1, "pipe": 2}),
    "pipe": (1, {"iron-plate": 1}),
    "iron-gear-wheel": (1, {"iron-plate": 2}),
    "low-density-structure": (
        1,
        {"steel-plate": 2, "copper-plate": 20, "plastic-bar": 5},
    ),
    "processing-unit": (
        1,
        {"electronic-circuit": 20, "advanced-circuit": 2, "sulfuric-acid": 5},
    ),
    "sulfuric-acid": (50, {"sulfur": 5, "iron-plate": 1, "water": 100}),
    "sulfur": (2, {"water": 30, "petroleum-gas": 30}),
    "advanced-circuit": (
        1,
        {"electronic-circuit": 2, "plastic-bar": 2, "copper-cable": 4},
    ),
    "plastic-bar": (2, {"petroleum-gas": 20, "coal": 1}),
    "electronic-circuit": (1, {"iron-plate": 1, "copper-cable": 3}),
    "copper-cable": (2, {"copper-plate": 1}),
    "copper-plate": (1, {"copper-ore": 1}),
    "steel-plate": (1, {"iron-plate": 5}),
    "iron-plate": (1, {"iron-ore": 1}),
}


def finish_materials(purple, yellow, *, silo_needed=True, four_prod3=False):
    """Plan remaining pack counts and a full 100-part rocket.

    Set four_prod3 only for four normal productivity module 3s installed
    before the first part and retained throughout. Their entire production
    chain is included even when the silo itself already exists.

    All result maps use Factorio item/fluid IDs. Read these as separate views:
      crafts[product] counts recipe cycles, including the silo part recipe.
      direct[product] lists immediate ingredients for those cycles combined.
      targets[item] is total demand across all uses, before batch rounding.
      inputs is the subset of targets to source outside this recipe graph.
      surplus[product] is extra output from rounding crafts up.
    Never sum across layers. For example, steel in targets already includes
    the steel used by low-density structures. These are gross flow totals,
    not simultaneous stock requirements or a net shopping list.
    """
    for name, value in (("purple", purple), ("yellow", yellow)):
        if type(value) is not int:
            raise TypeError(f"{name} must be an integer pack count")
        if value < 0:
            raise ValueError(f"{name} must be nonnegative")
    if type(silo_needed) is not bool or type(four_prod3) is not bool:
        raise TypeError("silo_needed and four_prod3 must be booleans")

    targets = dict.fromkeys(_RECIPES, 0)
    targets.update(
        {
            "production-science-pack": purple,
            "utility-science-pack": yellow,
            "rocket-silo": int(silo_needed),
            "rocket-part": 100,
            "productivity-module-3": 4 if four_prod3 else 0,
        }
    )
    crafts, direct, surplus = {}, {}, {}
    for item, (units, ingredients) in _RECIPES.items():
        # Prod3 gives +10% per module. Only whole bonus parts count.
        percent = 140 if four_prod3 and item == "rocket-part" else 100
        rate = units * percent
        cycles = (100 * targets[item] + rate - 1) // rate
        crafts[item] = cycles
        surplus[item] = cycles * rate // 100 - targets[item]
        direct[item] = {key: count * cycles for key, count in ingredients.items()}
        for key, amount in direct[item].items():
            targets[key] = targets.get(key, 0) + amount

    inputs = {key: amount for key, amount in targets.items() if key not in _RECIPES}
    return dict(
        crafts=crafts, direct=direct, targets=targets, inputs=inputs, surplus=surplus
    )
