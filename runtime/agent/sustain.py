"""One bounded visit to dedicated, manually supplied green and steel lines.

No other actor or pending order may spend this inventory. Keep access aisles
clear. A finished transfer is evidence of delivery only. Look for green in the
labs, steel in the output, and actual research progress on later visits.
"""

from collections import Counter
from math import ceil, dist, isfinite
import route
from factorio import inventory_counts

AM = "assembling-machine-1"
ARM = "inserter"
LAB = "lab"
POLE = "small-electric-pole"
FIRE = "stone-furnace"
GREEN = "logistic-science-pack"
STEEL = "steel-plate"
BELT = "transport-belt"
IRON = "iron-plate"
SIZE = {LAB: 3, AM: 3, ARM: 1, POLE: 1, FIRE: 2}
FACING = {(0, -4): 0, (4, 0): 4, (0, 4): 8, (-4, 0): 12}


def _check(ok, reason):
    if not ok:
        raise ValueError(reason)


def _xy(p):
    return p["x"], p["y"]


def _entity(name, pos, direction=0, center=False):
    x, y = pos
    if center:
        _check(
            all(type(v) in (float, int) and isfinite(v) and v % 1 == 0.5 for v in pos),
            "expected half-tile center",
        )
        x, y = int(x - SIZE[name] / 2), int(y - SIZE[name] / 2)
    _check(type(x) is type(y) is int, "expected integer NW tile")
    return dict(name=name, anchor=dict(x=x, y=y), direction=direction)


def _center(e):
    return {k: v + SIZE[e["name"]] / 2 for k, v in e["anchor"].items()}


def _results(reply, n):
    r = reply["data"]["results"]
    _check(
        reply["ok"] is True and not reply.get("truncated") and len(r) == n,
        "incomplete observation",
    )
    return r


def _read(client, specs):
    if not specs:
        return []
    targets = [dict(**e["anchor"], kind="entity") for e in specs]
    out = []
    for e, r in zip(specs, _results(client.observe_entities(targets), len(targets))):
        _check(r["requested_tile"] == e["anchor"], "mismatched tile")
        if r.get("ok") is False and r.get("error") == "no_entity":
            out.append(None)
            continue
        _check(
            r.get("ok") is True
            and r["name"] == e["name"]
            and r["center"] == _center(e)
            and r["health"] > 0,
            "unexpected entity",
        )
        if e["name"] == ARM:
            _check(r["direction"] == e["direction"], "wrong pickup direction")
        out.append(r)
    return out


def _items(row, tags, allowed):
    matches = [
        inv
        for inv in row["inventories"]
        if tags.intersection(inv["purposes"]) or inv.get("factorio_name") in tags
    ]
    (inv,) = matches
    counts = Counter()
    for slot in inv["items"]:
        _check(
            slot["name"] in allowed
            and type(slot["count"]) is int
            and slot["count"] > 0,
            "unexpected inventory",
        )
        counts[slot["name"]] += slot["count"]
    return counts


def _powered(row):
    return (
        row
        and row.get("energy", 0) > 0
        and row.get("status")
        not in (
            None,
            "low_power",
            "no_power",
            "not_plugged_in_electric_network",
            "disabled_by_control_behavior",
        )
    )


def _feed_ready(lab, machine, arm):
    if (
        not all(_powered(e) for e in (lab, machine, arm))
        or machine.get("recipe") != GREEN
    ):
        return False
    target = arm.get("drop_target")
    return not target or (target["name"] == LAB and target["center"] == lab["center"])


def _layout(origin, labs, steel):
    green = []
    if labs:
        first = _entity(LAB, labs[0], center=True)
        x, y = _xy(first["anchor"])
        ox, oy = _xy(_entity(AM, origin)["anchor"])
        dx, dy = ox - x, oy - y
        _check((dx, dy) in FACING, "AM1 origin must be four tiles from lab NW")
        for site in labs:
            lab = _entity(LAB, site, center=True)
            a, b = _xy(lab["anchor"])
            _check(
                (a - x) * dx + (b - y) * dy == 0, "labs must be in a perpendicular row"
            )
            machine = _entity(AM, (a + dx, b + dy))
            arm = _entity(ARM, (a + 1 + dx // 2, b + 1 + dy // 2), FACING[dx, dy])
            green.append((lab, machine, arm))
    furnaces = [_entity(FIRE, p) for p in steel]
    occupied = set()
    for e in [s for group in green for s in group] + furnaces:
        x, y = _xy(e["anchor"])
        size = SIZE[e["name"]]
        footprint = {(x + i, y + j) for i in range(size) for j in range(size)}
        _check(not occupied.intersection(footprint), "overlap")
        occupied.update(footprint)
    return green, furnaces, occupied


def _pole(arm, machine, network, occupied):
    """Return [] for existing coverage, [pole] for a candidate or None if unreachable."""
    a, b = _xy(arm["anchor"])
    x, y = _xy(machine["anchor"])
    if any(
        max(abs(a - u), abs(b - v)) <= 2 and max(abs(x + 1 - u), abs(y + 1 - v)) <= 3
        for u, v in network
    ):
        return []
    step = (1, 0) if arm["direction"] in (0, 8) else (0, 1)
    for sign in (-1, 1):
        p = a + sign * step[0], b + sign * step[1]
        if p not in occupied and any(dist(p, q) <= 7.5 for q in network):
            return [_entity(POLE, p)]
    return None


def visit(
    client,
    origin,
    labs,
    steel,
    keep,
    *,
    visit,
    packs=8,
    bars=4,
    execute=False,
    poles=(),
):
    """Use a unique positive visit number. Dry run by default.

    origin = first green AM1 NW tile, facing a lab row four tiles away.
    labs = 0–3 actual lab centers, poles = known connected small pole centers.
    Poles are needed for new feeds. Existing feeds are checked for power.
    steel = 0–4 dedicated stone furnace NW tiles. All positions are (x,y).
    keep reserves bag items for other work. packs and bars are input targets
    per machine. Supply finished belts/inserters and iron/coal in the bag.
    Revisit to refill. Steel collection and red supply remain with the caller.
    A line may be skipped independently. On error inspect receipts before reuse.

    Practice example south of the third lab, away from the future copper belt.
    Confirm current lab, pole, connection and free tiles in this game.
    Supply steel_sites as a list of chosen free NW tiles, or [] to skip steel.

        plan = visit(client, (-10,36), [(-8.5,33.5)], steel_sites,
                     {'iron-plate':40, 'coal':10, 'inserter':2},
                     poles=[(-6.5,32.5)], visit=1)

    """
    _check(
        type(visit) is int
        and visit > 0
        and type(execute) is bool
        and type(packs) is int
        and 1 <= packs <= 20
        and type(bars) is int
        and 1 <= bars <= 10
        and len(labs) <= 3
        and len(steel) <= 4
        and len(poles) <= 10
        and all(type(n) is int and n >= 0 for n in keep.values()),
        "bad request",
    )
    groups, furnaces, occupied = _layout(origin, labs, steel)
    out = dict(plans=[], observed=[], skipped=[], receipts=[], error=None)
    try:
        research = client.observe_research()
        _check(research["ok"] is True, "research unavailable")
        unlocked = {t["name"] for t in research["data"]["completed"]}
        bag = Counter(inventory_counts(client.observe_player()))
        free = bag - Counter(keep)
        network = []
        if groups and GREEN in unlocked:
            specs = [_entity(POLE, p, center=True) for p in poles]
            network = [
                _xy(s["anchor"]) for s, r in zip(specs, _read(client, specs)) if r
            ]
        lines = [(GREEN, g) for g in groups] + [
            ("steel-processing", [f]) for f in furnaces
        ]
        for tech, specs in lines:
            is_green = tech == GREEN
            site = specs[1] if is_green else specs[0]
            anchor = site["anchor"]
            if tech not in unlocked:
                out["skipped"].append((anchor, "locked " + tech))
                continue
            at_lab = None
            build = []
            added = None
            targets = Counter()
            if is_green:
                lab, machine, arm = _read(client, specs)
                if not _powered(lab):
                    out["skipped"].append((anchor, "check lab power"))
                    continue
                at_lab = _items(
                    lab,
                    {"lab_input", "input"},
                    {
                        GREEN,
                        "automation-science-pack",
                        "chemical-science-pack",
                        "military-science-pack",
                        "production-science-pack",
                        "utility-science-pack",
                        "space-science-pack",
                    },
                )[GREEN]
                if not machine and not arm:
                    added = _pole(specs[2], site, network, occupied)
                    if added is None:
                        out["skipped"].append(
                            (anchor, "need a nearby connected small pole")
                        )
                        continue
                    build.extend(added)
                    build.extend(specs[1:])
                else:
                    _check(_feed_ready(lab, machine, arm), "check existing green feed")
                targets.update({BELT: packs, ARM: packs})
            else:
                (machine,) = _read(client, specs)
                if not machine:
                    build.append(site)
                else:
                    _check(
                        machine.get("recipe") in (None, STEEL), "furnace already in use"
                    )
                targets.update({IRON: 5 * bars, "coal": ceil(16 * 90 * bars / 4000)})
            product = GREEN if is_green else STEEL
            current = Counter()
            output = 0
            if machine:
                output = _items(
                    machine, {"output", "crafter_output", "furnace_result"}, {product}
                )[product]
                current = _items(
                    machine,
                    {
                        "input",
                        "crafter_input",
                        "furnace_source",
                        "assembling_machine_input",
                    },
                    {BELT, ARM} if is_green else {IRON},
                )
                if not is_green:
                    current.update(_items(machine, {"fuel"}, {"coal"}))
            out["observed"].append(
                dict(anchor=anchor, product=product, stored=output, lab_green=at_lab)
            )
            if output and (is_green or output + bars > 100):
                out["skipped"].append((anchor, "check output"))
                continue
            feed = targets - current
            cost = Counter(e["name"] for e in build) + feed
            shortage = cost - free
            if shortage:
                out["skipped"].append((anchor, dict(shortage)))
                continue
            if build:
                checks = _results(client.observe_placement(build), len(build))
                if not all(
                    r.get("ok") is True
                    and r.get("can_place") is True
                    and r["requested_anchor"] == e["anchor"]
                    and r["intended_center"] == _center(e)
                    and r["direction"] == e["direction"]
                    for e, r in zip(build, checks)
                ):
                    out["skipped"].append((anchor, "blocked"))
                    continue
            if added:
                network.append(_xy(added[0]["anchor"]))
                occupied.add(network[-1])
            free.subtract(cost)
            out["plans"].append(dict(anchor=anchor, build=build, feed=dict(feed)))
            if not execute:
                continue

            def act(action, payload):
                token = 900000000 + visit * 100 + len(out["receipts"])
                j = route.act(
                    client,
                    [],
                    action,
                    payload,
                    "Supply " + product + " without spending reserves",
                    attempt=token,
                )
                out["receipts"].append(j)
                _check(
                    j["action"] == action and route.confirmed(j, payload),
                    "check " + action,
                )
                return j["results"]

            if build:
                got = act("build", dict(entities=build))
                _check(
                    len(got) == len(build)
                    and all(
                        r["name"] == r["placed_with_item"] == e["name"]
                        and r["actual_center"] == _center(e)
                        and r["direction"] == e["direction"]
                        and r["requested_anchor"] == e["anchor"]
                        for e, r in zip(build, got)
                    ),
                    "build mismatch",
                )
                _check(all(_read(client, build)), "check new buildings")
                if is_green:
                    target = dict(**anchor, recipe=GREEN)
                    (r,) = act("set-recipe", dict(targets=[target]))
                    _check(
                        r["name"] == AM and all(r[k] == v for k, v in target.items()),
                        "recipe mismatch",
                    )
                    lab, machine, arm = _read(client, specs)
                    _check(
                        _feed_ready(lab, machine, arm),
                        "verify new green power and recipe before loading",
                    )
            if feed:
                available = Counter(
                    inventory_counts(client.observe_player())
                ) - Counter(keep)
                _check(not (feed - available), "recheck stock before loading")
            for item, count in feed.items():
                (r,) = act("insert", dict(entity=anchor, item=item, count=count))
                _check(r["entity"] == site["name"], "wrong recipient")
    except (
        ValueError,
        KeyError,
        TypeError,
        AttributeError,
        RuntimeError,
        OSError,
    ) as exc:
        out["error"] = str(exc) or "recheck state"
    return out
