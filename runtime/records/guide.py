"""Compile offline practice guides from the pinned records/export.py output.

Adapted from Fable's follow_build and follow_build_jehor. Each output job
keeps its source input ID, confidence, and any known skip condition. There is
no game connection. The guide describes hypotheses, not execution receipts.
"""

import argparse
import csv
import hashlib
import json
import math
import tempfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent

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

    def finish(self):
        """Add-only bookkeeping fields (the first lines of the Zaspar list are already in use; nothing is renamed)."""
        last_tick, last_craft = None, {}
        for line in self.lines:
            line["gap_ticks"] = (
                0 if last_tick is None else line["record_tick"] - last_tick
            )
            last_tick = line["record_tick"]
            p = line.get("payload") or {}
            if line["confidence"] != "hole" and line["action"] == "build":
                item = p["entities"][0]["name"]
                line.setdefault("needs", {item: 1})
                if item in last_craft:
                    line["part_from_line"] = last_craft[item]
            elif (
                line["confidence"] != "hole"
                and line["action"] == "insert"
                and type(p.get("count")) is int
            ):
                line.setdefault("needs", {p["item"]: p["count"]})
            if line["action"] == "craft" and p.get("item"):
                last_craft[p["item"]] = line["n"]

    def write(self, path, until=None):
        self.finish()
        n = 0
        with open(path, "w", encoding="utf-8") as f:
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


def annotate_mines(out, rows, live=None, wood_note=""):
    """Add-only fields on every mine line: what the hold was for, how sure, and a look-first rule."""
    live = live or {}
    by_no = {int(r["input_no"]): i for i, r in enumerate(rows)}
    cover = {}
    for line in out.lines:
        if (
            line["action"] == "build"
            and line["confidence"] != "hole"
            and not line.get("skip")
        ):
            e = line["payload"]["entities"][0]
            wd, ht = SIZE[e["name"]]
            if e["direction"] in (4, 12):
                wd, ht = ht, wd
            for i in range(e["anchor"]["x"], e["anchor"]["x"] + wd):
                for j in range(e["anchor"]["y"], e["anchor"]["y"] + ht):
                    cover.setdefault((i, j), []).append(
                        (line["record_tick"], line["n"], e["name"])
                    )
    for line in out.lines:
        if line["action"] != "mine":
            continue
        i = by_no[line["input_no"]]
        tick = line["record_tick"]
        j, stop, marks, also = i + 1, None, [], []
        while j < len(rows) and j < i + 400:
            a = rows[j]["action"]
            if a == "stop_mining":
                stop = int(rows[j]["tick"])
                break
            if a.startswith("selected_entity_changed"):
                marks.append((int(rows[j]["tick"]), True))
                if rows[j]["x"] != "":
                    also.append(
                        {
                            "x": math.floor(float(rows[j]["x"])),
                            "y": math.floor(float(rows[j]["y"])),
                            "at_tick": int(rows[j]["tick"]),
                            "input_no": int(rows[j]["input_no"]),
                        }
                    )
            elif a == "selected_entity_cleared":
                marks.append((int(rows[j]["tick"]), False))
            j += 1
        if stop is None:
            line["purpose"] = {
                "what": "unknown",
                "certainty": "low",
                "why": "no matching release of the mine key was found",
            }
            line["target_basis"], line["observe_first"], line["target_certainty"] = (
                "cursor-estimate",
                True,
                "uncertain",
            )
            continue
        hold = stop - tick
        stretches, start, on = [], tick, True
        for t, selected in marks:
            if on:
                stretches.append(t - start)
            start, on = t, selected
        if on:
            stretches.append(stop - start)
        secs = [round(v / 60, 2) for v in stretches if v > 0]

        def kind(sec):
            return (
                "tree"
                if 0.8 <= sec <= 1.9
                else "big rock"
                if 3.6 <= sec <= 4.9
                else "huge rock"
                if 5.5 <= sec <= 7.3
                else "?"
            )

        kinds = [
            kind(v) for v in secs if v >= 0.4
        ]  # shorter stretches are the cursor passing over something
        nxt = None
        k = j
        while k < len(rows) and int(rows[k]["tick"]) - stop <= 1800:
            if rows[k]["action"] == "craft":
                nxt = rows[k]["subject"]
                break
            k += 1
        t0 = line["payload"]["targets"][0]
        later = [c for c in cover.get((t0.get("x"), t0.get("y")), []) if c[0] >= tick]
        times = "held %.1f s" % (hold / 60) + (
            ""
            if len(secs) <= 1
            else ", in %d stretches of %s s as the cursor moved to other things"
            % (len(secs), "/".join("%g" % v for v in secs))
        )
        ref = " (by hand: a tree takes 1.1 s, a big rock 4 s, a huge rock 6 s, one ore 2 s)"
        if t0.get("kind") == "entity":
            purpose = {
                "what": "pick-up-own-piece",
                "certainty": "high",
                "why": "the tile holds a piece this list placed (%s); %s"
                % (t0.get("name"), times),
            }
        elif hold <= 20:
            purpose = {
                "what": "unknown",
                "certainty": "low",
                "why": "%s: too short to mine anything but a building; a mis-click or an interrupted hold"
                % times,
            }
        elif later and later[0][0] - tick <= 1800:
            purpose = {
                "what": "clear-tile",
                "certainty": "medium",
                "why": "%s; %.0f s later follow line %d builds %s over this tile, so something stood in the way%s"
                % (times, (later[0][0] - tick) / 60, later[0][1], later[0][2], ref),
            }
        elif kinds and "huge rock" in kinds:
            purpose = {
                "what": "stone",
                "certainty": "high" if nxt == "stone-furnace" else "medium",
                "why": "%s, the time one huge rock takes (stone and coal)%s%s"
                % (
                    times,
                    "; the next craft is stone furnaces"
                    if nxt == "stone-furnace"
                    else "",
                    ref,
                ),
            }
        elif kinds and all(v == "big rock" for v in kinds):
            purpose = {
                "what": "stone",
                "certainty": "high"
                if nxt == "stone-furnace" and len(kinds) == 1
                else "medium",
                "why": "%s, the time %s (stone)%s%s"
                % (
                    times,
                    "one big rock takes"
                    if len(kinds) == 1
                    else "%d big rocks take, one after another" % len(kinds),
                    "; the next craft is stone furnaces"
                    if nxt == "stone-furnace"
                    else "",
                    ref,
                ),
            }
        elif kinds and all(v == "tree" for v in kinds):
            purpose = {
                "what": "wood",
                "certainty": "medium",
                "why": "%s, each the time one tree takes%s%s" % (times, wood_note, ref),
            }
        else:
            purpose = {
                "what": "unknown",
                "certainty": "low",
                "why": "%s; matches no single rock or tree, so several things or ore%s"
                % (times, ref),
            }
        if later and purpose["what"] != "clear-tile" and t0.get("kind") != "entity":
            purpose["why"] += (
                "; much later (%s) follow line %d builds %s over this tile"
                % (
                    clock(later[0][0]),
                    later[0][1],
                    later[0][2],
                )
            )
        line["purpose"] = purpose
        line["hold_ticks"] = hold
        line["stretches_s"] = secs
        if also:
            line["also_selected"] = also
        line["target_basis"] = "cursor-estimate"
        line["observe_first"] = True
        line["target_certainty"] = "estimate"
        if line["input_no"] in live:
            res, verdict = live[line["input_no"]]
            line["prior_practice_observation"] = res
            line["target_certainty"] = verdict
        if len(secs) > 1 and line["target_certainty"] == "estimate":
            line["target_certainty"] = "uncertain"
        if line["target_certainty"] == "uncertain":
            n_tree = sum(1 for v in kinds if v == "tree")
            n_rock = sum(1 for v in kinds if "rock" in v)
            if kinds and n_tree == len(kinds):
                read = (
                    "Read as felling %s for wood%s, not a rock and not a mis-click."
                    % (
                        "one tree"
                        if n_tree == 1
                        else "about %d trees, one after another as the cursor moved,"
                        % n_tree,
                        wood_note,
                    )
                )
            elif kinds and n_rock == len(kinds):
                read = (
                    "Read as mining %d rocks one after another for stone; one job mines only the first."
                    % n_rock
                )
            elif hold <= 20:
                read = "Read as a mis-click."
            else:
                read = "Read as %s." % purpose["what"]
            line["assessment"] = (
                "%s The tile in the payload is only where the cursor was when the key went down (an estimate)%s. A player should look first, mine only what is really there and reachable, and give up after about the hold time; a job that is cancelled or returns nothing has mined nothing."
                % (
                    read,
                    "; the other tiles the cursor moved to are in also_selected"
                    if also
                    else "",
                )
            )


# --------------------------------------------------------------------------------------------- Zaspar


def zaspar(out, rows, burn):
    role = {(float(x), float(y)): name for x, y, name in burn["roles"]}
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
                        % (
                            e["name"],
                            role[(e["cx"], e["cy"])],
                        )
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
                    "Quick transfer of %s the held stack onto %s. The record names neither item nor amount. This entity takes only fuel, so the item is coal; the amount (the stack in hand, 50 at most) is unknown. Check visible inventory and target capacity before attempting any transfer (up to %d)."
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
                    "Craft-all request: the number depends on the inventory at that moment, which the record does not hold, and the API needs a number. Check the currently craftable quantity through the API before ordering anything.",
                    extra={"driver_can_resolve": "craft-max"},
                )
            else:
                extra, note = (
                    {},
                    "Hand-craft request; count is recipe runs, as in the record.",
                )
                if r["subject"] == "burner-mining-drill":
                    extra["budget"] = {
                        "item": "burner-mining-drill",
                        "placements": burn["drill_sites"],
                        "start_stock": 1,
                    }
                    note += (
                        " The record holds 60 such requests by 6:00 but its saved counters show only 51 burner drills were ever made (52 placements with the starter); the extra clicks failed or were cancelled. Check actual remaining demand before crafting. The reference has %d placement sites."
                        % burn["drill_sites"]
                    )
                if int(r["input_no"]) in NEEDS:
                    extra["needs"] = NEEDS[int(r["input_no"])]
                    note += (
                        " Before sending, the driver checks the player really holds %s (one fresh plate must first come out of the first furnace: inputs 382-394)."
                        % ", ".join(
                            "%d %s" % (v, k)
                            for k, v in NEEDS[int(r["input_no"])].items()
                        )
                    )
                out.add(
                    r,
                    "craft",
                    {"item": r["subject"], "count": int(r["count"])},
                    "recorded",
                    note,
                    extra=extra,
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
    annotate_mines(
        out,
        rows,
        live=ZASPAR_PRACTICE,
        wood_note=" (wood for power poles: the save shows 16 wood used in minutes 4-6 and 27 by 10:00, and the player starts with one)",
    )


# What the first practice lane on Zaspar's map got back for mine lines (reported by the game owner's team).
ZASPAR_PRACTICE = {
    138: ("mined a huge rock", "prior-practice"),
    561: ("mined a huge rock", "prior-practice"),
    569: ("mined a huge rock", "prior-practice"),
    785: ("mined a huge rock", "prior-practice"),
    851: ("mined a huge rock", "prior-practice"),
    890: ("mined a huge rock", "prior-practice"),
    973: ("mined a big rock", "prior-practice"),
    1082: ("mined a big rock", "prior-practice"),
    333: ("returned one iron ore", "uncertain"),
    1979: ("no_entity at this tile", "uncertain"),
    2110: ("no_entity at this tile", "uncertain"),
    2045: (
        "job cancelled 55 wall-seconds after submission, nothing returned",
        "uncertain",
    ),
}

# Crafts whose ingredients must be seen in the player's hands before the job is sent (from the decoding team).
NEEDS = {397: {"iron-plate": 3, "iron-gear-wheel": 3, "stone-furnace": 1}}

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
        out.build_bucket["build, inferred: historical ghost marker"] += 1
        line = out.add(
            r,
            "build",
            payload,
            "inferred",
            "Record laid a GHOST of %s here (%s mode%s) for robots to build; when or whether they built it is not in the record. Marker only. Never send as an ordinary hand build. Item from cursor tracking."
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


ORE_PLATE = {
    "iron-ore": "iron-plate",
    "copper-ore": "copper-plate",
    "stone": "stone-brick",
    "coal": None,
}
WRECK_ORDER = [
    "2 iron plates",
    "1 iron plate",
    "1 iron plate",
    "2 iron plates",
    "2 iron plates",
]


def jehor(out, rows):
    # First pass associates each furnace with its later drill, solely for historical labels.
    feeds = {}
    _jehor_pass(Out(), rows, feeds)
    _jehor_pass(out, rows, feeds)
    annotate_mines(out, rows)


def _jehor_pass(out, rows, feeds):
    first_build_tick = min(int(r["tick"]) for r in rows if r["kind"] == "build")
    stop_tick, pending = {}, None
    for r in rows:
        if r["action"] == "begin_mining":
            pending = r
        elif r["action"] == "stop_mining" and pending is not None:
            stop_tick[pending["input_no"]] = int(r["tick"])
            pending = None
    cancelled, open_start = set(), {}
    for r in rows:
        if r["action"] == "start_research":
            open_start[r["subject"]] = r["input_no"]
        elif r["action"] == "cancel_research" and r["subject"] in open_start:
            cancelled.add(open_start.pop(r["subject"]))

    w = World()
    hand = (
        None  # None = empty, 'unknown' = something not identified, else the item name
    )
    slots = {}  # quick-bar slot -> item
    gui = None
    copied = None
    wrecks = {}
    asked = set()
    last_research_tick = None
    out.cursor_check = Counter()
    last_ore = None

    for r in rows:
        a, tick, kind = r["action"], int(r["tick"]), r["kind"]
        if r["x"] != "":
            x, y = float(r["x"]), float(r["y"])
        else:
            x = y = None
        has_xy = x is not None

        if a == "clear_cursor":
            hand = None
            continue
        if a == "cursor_transfer" and gui is None:
            hand = r["subject"] or "unknown"
            out.dropped["item moves inside the player's own inventory window"] += 1
            continue
        if a == "quick_bar_set_slot":
            if hand not in (None, "unknown") and r["subject"].startswith("slot index "):
                slots[r["subject"].split()[-1]] = hand
            continue
        if a == "set_filter" and gui is None and " • " in r["subject"]:
            left, item = r["subject"].split(" • ", 1)
            slots[left.split()[-1]] = item
            continue
        if a == "quick_bar_pick_slot":
            hand = (
                slots.get(r["subject"].split()[-1], "unknown")
                if r["subject"]
                else "unknown"
            )
            continue
        if a == "pipette":
            hand = r["subject"] if r["subject"] in SIZE else "unknown"
            last_ore = r["subject"] if r["subject"] in ORE_PLATE else None
            continue
        if a in (
            "spawn_item",
            "set_ghost_cursor",
            "activate_paste",
            "copy",
            "alternative_copy",
            "setup_blueprint",
        ):
            hand = "unknown"
            continue
        if a == "open_gui":
            gui = (w.at(x, y), x, y) if has_xy else (None, None, None)
            continue
        if a in ("close_gui", "open_character_gui"):
            gui = None
            continue

        if kind == "build":
            if r["subject"] in SIZE:
                out.cursor_check[
                    "agree"
                    if hand == r["subject"]
                    else ("unknown" if hand in (None, "unknown") else "differ")
                ] += 1
                hand = r["subject"]
            else:
                hand = "unknown"
            build_jehor(
                out,
                w,
                r,
                x,
                y,
                feeds,
                last_ore
                if r["item_basis"].startswith("Inferred from resource")
                else None,
            )
            continue

        if a in ("fast_entity_transfer", "fast_entity_split"):
            half = a == "fast_entity_split"
            if not has_xy:
                out.add(
                    r,
                    "insert",
                    {"entity": {"x": None, "y": None}, "item": None, "count": None},
                    "hole",
                    "Quick transfer; no selected tile was decoded for this input.",
                )
                continue
            tx, ty = tile(x), tile(y)
            ent = {"entity": {"x": tx, "y": ty}}
            if tick < first_build_tick:
                key = (tx, ty)
                if key in wrecks:
                    first = wrecks[key]
                    out.add(
                        r,
                        "extract",
                        dict(ent, item="iron-plate", count="all"),
                        "inferred",
                        'Repeat take-all click on the crash-site wreck at tile (%d,%d), already emptied by follow line %d. Expected to return nothing; a "source_empty" answer here is normal.'
                        % (tx, ty, first["n"]),
                        extra={"soft_fail": True},
                    )
                    continue
                got = (
                    WRECK_ORDER[len(wrecks)] if len(wrecks) < len(WRECK_ORDER) else None
                )
                if got is None:
                    wrecks[key] = out.add(
                        r,
                        "extract",
                        dict(ent, item=None, count="all"),
                        "hole",
                        "Take-all click on a crash-site wreck at tile (%d,%d). Contents not known."
                        % (tx, ty),
                    )
                    continue
                wrecks[key] = out.add(
                    r,
                    "extract",
                    dict(ent, item="iron-plate", count="all"),
                    "inferred",
                    "Take-all click on the crash-site wreck at tile (%d,%d) (tile from the selection track, an estimate). The record does not name items; the decoding team reports %s in this wreck (five wrecks, 2 + 1 + 1 + 2 + 2, in order of first visit). Extract, not mine."
                    % (tx, ty, got),
                )
                continue
            e = w.at(x, y)
            if hand is None and not half:
                item = why = None
                if e and e["name"] in CRAFTERS and e["recipe"]:
                    item, why = (
                        e["recipe"],
                        "this machine was given the recipe %s earlier in this list"
                        % e["recipe"],
                    )
                elif e and e["name"] == "burner-mining-drill":
                    item, why = "coal", "a burner drill holds nothing but its fuel"
                elif e and e["name"] == "stone-furnace":
                    for o in {id(v): v for v in w.tiles.values()}.values():
                        if (
                            o["name"] == "burner-mining-drill"
                            and o.get("ore") in ORE_PLATE
                            and ORE_PLATE[o["ore"]]
                        ):
                            vx, vy = {
                                0: (-0.5, -1.3),
                                4: (1.3, -0.5),
                                8: (0.5, 1.3),
                                12: (-1.3, 0.5),
                            }[o["dir"]]
                            if (
                                math.floor(o["cx"] + vx),
                                math.floor(o["cy"] + vy),
                            ) in e["tiles"]:
                                item = ORE_PLATE[o["ore"]]
                                why = (
                                    "this furnace sits on the output of the burner drill of follow line %d, and that drill is on %s (%s)"
                                    % (o["n"], o["ore"], o["ore_why"])
                                )
                                break
                    if not item:
                        for t in e["tiles"]:
                            if t in feeds:
                                item = feeds[t][0]
                                why = (
                                    "this furnace is the one the burner drill of follow line %d feeds once that drill is placed, and that drill is on %s (%s); before then the furnace is empty"
                                    % (feeds[t][1], feeds[t][2], feeds[t][3])
                                )
                                break
                if item:
                    out.add(
                        r,
                        "extract",
                        dict(ent, item=item, count="all"),
                        "inferred",
                        'Take-all click with an empty hand on %s. Item inferred: %s. A "source_empty" answer is normal and the player of the list moves on.'
                        % (describe(e), why),
                        extra={"soft_fail": True},
                    )
                else:
                    out.add(
                        r,
                        "extract",
                        dict(ent, item=None, count="all"),
                        "hole",
                        "Take-all click with an empty hand on tile (%d,%d): %s. The record does not say which items came out%s. Fill by observing that entity in the live game."
                        % (
                            tx,
                            ty,
                            describe(e),
                            " (a furnace gives iron plate, copper plate, stone brick or steel, depending on what it is fed)"
                            if e and "furnace" in e["name"]
                            else "",
                        ),
                    )
                continue
            share = "half of" if half else "all of"
            item = (
                hand
                if hand not in (None, "unknown")
                else ("coal" if e and e["name"] in FUEL_ONLY else None)
            )
            if item and e:
                cap = (50 if item in ("coal", "wood") else 100) // (2 if half else 1)
                out.add(
                    r,
                    "insert",
                    dict(ent, item=item, count="held"),
                    "hole",
                    "Quick transfer of %s the held stack onto %s. Item: %s (%s). The amount, the stack in hand, is not in the record. Fillable live: put in what the player carries, up to %d."
                    % (
                        share,
                        describe(e),
                        item,
                        "from the record's cursor inputs"
                        if item == hand
                        else "this entity takes only fuel",
                        cap,
                    ),
                    extra={"driver_can_resolve": "insert-held", "resolve_cap": cap},
                )
            else:
                out.add(
                    r,
                    "insert",
                    dict(ent, item=item, count=None),
                    "hole",
                    "Quick transfer (%s the held stack, or a take-out if the hand was empty) on tile (%d,%d): %s. Held item%s and amount are not in the record. Fill from the player inventory and the entity in the live game."
                    % (
                        share,
                        tx,
                        ty,
                        describe(e),
                        "" if item is None else " (%s by cursor tracking)" % item,
                    ),
                )
            hand = "unknown"
            continue

        if a == "drop_item":
            tx, ty = tile(x), tile(y)
            e = w.at(x, y)
            ent = {"entity": {"x": tx, "y": ty}}
            if e and hand not in (None, "unknown"):
                out.add(
                    r,
                    "insert",
                    dict(ent, item=hand, count=1),
                    "inferred",
                    "One single-item drop (one key press) onto %s. Item %s comes from the record's own cursor inputs (picked from inventory or quick bar), not from the drop input itself."
                    % (describe(e), hand),
                )
            elif e and e["name"] in FUEL_ONLY:
                out.add(
                    r,
                    "insert",
                    dict(ent, item="coal", count=1),
                    "inferred",
                    "One single-item drop (one key press) onto %s. Held item not identified; this entity takes only fuel, coal assumed (could be wood)."
                    % describe(e),
                )
            else:
                out.add(
                    r,
                    "insert",
                    dict(
                        ent,
                        item=None if hand in (None, "unknown") else hand,
                        count=None,
                    ),
                    "hole",
                    "Single-item drop at (%.2f,%.2f): %s. %s Fill from a replay of the save."
                    % (
                        x,
                        y,
                        describe(e),
                        "Held item not identified."
                        if hand in (None, "unknown")
                        else "Held item %s by cursor tracking, but the target is not a piece this list placed."
                        % hand,
                    ),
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
                    "Craft-all request: the number depends on the inventory at that moment, which the record does not hold, and the API needs a number. Fillable live: ask the API how many are craftable, then craft that many.",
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
            note, extra = "Research request as recorded.", {}
            if r["input_no"] in cancelled:
                extra["skip"] = "cancelled-in-record"
                note = (
                    "NOT SENT: the record cancels this request before it could matter (the API cannot cancel). "
                    + note
                )
            elif r["subject"] in asked:
                note += (
                    " Asked again after an earlier request was cancelled in the record."
                )
            if last_research_tick is not None and tick - last_research_tick < 600:
                note += " Queued in a burst behind other requests: the API refuses any technology whose prerequisite is not finished yet, so this may have to wait."
            asked.add(r["subject"])
            last_research_tick = tick
            out.add(
                r,
                "research",
                {"technology": r["subject"]},
                "recorded",
                note,
                extra=extra,
            )
            continue
        if a in ("cancel_research", "move_research"):
            out.add(
                r,
                "unsupported",
                None,
                "hole",
                'Record input "%s" for %s. The API cannot cancel or reorder research.'
                % (a, r["subject"]),
            )
            continue

        if a == "setup_assembling_machine":
            if not gui or gui[1] is None:
                out.add(
                    r,
                    "set-recipe",
                    {"targets": [{"x": None, "y": None, "recipe": r["subject"]}]},
                    "hole",
                    "Recipe is recorded, the machine is not: no machine window was open in the selection track.",
                )
                continue
            e, tx, ty = gui[0], tile(gui[1]), tile(gui[2])
            payload = {"targets": [{"x": tx, "y": ty, "recipe": r["subject"]}]}
            if e and e["name"] in CRAFTERS:
                e["recipe"] = r["subject"]
                out.add(
                    r,
                    "set-recipe",
                    payload,
                    "inferred",
                    "Recipe is recorded. The machine is not: the tile is where the window was opened (selection track, an estimate), and it lies inside %s."
                    % describe(e),
                )
            else:
                out.add(
                    r,
                    "set-recipe",
                    payload,
                    "hole",
                    "Recipe is recorded, the machine is not. Estimated window tile (%d,%d) holds %s, so the target is unconfirmed (it may be a robot-built machine). Fill by checking which machine holds this recipe in a replay of the save."
                    % (tx, ty, describe(e)),
                )
            continue
        if a == "copy_entity_settings":
            copied = (w.at(x, y), x, y) if has_xy else None
            continue
        if a == "paste_entity_settings":
            if not has_xy:
                out.add(
                    r,
                    "set-recipe",
                    {"targets": [{"x": None, "y": None, "recipe": None}]},
                    "hole",
                    "Settings pasted; no selected tile was decoded.",
                )
                continue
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
            out.add(
                r,
                "rotate",
                {"targets": [{"x": None, "y": None}]},
                "hole",
                "Rotate key; the record input carries no position and none was decoded.",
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
                out.add(
                    r,
                    "insert",
                    {
                        "entity": {"x": tile(gui[1]), "y": tile(gui[2])},
                        "item": r["subject"] or None,
                        "count": None,
                    },
                    "hole",
                    "Items moved inside the open window of tile (%d,%d): %s. Direction (into or out of it)%s and amount are not in the record."
                    % (
                        tile(gui[1]),
                        tile(gui[2]),
                        describe(gui[0]),
                        "" if r["subject"] else ", item",
                    ),
                )
            else:
                out.dropped["item moves inside the player's own inventory window"] += 1
                hand = "unknown" if a in ("cursor_transfer", "cursor_split") else hand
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
            )
            continue
        out.dropped["not a game action: " + IGNORED_NOTE] += 1


def build_jehor(out, w, r, x, y, feeds, ore=None):
    name, d, mode, oc = (
        r["subject"],
        int(r["direction"]),
        r["build_mode"].strip(),
        r["model_outcome"],
    )
    centre = "centre (%g,%g) facing %s" % (x, y, DIRNAME[d])
    if name.startswith("blueprint #"):
        out.build_bucket["hole: blueprint or copy-paste"] += 1
        out.add(
            r,
            "copy-ghosts",
            {"source": None, "destination": None},
            "hole",
            "Paste at %s (%s mode). The pasted contents are not in the record; the record's model says: %s. The API copy-ghosts action needs a live source area of at most 32x32 and whole-tile corners, and robots to build the ghosts. Check the source and contents independently."
            % (centre, mode or "normal", oc),
        )
        return
    if name not in SIZE:
        out.build_bucket["hole: item in hand not identified"] += 1
        out.add(
            r,
            "build",
            {"entities": [{"name": None, "anchor": None, "direction": d}]},
            "hole",
            "Build click at %s; item not identified (%s)." % (centre, name),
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
            "Build click at %s; that centre is off the tile grid for %s."
            % (centre, name),
        )
        return
    payload = {
        "entities": [{"name": name, "anchor": {"x": an[0], "y": an[1]}, "direction": d}]
    }
    ghost = mode != "normal"
    same = w.at(x, y)
    is_same = bool(
        same and same["name"] == name and same["cx"] == x and same["cy"] == y
    )

    def put(line):
        for e in w.clash(name, x, y, d):
            w.remove(e)
        e = w.place(name, x, y, d, line["n"])
        if name == "burner-mining-drill":
            if ore:
                e["ore"], e["ore_why"] = (
                    ore,
                    "placed right after the player pipetted %s from the ground" % ore,
                )
            else:
                near = [
                    o
                    for o in {id(v): v for v in w.tiles.values()}.values()
                    if o is not e
                    and o["name"] == "burner-mining-drill"
                    and o.get("ore")
                    and max(abs(o["cx"] - x), abs(o["cy"] - y)) <= 2
                ]
                if near:
                    e["ore"], e["ore_why"] = (
                        near[0]["ore"],
                        "it touches the drill of follow line %d, which stands on %s"
                        % (near[0]["n"], near[0]["ore"]),
                    )
            if e.get("ore") and ORE_PLATE.get(e["ore"]):
                vx, vy = {
                    0: (-0.5, -1.3),
                    4: (1.3, -0.5),
                    8: (0.5, 1.3),
                    12: (-1.3, 0.5),
                }[d]
                feeds.setdefault(
                    (math.floor(x + vx), math.floor(y + vy)),
                    (ORE_PLATE[e["ore"]], line["n"], e["ore"], e["ore_why"]),
                )

    if oc in ("refused-or-removed", "blocked"):
        out.build_bucket[
            "kept, never sent: click the record's model says the game refused"
        ] += 1
        out.add(
            r,
            "build",
            payload,
            "inferred",
            'REFUSED CLICK, not sent: comparing the clicks with the finished save, the record\'s model marks this one "%s" (dragged poles and undergrounds are auto-spaced by the game, which refuses the clicks in between; a few such pieces may instead have been placed and later removed). Click for %s at %s.'
            % (oc, name, centre),
            extra={"skip": "refused-click"},
        )
        return
    if oc == "repeat":
        if is_same and not ghost:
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
                    "Record clicked %s again on its own tile at %s (earlier click faced %s). If an earlier click (follow line %s) placed it, send %d quarter turn(s) instead, which is what the game does on such a click; if not, this is the real placement."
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
                    "Record clicked %s again at %s. If an earlier click (follow line %s) placed it this one is skipped; if that click failed (for example the item was not yet crafted) this is the real placement."
                    % (name, centre, earlier),
                    extra={"if_line_done": list(earlier), "then": {"action": "skip"}},
                )
            earlier.append(line["n"])
            return
        out.build_bucket[
            "kept, never sent: repeat click on a piece this list did not place by hand"
        ] += 1
        out.add(
            r,
            "build",
            payload,
            "inferred",
            "REPEAT CLICK, not sent: the record's model already had %s standing at %s (pasted or ghost-built, so not placed by a line of this list). Clicking it again places nothing."
            % (name, centre),
            extra={"skip": "repeat-click"},
        )
        return
    if ghost:
        if oc == "placed" or oc.startswith("ghost: counted"):
            out.build_bucket["build, inferred: historical ghost marker"] += 1
            line = out.add(
                r,
                "build",
                payload,
                "inferred",
                "Record laid a GHOST of %s at %s (%s mode) for robots; the finished save has that piece there, but when the robots built it is not in the record. Marker only. Never send as an ordinary hand build."
                % (name, centre, mode),
            )
            put(line)
        else:
            out.build_bucket[
                "kept, never sent: ghost request that the finished save does not show built"
            ] += 1
            out.add(
                r,
                "build",
                payload,
                "inferred",
                'GHOST NEVER BUILT, not sent: ghost request (%s mode) for %s at %s; the record\'s model says "%s".'
                % (mode, name, centre, oc),
                extra={"skip": "ghost-never-built"},
            )
        return
    if oc == "placed":
        fin = r["end_state_entity_at_target"]
        if fin != name:
            out.build_bucket[
                "hole: belt drag that the game turned into an underground belt"
            ] += 1
            out.add(
                r,
                "build",
                payload,
                "hole",
                "Click for %s at %s, but the finished save has %s there: dragging a belt across an obstacle makes the game lay the underground pair itself. Which way that underground faces is not in the table. Fill from the finished save."
                % (name, centre, fin),
            )
            return
        out.build_bucket[
            "build, recorded: placed, item confirmed by the finished save"
        ] += 1
        line = out.add(
            r,
            "build",
            payload,
            "recorded",
            "Hand placement of %s at %s. Position and facing are in the record; the item (%s) is confirmed by the finished save, which has this piece on this spot."
            % (name, centre, r["item_basis"].lower()),
        )
        put(line)
        return
    if oc == "placed-unverified":
        out.build_bucket[
            "build, inferred: placed, later removed or replaced (not in the finished save)"
        ] += 1
        line = out.add(
            r,
            "build",
            payload,
            "inferred",
            "Hand placement of %s at %s. Position and facing are recorded; the item is %s and the finished save no longer has this piece here (removed or built over later), so it is unconfirmed."
            % (name, centre, r["item_basis"].lower()),
        )
        put(line)
        return
    out.build_bucket["hole: outcome not understood"] += 1
    out.add(
        r,
        "build",
        payload,
        "hole",
        'Build click for %s at %s with model outcome "%s", which this translator does not handle.'
        % (name, centre, oc),
    )


def _ranges(groups, records, field):
    """Unpack reviewed labels indexed by one-based input or build ordinal."""
    seen = set()
    for value, spans in groups.items():
        for span in spans.split(","):
            low, _, high = span.partition("-")
            for ordinal in range(int(low), int(high or low) + 1):
                if ordinal in seen or not 1 <= ordinal <= len(records):
                    raise ValueError(f"invalid annotation for {field} at {ordinal}")
                records[ordinal - 1][field] = value
                seen.add(ordinal)


def _jehor_annotations(rows, marks):
    # Only categorical historical labels omitted by the common CSV decoder.
    # No coordinates are supplied by annotations. Placement outcomes come
    # from the retrospective model, not from the current player or game.
    _ranges(marks["hand"], rows, "subject")
    builds = [r for r in rows if r["action"] == "build"]
    for field in ("subject", "model_outcome", "item_basis"):
        _ranges(marks[field], builds, field)
    for row in builds:
        if row["model_outcome"] == "placed":
            row["end_state_entity_at_target"] = row["subject"]
    _ranges(marks["end_state_entity_at_target"], builds, "end_state_entity_at_target")


def compile_guide(player, source):
    marks = json.loads((HERE / "guide_marks.json").read_text())[player]
    if hashlib.sha256(source.read_bytes()).hexdigest() != marks["sha256"]:
        raise ValueError(f"{source} does not match the reviewed {player} action export")
    with source.open(newline="", encoding="utf-8") as stream:
        rows = list(csv.DictReader(stream))
    out = Out()
    if player == "jehor":
        _jehor_annotations(rows, marks)
        jehor(out, rows)
    else:
        zaspar(out, rows, marks)
    for line in out.lines:
        row = rows[line["input_no"] - 1]
        if row["position_basis"]:
            line["position_basis"] = row["position_basis"]
        if line["confidence"] != "recorded" or row["position_basis"] in (
            "linked_selection",
            "linked_gui",
        ):
            line["observe_first"] = True
        if line["action"] == "build":
            mode = row["build_mode"]
            line["build_mode"] = mode
            if mode != "normal":
                line.setdefault("skip", "nonphysical-marker")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("player", choices=("jehor", "zaspar"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source = HERE.parent / "generated" / f"wr_{args.player}_actions.csv"
    if args.out.suffix != ".jsonl" or args.out.is_symlink():
        parser.error("use a .jsonl output path")
    try:
        guide = compile_guide(args.player, source)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        staged = Path(tmp) / args.out.name
        count = guide.write(staged)
        staged.replace(args.out)
    print(
        json.dumps(
            dict(
                player=args.player,
                jobs=count,
                skipped=sum(bool(r.get("skip")) for r in guide.lines),
                confidence=Counter(r["confidence"] for r in guide.lines),
            )
        )
    )


if __name__ == "__main__":
    main()
