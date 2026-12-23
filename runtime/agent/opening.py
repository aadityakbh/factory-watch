"""Compile the first ten minutes of Zaspar practice from the exported CSV.
Adapted from the shared Fable action reconstruction. The historical furnace and
chest role annotations are hypotheses to check against actual observations.
"""

import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORK = HERE.parent

# Tile footprint (width, height) facing north. The API swaps them for east/west.
SIZE = {
    n: (1, 1)
    for n in (
        "transport-belt",
        "fast-transport-belt",
        "express-transport-belt",
        "underground-belt",
        "fast-underground-belt",
        "inserter",
        "long-handed-inserter",
        "fast-inserter",
        "burner-inserter",
        "small-electric-pole",
        "medium-electric-pole",
        "pipe",
        "pipe-to-ground",
        "iron-chest",
        "steel-chest",
        "wooden-chest",
        "passive-provider-chest",
        "storage-chest",
        "requester-chest",
        "buffer-chest",
        "active-provider-chest",
        "land-mine",
        "programmable-speaker",
        "stone-wall",
    )
}
SIZE.update(
    {
        n: (2, 2)
        for n in ("stone-furnace", "steel-furnace", "burner-mining-drill", "gun-turret")
    }
)
SIZE.update(
    {
        n: (3, 3)
        for n in (
            "electric-mining-drill",
            "assembling-machine-1",
            "assembling-machine-2",
            "assembling-machine-3",
            "lab",
            "chemical-plant",
            "pumpjack",
            "beacon",
            "storage-tank",
            "radar",
            "electric-furnace",
        )
    }
)
SIZE.update(
    {
        "boiler": (3, 2),
        "steam-engine": (3, 5),
        "splitter": (2, 1),
        "fast-splitter": (2, 1),
        "offshore-pump": (1, 2),
        "pump": (1, 2),
        "oil-refinery": (5, 5),
        "roboport": (4, 4),
        "rocket-silo": (9, 9),
    }
)
GROUP = {}
for members in (
    ("stone-furnace", "steel-furnace"),
    ("assembling-machine-1", "assembling-machine-2", "assembling-machine-3"),
    ("transport-belt", "fast-transport-belt", "express-transport-belt"),
    ("underground-belt", "fast-underground-belt"),
    ("splitter", "fast-splitter"),
    ("inserter", "long-handed-inserter", "fast-inserter", "burner-inserter"),
    (
        "iron-chest",
        "steel-chest",
        "wooden-chest",
        "passive-provider-chest",
        "storage-chest",
    ),
    ("pipe",),
    ("pipe-to-ground",),
):
    for m in members:
        GROUP[m] = members[0]
SPAM = {
    "small-electric-pole",
    "pipe-to-ground",
    "underground-belt",
}  # dragging these is auto-spaced by the game
CRAFTERS = {
    "assembling-machine-1",
    "assembling-machine-2",
    "assembling-machine-3",
    "chemical-plant",
    "oil-refinery",
    "rocket-silo",
}
FUEL_ONLY = {
    "burner-mining-drill",
    "boiler",
    "burner-inserter",
}  # hand-fed items can only be fuel
TURNABLE = {
    "transport-belt",
    "fast-transport-belt",
    "inserter",
    "long-handed-inserter",
    "fast-inserter",
    "burner-inserter",
    "burner-mining-drill",
    "electric-mining-drill",
}
DIRNAME = {0: "north", 4: "east", 8: "south", 12: "west"}

# Record inputs that change the game but that the API has no action for.
UNSUPPORTED = {
    "cancel_craft": "cancel a queued hand-craft (queue index only; the item is not in the record)",
    "reset_assembling_machine": "clear a machine recipe",
    "deconstruct": "mark an area for robots to remove",
    "cancel_deconstruct": "cancel a removal order",
    "upgrade": "mark an area for robots to upgrade",
    "undo": "undo the last build/removal",
    "flip_entity": "mirror an entity",
    "set_splitter_priority": "set a splitter priority/filter",
    "set_inventory_bar": "limit the slots of a chest",
    "set_circuit_condition": "set a circuit condition",
    "set_circuit_mode_of_operation": "set a circuit mode",
    "set_behavior_mode": "set a control behaviour",
    "set_pump_fluid_filter": "set a pump fluid filter",
    "switch_inserter_filter_mode_state": "switch an inserter filter mode",
    "set_use_inserter_filters": "turn inserter filters on/off",
    "switch_connect_to_logistic_network": "connect an entity to the logistic network",
    "flush_opened_entity_specific_fluid": "flush a fluid from a machine",
    "change_programmable_speaker_parameters": "configure a speaker",
    "wire_dragging": "drag a wire between poles",
    "toggle_driving": "enter or leave a vehicle (the API refuses every action while driving)",
    "use_item": "use a held item on the world (grenade, capsule, repair pack, ...)",
    "change_shooting_state": "start or stop shooting",
    "change_picking_state": "start or stop picking items up from the ground",
}
GUI_MOVES = {
    "inventory_transfer",
    "stack_transfer",
    "inventory_split",
    "stack_split",
    "cursor_transfer",
    "cursor_split",
}
# Inputs with no effect on the game world, or folded into another line. Never translated.
IGNORED_NOTE = "camera, selection, menus, walking keys, quick-bar setup, chat/console, and blueprint-tool bookkeeping"


def clock(tick):
    s = tick // 60
    return "%02d:%02d" % (s // 60, s % 60)


def anchor_of(name, cx, cy, d):
    """Top-left tile for the API from the record's centre. None when the centre is off the item's grid."""
    w, h = SIZE[name]
    if d in (4, 12):
        w, h = h, w
    ax, ay = cx - w / 2, cy - h / 2
    if abs(ax - round(ax)) > 1e-6 or abs(ay - round(ay)) > 1e-6:
        return None
    return int(round(ax)), int(round(ay)), w, h


class Out:
    def __init__(self):
        self.lines = []
        self.dropped = (
            Counter()
        )  # record inputs deliberately not turned into a line, by reason
        self.build_bucket = (
            Counter()
        )  # every record build input lands in exactly one bucket

    def add(self, row, action, payload, conf, note, mkey=None, merge=None, extra=None):
        """Append one line for one record input. (mkey/merge are accepted and ignored: nothing is folded.)"""
        tick, ino = int(row["tick"]), int(row["input_no"])
        line = dict(
            n=len(self.lines) + 1,
            record_tick=tick,
            record_time=clock(tick),
            input_no=ino,
            action=action,
            payload=payload,
            confidence=conf,
            note=note,
        )
        if extra:
            line.update(extra)
        self.lines.append(line)
        return line

    def write(self, path, until=None):
        n = 0
        with open(path, "w") as f:
            for line in self.lines:
                if until is not None and line["record_tick"] >= until:
                    break
                f.write(
                    json.dumps(
                        {k: v for k, v in line.items() if not k.startswith("_")},
                        separators=(",", ":"),
                    )
                    + "\n"
                )
                n += 1
        return n


class World:
    """What the follow list itself has placed so far, by tile. Only used to name targets and to spot clashes."""

    def __init__(self):
        self.tiles = {}

    def at(self, x, y):
        return self.tiles.get((math.floor(x), math.floor(y)))

    def place(self, name, cx, cy, d, n):
        ax, ay, w, h = anchor_of(name, cx, cy, d)
        e = dict(
            name=name,
            cx=cx,
            cy=cy,
            dir=d,
            n=n,
            recipe=None,
            tiles=[(i, j) for i in range(ax, ax + w) for j in range(ay, ay + h)],
        )
        for t in e["tiles"]:
            self.tiles[t] = e
        return e

    def remove(self, e):
        for t in e["tiles"]:
            if self.tiles.get(t) is e:
                del self.tiles[t]

    def clash(self, name, cx, cy, d):
        ax, ay, w, h = anchor_of(name, cx, cy, d)
        seen = []
        for i in range(ax, ax + w):
            for j in range(ay, ay + h):
                e = self.tiles.get((i, j))
                if e is not None and all(e is not s for s in seen):
                    seen.append(e)
        return seen


def tile(v):
    return math.floor(float(v))


def describe(e):
    return (
        "%s (follow line %d, centre %g,%g)" % (e["name"], e["n"], e["cx"], e["cy"])
        if e
        else "nothing this list placed"
    )


# --------------------------------------------------------------------------------------------- Zaspar


def zaspar(out):
    rows = list(
        csv.DictReader((WORK / "generated/wr_zaspar_actions.csv").open(newline=""))
    )
    burn = {
        "furnaces": [
            {"x": 27, "y": -74, "role": "iron"},
            {"x": 27, "y": -72, "role": "iron"},
            {"x": 27, "y": -70, "role": "iron"},
            {"x": 27, "y": -68, "role": "iron"},
            {"x": 27, "y": -66, "role": "iron"},
            {"x": 27, "y": -64, "role": "iron"},
            {"x": 27, "y": -62, "role": "iron"},
            {"x": 27, "y": -60, "role": "iron"},
            {"x": 33, "y": -74, "role": "iron"},
            {"x": 33, "y": -72, "role": "iron"},
            {"x": 33, "y": -70, "role": "iron"},
            {"x": 33, "y": -68, "role": "iron"},
            {"x": 33, "y": -66, "role": "iron"},
            {"x": 33, "y": -64, "role": "iron"},
            {"x": 33, "y": -62, "role": "iron"},
            {"x": 33, "y": -60, "role": "iron"},
            {"x": 2, "y": -75, "role": "copper"},
            {"x": 2, "y": -73, "role": "copper"},
            {"x": 2, "y": -71, "role": "copper"},
            {"x": 2, "y": -69, "role": "copper"},
            {"x": 2, "y": -67, "role": "copper"},
            {"x": 2, "y": -65, "role": "copper"},
            {"x": 2, "y": -63, "role": "copper"},
            {"x": 2, "y": -61, "role": "copper"},
        ],
        "chests": [{"x": -0.5, "y": -96.5, "role": "stone"}],
        "through_tick": 21023,
    }
    role = {}
    for kind in ("furnaces", "chests"):
        for e in burn[kind]:
            role[(float(e["x"]), float(e["y"]))] = e["role"]
    ROLE_ITEM = {"iron": "iron-plate", "copper": "copper-plate", "stone": "stone"}
    burner_phase_end = burn["through_tick"]
    # Opening wrecks, as reported by the team that decoded the run (contents seen in their probe of the start).
    WRECK = {
        40: ("firearm-magazine", "8 magazines"),
        126: None,
        129: ("iron-plate", "3 iron plates"),
        149: ("iron-plate", "2 iron plates"),
        177: ("iron-plate", "1 iron plate"),
        210: ("iron-plate", "2 iron plates"),
    }
    first_build_tick = min(int(r["tick"]) for r in rows if r["kind"] == "build")
    roboport_tick = min(
        [
            int(r["tick"])
            for r in rows
            if r["kind"] == "build" and r["subject"] == "roboport"
        ]
        or [10**9]
    )
    stop_tick = {}
    pending = None
    for r in rows:
        if r["action"] == "begin_mining":
            pending = r
        elif r["action"] == "stop_mining" and pending is not None:
            stop_tick[pending["input_no"]] = int(r["tick"])
            pending = None
    # research: net out requests that were cancelled (the API cannot cancel). Cancels carry no name, so
    # the only safe statement is how many there were; requests are all emitted, repeats are flagged.
    w = World()
    hand = "empty"  # 'empty' | 'item' | 'unknown'   (the record names the held item only on build rows)
    gui = None  # entity whose window is open, or ('tile', x, y)
    copied = None  # entity last used as the source of copy-settings
    drag = None  # (item, last x, last y) of the running drag of an auto-spaced item
    wrecks_seen = {}
    asked = set()
    last_research_tick = None

    for r in rows:
        a, tick, kind = r["action"], int(r["tick"]), r["kind"]
        has_xy = r["x"] != ""
        x = float(r["x"]) if has_xy else None
        y = float(r["y"]) if has_xy else None

        if a == "stop_drag_build":
            drag = None
            continue
        if a == "clear_cursor":
            hand = "empty"
            continue
        if a in (
            "quick_bar_pick_slot",
            "pipette",
            "spawn_item",
            "set_ghost_cursor",
            "activate_paste",
            "copy",
            "alternative_copy",
            "setup_blueprint",
        ):
            hand = "item"
            continue
        if a == "open_gui":
            gui = (w.at(x, y), x, y) if has_xy else (None, None, None)
            continue
        if a in ("close_gui", "open_character_gui"):
            gui = None
            continue

        if kind == "build":
            build_zaspar(out, w, r, x, y, drag, roboport_tick)
            name = r["subject"]
            if r["build_mode"] == "normal" and name in SPAM:
                drag = (name, x, y)
            else:
                drag = None
            hand = "item"
            continue
        drag = drag  # other inputs do not end a drag; only stop_drag_build or a different build does

        if a == "fast_entity_transfer" or a == "fast_entity_split":
            half = a == "fast_entity_split"
            tx, ty = tile(x), tile(y)
            ent = {"entity": {"x": tx, "y": ty}}
            if tick < first_build_tick:
                key = (tx, ty)
                got = WRECK.get(tick, "unknown")
                if key in wrecks_seen:
                    first = wrecks_seen[key]
                    out.add(
                        r,
                        "extract",
                        dict(ent, item=first["payload"]["item"], count="all"),
                        first["confidence"],
                        'Repeat take-all click on the crash-site wreck at tile (%d,%d), already emptied by follow line %d. Expected to return nothing; a "source_empty" answer here is normal.'
                        % (tx, ty, first["n"]),
                        extra={"soft_fail": True},
                    )
                    continue
                if got is None:
                    wrecks_seen[key] = out.add(
                        r,
                        "extract",
                        dict(ent, item="iron-plate", count="all"),
                        "inferred",
                        'Take-all click on the crash-site wreck at tile (%d,%d). The decoding team saw this wreck EMPTY at the start, so this is expected to return nothing ("source_empty" is normal).'
                        % (tx, ty),
                        extra={"soft_fail": True},
                    )
                    continue
                if got == "unknown":
                    wrecks_seen[key] = out.add(
                        r,
                        "extract",
                        dict(ent, item=None, count="all"),
                        "hole",
                        "Take-all click on a crash-site wreck at tile (%d,%d). Contents not known. Fill by looking at the wreck in the live game."
                        % (tx, ty),
                    )
                    continue
                wrecks_seen[key] = out.add(
                    r,
                    "extract",
                    dict(ent, item=got[0], count="all"),
                    "inferred",
                    "Take-all click on the crash-site wreck at tile (%d,%d). The record does not name items; the decoding team saw %s in this wreck at the start. (Extract leaves the wreck standing; mining a wreck is a different action and is not what the record did.)"
                    % (tx, ty, got[1]),
                )
                continue
            e = w.at(x, y)
            what = "half" if half else "all"
            if hand == "empty" and not half:
                item = why = None
                if (
                    e
                    and e["name"] in ("stone-furnace", "wooden-chest")
                    and (e["cx"], e["cy"]) in role
                    and ROLE_ITEM.get(role[(e["cx"], e["cy"])])
                ):
                    item = ROLE_ITEM[role[(e["cx"], e["cy"])]]
                    why = (
                        "the opening guide (grading/zaspar_burners.json) puts this %s on the %s line"
                        % (e["name"], role[(e["cx"], e["cy"])])
                    )
                elif e and e["name"] in CRAFTERS and e["recipe"]:
                    item = e["recipe"]
                    why = (
                        "this machine was given the recipe %s earlier in this list"
                        % e["recipe"]
                    )
                elif e and e["name"] == "burner-mining-drill":
                    item = "coal"
                    why = "a burner drill holds nothing but its fuel (the record harvests coal this way from drills that feed each other), and the saved counters show coal, not wood, being burned"
                if item:
                    out.add(
                        r,
                        "extract",
                        dict(ent, item=item, count="all"),
                        "inferred",
                        'Take-all click with an empty hand (cursor cleared just before) on %s. Item inferred: %s. The record often clicks several times while waiting for output; a "source_empty" answer is normal and the driver moves on.'
                        % (describe(e), why),
                        extra={"soft_fail": True},
                    )
                    continue
                out.add(
                    r,
                    "extract",
                    dict(ent, item=None, count="all"),
                    "hole",
                    "Take-all click with an empty hand on tile (%d,%d): %s. The record does not say which items came out. Fill by observing that entity in the live game."
                    % (tx, ty, describe(e)),
                    mkey=("xh", tx, ty),
                )
                continue
            guess = "coal" if (e and e["name"] in FUEL_ONLY) else None
            if guess:
                out.add(
                    r,
                    "insert",
                    dict(ent, item=guess, count="held"),
                    "hole",
                    "Quick transfer of %s the held stack onto %s. The record names neither item nor amount. This entity takes only fuel, so the item is coal; the amount (the stack in hand, 50 at most) is unknown. The driver can fill it live with --resolve-live (puts in what the player carries, up to %d)."
                    % (
                        "half of" if half else "all of",
                        describe(e),
                        25 if half else 50,
                    ),
                    extra={
                        "driver_can_resolve": "insert-held",
                        "resolve_cap": 25 if half else 50,
                    },
                )
            else:
                out.add(
                    r,
                    "insert",
                    dict(ent, item=None, count=None),
                    "hole",
                    "Quick transfer (%s of the held stack, or take-%s if the hand was empty) on tile (%d,%d): %s. Held item and amount are not in the record. Fill from the player inventory and the entity in the live game."
                    % (what, what, tx, ty, describe(e)),
                )
            hand = "unknown"
            continue

        if a == "drop_item":
            tx, ty = tile(x), tile(y)
            e = w.at(x, y)
            ent = {"entity": {"x": tx, "y": ty}}

            def more(line):
                if line["payload"].get("count") is not None:
                    line["payload"]["count"] += 1

            if e and e["name"] in FUEL_ONLY:
                out.add(
                    r,
                    "insert",
                    dict(ent, item="coal", count=1),
                    "inferred",
                    "One single-item drop (one key press) onto %s. The record does not name the item; this entity takes only fuel, and the saved counters show coal burned and no wood burned in the opening."
                    % describe(e),
                    mkey=("d", id(e)),
                    merge=more,
                )
            elif e and e["name"] == "stone-furnace" and tick <= burner_phase_end:
                out.add(
                    r,
                    "insert",
                    dict(ent, item="coal", count=1),
                    "inferred",
                    "One single-item drop (one key press) onto %s during the burner opening. Item not in the record; coal assumed because the drill in front already delivers the ore and the furnace needs fuel. Could be ore."
                    % describe(e),
                    mkey=("d", id(e)),
                    merge=more,
                )
            else:
                out.add(
                    r,
                    "insert",
                    dict(ent, item=None, count=None),
                    "hole",
                    "Single-item drop at (%.2f,%.2f): %s. Held item not in the record. Fill from the cursor item in the live game or a replay of the save."
                    % (x, y, describe(e)),
                    mkey=("dh", tx, ty),
                )
            continue

        if a == "begin_mining":
            dur = stop_tick.get(r["input_no"])
            held = ("%.1f s" % ((dur - tick) / 60)) if dur else "unknown time"
            if not has_xy:
                out.add(
                    r,
                    "mine",
                    {"targets": [{"x": None, "y": None}]},
                    "hole",
                    "Mine key held %s; no selected tile was decoded for this input."
                    % held,
                )
                continue
            tx, ty = tile(x), tile(y)
            e = w.at(x, y)
            if e:
                out.add(
                    r,
                    "mine",
                    {
                        "targets": [
                            {"x": tx, "y": ty, "kind": "entity", "name": e["name"]}
                        ]
                    },
                    "inferred",
                    "Mine key held %s on the tile of %s: read as picking that piece back up. Tile comes from the selection track, an estimate."
                    % (held, describe(e)),
                )
                if dur is None or dur - tick >= 15:
                    w.remove(e)
            else:
                out.add(
                    r,
                    "mine",
                    {"targets": [{"x": tx, "y": ty}]},
                    "inferred",
                    "Mine key held %s on tile (%d,%d) (selection track, an estimate). The record does not say what stood there. One job removes one rock or tree whole, or digs ONE piece of ore; if it was ore the record dug about one piece per 2 s held."
                    % (held, tx, ty),
                )
            continue

        if kind == "craft" and a == "craft":
            if r["count"] == "max":
                out.add(
                    r,
                    "craft",
                    {"item": r["subject"], "count": "max"},
                    "hole",
                    "Craft-all request: the number depends on the inventory at that moment, which the record does not hold, and the API needs a number. The driver can fill it live with --resolve-live (asks the API how many are craftable, then crafts that many).",
                    extra={"driver_can_resolve": "craft-max"},
                )
            else:
                out.add(
                    r,
                    "craft",
                    {"item": r["subject"], "count": int(r["count"])},
                    "recorded",
                    "Hand-craft request; count is recipe runs, as in the record.",
                )
            continue

        if a == "start_research":
            note = "Research request as recorded."
            if r["subject"] in asked:
                note += " Asked a second time in the record (an earlier request was cancelled or already queued); the API refuses a technology that is already queued or done."
            if last_research_tick is not None and tick - last_research_tick < 600:
                note += " Queued in a burst behind other requests: the API refuses any technology whose prerequisite is not finished yet, so this may have to wait."
            asked.add(r["subject"])
            last_research_tick = tick
            out.add(r, "research", {"technology": r["subject"]}, "recorded", note)
            continue
        if a == "cancel_research":
            out.add(
                r,
                "unsupported",
                None,
                "hole",
                "Record cancels a queued research (which one is not decoded). The API cannot cancel or reorder research.",
            )
            continue

        if a == "setup_assembling_machine":
            tx, ty = tile(x), tile(y)
            e = w.at(x, y)
            payload = {"targets": [{"x": tx, "y": ty, "recipe": r["subject"]}]}
            if e and e["name"] in CRAFTERS:
                e["recipe"] = r["subject"]
                out.add(
                    r,
                    "set-recipe",
                    payload,
                    "inferred",
                    "Recipe is recorded. The machine is not: the tile is where the window was opened (selection estimate), and it lies inside %s."
                    % describe(e),
                )
            else:
                out.add(
                    r,
                    "set-recipe",
                    payload,
                    "hole",
                    "Recipe is recorded, the machine is not. Estimated window tile (%d,%d) holds %s, so the target is unconfirmed (it may be a robot-built or unresolved machine). Fill by checking which machine holds this recipe in a replay of the save."
                    % (tx, ty, describe(e)),
                )
            continue
        if a == "copy_entity_settings":
            copied = (w.at(x, y), x, y) if has_xy else None
            continue
        if a == "paste_entity_settings":
            tx, ty = tile(x), tile(y)
            e = w.at(x, y)
            src = copied[0] if copied else None
            if (
                e
                and src
                and e["name"] in CRAFTERS
                and src["name"] in CRAFTERS
                and src["recipe"]
            ):
                e["recipe"] = src["recipe"]
                out.add(
                    r,
                    "set-recipe",
                    {"targets": [{"x": tx, "y": ty, "recipe": src["recipe"]}]},
                    "inferred",
                    "Settings pasted onto %s from %s, which was given the recipe %s earlier in this list. Both tiles are selection estimates."
                    % (describe(e), describe(src), src["recipe"]),
                )
            else:
                out.add(
                    r,
                    "set-recipe",
                    {"targets": [{"x": tx, "y": ty, "recipe": None}]},
                    "hole",
                    "Settings pasted onto tile (%d,%d): %s; copied from %s. What was pasted (recipe, filter, limit) is not in the record."
                    % (
                        tx,
                        ty,
                        describe(e),
                        describe(src) if src else "an unknown source",
                    ),
                )
            continue
        if a == "rotate_entity":
            if has_xy and w.at(x, y):
                e = w.at(x, y)
                out.add(
                    r,
                    "rotate",
                    {"targets": [{"x": tile(x), "y": tile(y)}]},
                    "inferred",
                    "Rotate key on %s (selection estimate). One quarter turn; whether it was the reverse-rotate key is not decoded."
                    % describe(e),
                )
            else:
                out.add(
                    r,
                    "rotate",
                    {
                        "targets": [
                            {
                                "x": tile(x) if has_xy else None,
                                "y": tile(y) if has_xy else None,
                            }
                        ]
                    },
                    "hole",
                    "Rotate key; the selected tile holds nothing this list placed, so the target is unknown.",
                )
            continue
        if a == "launch_rocket":
            silo = [
                e
                for e in {id(v): v for v in w.tiles.values()}.values()
                if e["name"] == "rocket-silo"
            ]
            if silo:
                e = silo[-1]
                out.add(
                    r,
                    "launch-rocket",
                    {"targets": [{"x": math.floor(e["cx"]), "y": math.floor(e["cy"])}]},
                    "inferred",
                    "The only launch input in the record. It carries no position; target is the one silo this list placed (%s)."
                    % describe(e),
                )
            else:
                out.add(
                    r,
                    "launch-rocket",
                    {"targets": [{"x": None, "y": None}]},
                    "hole",
                    "The only launch input in the record. It carries no position and this list placed no silo by hand.",
                )
            continue
        if a in GUI_MOVES:
            if gui and gui[1] is not None:
                e = gui[0]
                out.add(
                    r,
                    "insert",
                    {
                        "entity": {"x": tile(gui[1]), "y": tile(gui[2])},
                        "item": None,
                        "count": None,
                    },
                    "hole",
                    "Items moved inside the open window of tile (%d,%d): %s. Direction (into or out of it), item and amount are not in the record."
                    % (tile(gui[1]), tile(gui[2]), describe(e)),
                    mkey=("g", tile(gui[1]), tile(gui[2])),
                )
            else:
                out.dropped["item moves inside the player's own inventory window"] += 1
                if a in ("cursor_transfer", "cursor_split"):
                    hand = "unknown"
            continue
        if a in UNSUPPORTED:
            where = ""
            if r["area_x0"]:
                where = " Area (%s,%s) to (%s,%s)." % (
                    r["area_x0"],
                    r["area_y0"],
                    r["area_x1"],
                    r["area_y1"],
                )
            elif has_xy:
                where = " At (%.2f,%.2f)." % (x, y)
            out.add(
                r,
                "unsupported",
                None,
                "hole",
                'Record input "%s": %s. The API has no such action.%s'
                % (a, UNSUPPORTED[a], where),
                mkey=("u", a)
                if a
                in (
                    "change_shooting_state",
                    "use_item",
                    "change_picking_state",
                    "wire_dragging",
                )
                else None,
            )
            continue
        out.dropped["not a game action: " + IGNORED_NOTE] += 1


# Clicks the decoding team identified as made before the item could be afforded. Kept in the list, never sent.
EARLY_CLICKS = {
    375: "the second burner drill is clicked here before it can be afforded (the drill is crafted by input 397); the real placement is the second click, input 418."
}


def build_zaspar(out, w, r, x, y, drag, roboport_tick):
    name, d, mode, oc, tick = (
        r["subject"],
        int(r["direction"]),
        r["build_mode"],
        r["model_outcome"],
        int(r["tick"]),
    )
    centre = "centre (%g,%g) facing %s" % (x, y, DIRNAME[d])
    if oc == "unresolved":
        cand = (
            (
                " The last decoded cursor item was %s (a clue, may be wrong)."
                % r["cursor_candidate"]
            )
            if r["cursor_candidate"]
            else ""
        )
        if r["unresolved"] == "copy_or_blueprint":
            out.build_bucket[
                "hole: blueprint or copy-paste, contents not in the record"
            ] += 1
            out.add(
                r,
                "copy-ghosts",
                {"source": None, "destination": None},
                "hole",
                "Paste of a copied area or blueprint at %s (%s mode). What it contained is not in the record. Fill from a replay of the save: the entities that appear around this point at this time."
                % (centre, mode),
            )
        else:
            out.build_bucket[
                "hole: item in hand not identified (%s)" % r["unresolved"]
            ] += 1
            out.add(
                r,
                "build",
                {"entities": [{"name": None, "anchor": None, "direction": d}]},
                "hole",
                "Build click at %s; the item in hand could not be identified (%s).%s Fill from a replay of the save."
                % (centre, r["unresolved"], cand),
            )
        return
    if name == "car":
        out.build_bucket["hole: vehicle (API cannot drive)"] += 1
        out.add(
            r,
            "unsupported",
            None,
            "hole",
            "Record places a car at %s. The API has no driving and refuses every action while the player is in a vehicle."
            % centre,
        )
        return
    if name not in SIZE:
        out.build_bucket["hole: unknown footprint"] += 1
        out.add(
            r,
            "build",
            {"entities": [{"name": name, "anchor": None, "direction": d}]},
            "hole",
            "Build click at %s; footprint of %s not in the table." % (centre, name),
        )
        return
    an = anchor_of(name, x, y, d)
    if an is None:
        out.build_bucket["hole: centre does not sit on the item grid"] += 1
        out.add(
            r,
            "build",
            {"entities": [{"name": name, "anchor": None, "direction": d}]},
            "hole",
            "Build click at %s; that centre is off the tile grid for %s, so either the item guess is wrong or it was placed off-grid, which the API cannot do."
            % (centre, name),
        )
        return
    payload = {
        "entities": [{"name": name, "anchor": {"x": an[0], "y": an[1]}, "direction": d}]
    }
    if mode != "normal":
        if tick < roboport_tick:
            out.build_bucket["hole: ghost request before any roboport existed"] += 1
            out.add(
                r,
                "build",
                payload,
                "hole",
                "Ghost request (%s mode) for %s at %s, made before the record had any roboport. The record does not show it ever being built; a later normal click on the same tile appears as its own line."
                % (mode, name, centre),
            )
            return
        clash = [e for e in w.clash(name, x, y, d)]
        if clash and not all(
            e["cx"] == x
            and e["cy"] == y
            and GROUP.get(e["name"], e["name"]) == GROUP.get(name, name)
            for e in clash
        ):
            out.build_bucket[
                "hole: ghost request on a tile this list already filled"
            ] += 1
            out.add(
                r,
                "build",
                payload,
                "hole",
                "Ghost request (%s mode) for %s at %s, but this list already has %s there."
                % (mode, name, centre, describe(clash[0])),
            )
            return
        if clash and clash[0]["name"] == name:
            out.build_bucket[
                "dropped: ghost request repeating a piece already there"
            ] += 1
            return
        for e in clash:
            w.remove(e)
        out.build_bucket[
            "build, inferred: ghost request for robots, sent as a hand build"
        ] += 1
        line = out.add(
            r,
            "build",
            payload,
            "inferred",
            "Record laid a GHOST of %s here (%s mode%s) for robots to build; when or whether they built it is not in the record. Sent as an ordinary hand build. Item from cursor tracking."
            % (name, mode, ", from the map view" if r["remote"] == "1" else ""),
        )
        w.place(name, x, y, d, line["n"])
        return
    same = w.at(x, y)
    if oc == "repeat":
        if same and same["name"] == name and same["cx"] == x and same["cy"] == y:
            earlier = same.setdefault("lines", [same["n"]])
            for m in earlier:
                first = out.lines[m - 1]
                first["soft_fail"] = True
                first.setdefault("repeated_by_line", []).append(len(out.lines) + 1)
            if same["dir"] != d and name in TURNABLE:
                turns = ((d - same["dir"]) % 16) // 4
                out.build_bucket[
                    "build-or-rotate, inferred: same item re-clicked on its own tile facing another way"
                ] += 1
                line = out.add(
                    r,
                    "build",
                    payload,
                    "inferred",
                    "Record clicked %s again on its own tile at %s (earlier click faced %s). If an earlier click (follow line %s) placed it, the driver sends %d quarter turn(s) instead, which is what the game does on such a click; if not, this is the real placement."
                    % (name, centre, DIRNAME[same["dir"]], earlier, turns),
                    extra={
                        "if_line_done": list(earlier),
                        "then": {
                            "action": "rotate",
                            "payload": {
                                "targets": [{"x": math.floor(x), "y": math.floor(y)}]
                                * turns
                            },
                        },
                    },
                )
                same["dir"] = d
            else:
                out.build_bucket[
                    "build, inferred: repeat click, sent only if the earlier click did not place it"
                ] += 1
                line = out.add(
                    r,
                    "build",
                    payload,
                    "inferred",
                    "Record clicked %s again at %s. Clicks are requests, not receipts: if an earlier click (follow line %s) placed it the driver skips this one; if that click failed (for example the item was not yet crafted) this is the real placement."
                    % (name, centre, earlier),
                    extra={"if_line_done": list(earlier), "then": {"action": "skip"}},
                )
            earlier.append(line["n"])
            return
        out.build_bucket["hole: repeat click where this list has no such piece"] += 1
        out.add(
            r,
            "build",
            payload,
            "hole",
            "Repeat click for %s at %s. The first click at this spot was not turned into a build (it was a hole, or the piece was removed), so whether this one placed anything is unknown."
            % (name, centre),
        )
        return
    # first normal click on this item+centre: a candidate, never a receipt
    if (
        name in SPAM
        and drag
        and drag[0] == name
        and max(abs(x - drag[1]), abs(y - drag[2])) <= 1.01
    ):
        out.build_bucket[
            "hole: later click of a dragged pole/underground run (game auto-spaces and refuses most)"
        ] += 1
        out.add(
            r,
            "build",
            payload,
            "hole",
            "Part of a drag of %s at %s. While dragging, the game places these only at its own spacing and refuses the clicks in between; which clicks were accepted is not in the record (in JeHor's verified record 1,967 of 2,568 dragged pole clicks were refused). Fill from a replay of the save."
            % (name, centre),
        )
        return
    clash = w.clash(name, x, y, d)
    if clash:
        if all(
            e["cx"] == x
            and e["cy"] == y
            and GROUP.get(e["name"], e["name"]) == GROUP.get(name, name)
            for e in clash
        ):
            for e in clash:
                w.remove(e)
            out.build_bucket[
                "build, inferred: replaces a piece of the same family in place"
            ] += 1
            line = out.add(
                r,
                "build",
                payload,
                "inferred",
                "First normal click for %s here; it sits exactly on %s, which the game swaps in place. Item from cursor tracking (%s); never confirmed as placed."
                % (name, describe(clash[0]), r["item_basis"]),
            )
            w.place(name, x, y, d, line["n"])
            return
        out.build_bucket[
            "hole: tile already filled by an earlier line of this list"
        ] += 1
        out.add(
            r,
            "build",
            payload,
            "hole",
            "First normal click for %s at %s, but this list already has %s on those tiles. Either the record removed that piece first (removals by planner or robots are not decoded) or the game refused this click."
            % (name, centre, describe(clash[0])),
        )
        return
    out.build_bucket[
        "build, inferred: first normal click, item from cursor tracking"
    ] += 1
    extra = ""
    if name in SPAM:
        extra = " Single click or first click of a drag (in JeHor's verified record 291 of 305 such first clicks were placed)."
    elif name == "land-mine":
        extra = " Defence against biters; the API cannot fight."
    line = out.add(
        r,
        "build",
        payload,
        "inferred",
        "First normal click for %s at %s. Position and facing are recorded; the item comes from cursor tracking (%s) and the click was never confirmed as placed.%s"
        % (name, centre, r["item_basis"], extra),
    )
    if int(r["input_no"]) in EARLY_CLICKS:
        line["skip"] = "early-click"
        line["note"] = (
            "EARLY CLICK, not sent: "
            + EARLY_CLICKS[int(r["input_no"])]
            + " "
            + line["note"]
        )
    w.place(name, x, y, d, line["n"])


if __name__ == "__main__":
    out = Out()
    zaspar(out)
    print(out.write(WORK / "generated/opening_zaspar.jsonl", 36000))
