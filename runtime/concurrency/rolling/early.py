"""Generate supply_run plans offline, using the 38-minute fast36-steam replay.

The control ends at the western gear shop at tick 127787. Test refilling
the three idle circuit lines on the way back and supplying five earlier
science lines. Copies of existing orders retain the tested player stances.
Only a finished game at the same horizon can establish an improvement.
"""

import json
from itertools import product
from pathlib import Path

BASE = "fast36-steam"
END = 3217
# Units per green/red assembler, plates per western circuit line, belt source.
SPACE = ((6, 8, 10, 12, 4), (80, 0, 120, 40), ("mill", "hand"))
# Sets per middle assembler, iron per steel furnace, and circuits per east AM.
REFILLS = ((8, 4, 10), (25, 0, 75), (36, 0))


def control(sprint):
    return Path(sprint) / "experiments" / "checkpoint-p53n15rj"


def score(folder: Path) -> tuple[int, ...]:
    """Compare completed runs at a common minute, prioritizing research use."""
    result = json.loads((folder / "supply-result.json").read_bytes())
    target = result["minute"] * 3600
    supply = result["measured"]
    if result["state"] != "passed" or supply["tick"] != target:
        raise ValueError("incomplete trial")
    with (folder / "profile/script-output/gates.jsonl").open("rb") as rows:
        gate = next((g for g in map(json.loads, rows) if g["tick"] == target), None)
    if gate is None:
        raise ValueError("missing final science counts")
    return (
        gate["greenUsed"],
        supply["circuits"],
        gate["steelMade"],
        supply["iron"],
        supply["copper"],
        supply["powered"],
        supply["mining"],
        supply["gears"],
    )


def _tail(base, batch, plates, source, middle=0, steel=0, chips=0):
    def amount(i, n):
        row = base[i]
        return dict(row, request=dict(row["request"], count=n))

    # The bag contains 3 belts and 40 gears. Begin crafting while walking.
    n = 5 * batch
    rows = [amount(2799, n)]
    if source == "hand":
        rows.append(amount(2800, (n - 2) // 2))
    if plates:
        for i in range(2829, 2835, 2):
            rows.extend((amount(i, 3 * plates // 2), amount(i + 1, plates)))
    if middle:
        # Collect gears before the mill. Test a short steel charge versus a
        # longer reserve. Six coal paid for 75 iron per furnace in line38-paid.
        rows.append(base[3109])
        if steel:
            for i in range(2801, 2825, 3):
                rows.extend(
                    (base[i], amount(i + 1, (steel * 72 + 999) // 1000), amount(i + 2, steel))
                )
    if source == "mill":
        rows.append(amount(3214, n - 3))
    if not middle:
        # Keep the original short plans byte-identical for the rolling ledger.
        rows.extend(amount(i, batch) for i in range(2777, 2787))
        rows.append(base[3109])
        rows.extend(amount(i, min(batch, 10)) for i in (*range(2771, 2777), *range(2787, 2791)))
    else:
        # The first three red assemblers still held packs. Serve the two
        # depleted ones from the shared aisle used in line38-paid 3247–3258.
        rows.extend(amount(i, batch) for i in (2781, 2782))
        for i in (*range(2777, 2781), *range(2783, 2791)):
            rows.append(dict(amount(i, batch), observed_position={"x": 15.5, "y": -64.5}))
        # Two gear buffers pay for four AMs of each color: one gear for
        # the inserter and one for the red pack. Belts come from the mill.
        count = 4 * middle
        rows.extend((amount(3215, count), amount(3216, count), amount(2799, count)))
        if chips:
            rows.extend(base[3111:3115])
            for i in (3115, 3117):
                rows.extend((amount(i, 3 * chips), amount(i + 1, chips)))
        rows.append(amount(3214, count))
        rows.extend(
            amount(i, middle)
            for i in (*range(3153, 3161), 3164, 3165, 3170, 3171, 3177, 3178, 3183, 3184)
        )
    return [dict(r, step=i) for i, r in enumerate(rows, END)]


def _name(minutes, settings):
    batch, plates, source, middle, steel, chips = settings
    name = f"reuse{minutes}-{source}{batch}-west{plates}"
    return name + (f"-m{middle}-s{steel}-c{chips}" if middle else "")


def candidates(sprint, *, minutes=38, parent=None):
    """Yield unique plans. A previous plan prioritizes its one-factor neighbors."""
    if not 38 <= minutes <= 45:
        raise ValueError("expected 38 to 45 minutes")
    folder = control(sprint)
    result = json.loads((folder / "supply-result.json").read_bytes())
    cp = folder.parent / "checkpoint-bibrk0az"
    marker = json.loads((cp / "checkpoint.json").read_bytes())
    with (folder / "plan.jsonl").open("rb") as rows:
        base = list(map(json.loads, rows))
    if (
        len(base) != END
        or marker["parent"] != folder.name
        or marker["after_step"] != END - 1
        or marker["raw_tick"] != result["last_tick"]
        or result["state"] != "passed"
        or result["last_tick"] != 127787
        or base[3214]["request"]["item"] != "transport-belt"
    ):
        raise ValueError("expected fast36-steam control")
    # Only parameter tuples are materialized. Generate each concrete plan
    # when requested so a small batch doesn't expand the entire search.
    short = [key + (0, 0, 0) for key in product(*SPACE)]
    choices = short[:2] + list(product(*SPACE, *REFILLS)) + short[2:]
    baseline = BASE
    if parent is not None:
        if parent[:END] != base:
            raise ValueError("different parent route")
        if len(parent) > END:
            tail = parent[END:]
            key = next((k for k in choices if _tail(base, *k) == tail), None)
            if key is None:
                raise ValueError("unrecognized parent extension")
            baseline = _name(minutes, key)
            choices.remove(key)
            # Promote direct extensions of a short winner, then neighbors.
            if not key[3]:
                choices.sort(key=lambda k: sum(a != b for a, b in zip(key[:3], k[:3])))
            else:
                choices.sort(key=lambda k: sum(a != b for a, b in zip(key, k)))
    for settings in choices:
        batch, plates, source, middle, steel, chips = settings
        why = (
            f"Supply five green lines with {batch} sets each using {source} belts. "
            f"Feed each west circuit line {plates} iron and {3 * plates // 2} copper."
        )
        if middle:
            why += (
                f" Send {middle} sets per middle assembler, {steel} iron per steel furnace "
                f"and ingredients for {chips} circuits per east assembler."
            )
        yield dict(
            name=_name(minutes, settings),
            plan=base + _tail(base, *settings),
            cp=cp,
            minutes=minutes,
            baseline=baseline,
            why=why,
        )
