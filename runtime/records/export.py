"""Read-only input decoder for two known Factorio archives, offline, stdlib only."""

import argparse
import csv
import hashlib
import json
import math
import re
import struct
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = (
    "input_no tick game_seconds game_time kind action subject x y direction count build_mode "
    "item_basis end_state_entity_at_target model_outcome area_x0 area_y0 area_x1 area_y1 phase "
    "replay_byte action_code position_basis source_byte remote cursor_candidate unresolved mode_raw flags_raw"
).split()
MAX_CURSOR_AGE = 15 * 60
GROUPS = {
    "inserter": "inserter",
    "container": "iron-chest",
    "transport-belt": "transport-belt",
    "boiler": "boiler",
    "generator": "steam-engine",
    "furnace": "stone-furnace",
    "offshore-pump": "offshore-pump",
    "pipe": "pipe",
    "pipe-to-ground": "pipe-to-ground",
    "electric-pole": "small-electric-pole",
    "lamp": "small-lamp",
    "radar": "radar",
    "wall": "stone-wall",
    "underground-belt": "underground-belt",
    "splitter": "splitter",
    "rocket-silo": "rocket-silo",
    "roboport": "roboport",
    "logistic-container": "storage-chest",
    "storage-tank": "storage-tank",
    "pump": "pump",
    "beacon": "beacon",
    "solar-panel": "solar-panel",
    "accumulator": "accumulator",
    "ammo-turret": "gun-turret",
    "gate": "gate",
    "programmable-speaker": "programmable-speaker",
    "car": "car",
    "land-mine": "land-mine",
}
ITEM_GROUPS = {
    "item-with-entity-data": "car",
    "capsule": "grenade",
    "ammo": "firearm-magazine",
}
ORE = {"iron-ore", "copper-ore", "stone", "coal"}


def require(condition, msg):
    if not condition:
        raise ValueError(msg)


def u16(b, offset=0):
    return struct.unpack_from("<H", b, offset)[0]


def table(header, name, required):
    """Read the unique name + uint16 ID block with the required members.

    Short ASCII names use a one-byte length in these specific archives.
    Other occurrences of a family name (e.g. inventory tabs) have a different
    membership. Decode each whole candidate and reject ambiguity.
    """
    key = bytes([len(name)]) + name.encode("ascii")
    candidates = []
    for match in re.finditer(re.escape(key), header[:100000]):
        p = match.end()
        n = u16(header, p)
        if not 1 <= n <= 300:
            continue
        p += 2
        out = {}
        for _ in range(n):
            size = header[p]
            p += 1
            text = header[p : p + size]
            p += size
            if not re.fullmatch(b"[A-Za-z0-9_-]+", text):
                break
            out[u16(header, p)] = text.decode("ascii")
            p += 2
        if len(out) == n == len(set(out.values())) and required <= set(out.values()):
            candidates.append(out)
    require(len(candidates) == 1, f"Ambiguous or missing {name} prototype table")
    return candidates[0]


def decode_target(kind, b, tables, version):
    if kind == "pipette":
        require(len(b) == 9 + int(version == "2.0.77"), "Unknown pipette layout")
        kind_id = {0: "item", 4: "entity"}.get(b[0])
        if kind_id:
            target = tables[kind_id].get(u16(b, 1))
            if target == "crude-oil":
                return "pumpjack", "crude-oil pipette"
            return target, kind
    elif kind in ("cursor_transfer", "cursor_split"):
        item = u16(b)
        # Empty transfers use the null ID and a shorter payload.
        if item:
            require(len(b) == 16, "Unexpected nonempty transfer layout")
            return tables["item"].get(item), kind
    return None, ""


def grid(item, x, y, d):
    if item in ("car", "tank", "land-mine"):
        return True
    if item in (
        "stone-furnace",
        "steel-furnace",
        "burner-mining-drill",
        "roboport",
        "big-electric-pole",
        "substation",
        "accumulator",
        "gun-turret",
    ):
        return x % 1 == y % 1 == 0
    if item in ("boiler", "pump") or item.endswith("splitter"):
        expected = (
            (0.5, 0) if (d in (0, 8)) == (not item.endswith("splitter")) else (0, 0.5)
        )
        return (x % 1, y % 1) == expected
    return x % 1 == y % 1 == 0.5


def header(raw, p):
    def compact(i):
        return (
            (struct.unpack_from("<H", raw, i + 1)[0], i + 3)
            if raw[i] == 255
            else (raw[i], i + 1)
        )

    code, next_pos = compact(p)
    tick = struct.unpack_from("<Q", raw, next_pos)[0]
    player, start = compact(next_pos + 8)
    require(player in (0, 255), "player at " + str(p))
    return tick, code, start


def walk_heading(payload):
    dx, dy = struct.unpack("<dd", payload)
    require(
        abs(math.hypot(dx, dy) - 1) < 1e-12
        and (not dx or not dy or abs(dx) == abs(dy)),
        "walk vector",
    )
    return ("E", "SE", "S", "SW", "W", "NW", "N", "NE")[
        round(math.atan2(dy, dx) * 4 / math.pi) % 8
    ]


def selection(name, payload, x, y):
    """Decode selected tiles at 1/256-tile precision. These are target coordinates."""
    if name == "selected_entity_changed":
        return struct.unpack("<ii", payload)
    if name.endswith("_relative"):
        dy, dx = struct.unpack("<hh", payload)
        return x + dx, y + dy
    if name.endswith("_very_close"):
        dx, dy = divmod(payload[0], 16)
        return (x // 256 + dx - 8) * 256 + 128, (y // 256 + dy - 8) * 256 + 128
    if name.endswith("_precise"):
        dy, dx = payload
        return (x // 256 - 8) * 256 + 16 * dx, (y // 256 - 8) * 256 + 16 * dy
    raise ValueError(name)


def point(payload, pos=0):
    x, y = struct.unpack_from("<ii", payload, pos)
    return x / 256, y / 256


def clock(t):
    m, s = divmod(t // 60, 60)
    return f"{m // 60:02}:{m % 60:02}:{s:02}.{t % 60 * 1000 // 60:03}"


def prototypes(init):
    groups = dict(
        GROUPS,
        lab="lab",
        resource="iron-ore",
        **{"mining-drill": "pumpjack", "assembling-machine": "chemical-plant"},
    )
    tab = {
        "entity": {},
        "item": table(init, "item", {"rocket-silo", "stone-furnace"}),
        "technology": table(init, "technology", {"rocket-silo", "oil-gathering"}),
        "recipe": table(init, "recipe", {"basic-oil-processing"}),
    }
    for kind, groups in [("entity", groups), ("item", ITEM_GROUPS)]:
        for key, member in groups.items():
            extra = table(init, key, {member})
            require(not extra.keys() & tab[kind].keys(), "overlapping prototype IDs")
            tab[kind].update(extra)
    return tab


def frames(raw, meta):
    """Consume every byte, including historical checksum headers and opaque payloads."""
    p = prev = checks = total = 0
    crc = 80 if meta["version"] == "2.0.28" else 82
    while p < len(raw):
        t, c, start = header(raw, p)
        require(prev <= t <= prev + 60, f"tick discontinuity at {p}")
        prev = t
        if c == crc:
            checks += 1
            require(
                t == 60 * checks
                and start == p + 10
                and struct.unpack_from("<Q", raw, p + 14)[0] == t - 1,
                f"checkpoint at {p}",
            )
            p += 22
            continue
        a, n = meta["layout"][str(c)]
        n = meta["exceptions"].get(str(p), n)
        if a == "build":
            n = 12 + raw[start + 9] * (1 + 8 * raw[start + 10])
            require(n in (12, 13, 21), f"build at {p}")
        end = start + n
        require(end <= len(raw), f"truncated at {p}")
        yield c, t, raw[start:end], p, a
        total += 1
        p = end
    require(
        p == len(raw) and total == meta["inputs"] and checks == meta["checksums"],
        "incomplete coverage",
    )


def actions(raw, meta, tab):
    """Track cursor state only from past inputs and initial prototype tables."""
    bar = {}
    choice = opened = selected = None
    absolute = remote = False
    cx = cy = 0
    seen = set()
    placeable = set(tab["entity"].values()) & set(tab["item"].values())
    phases = sorted((tick, label) for label, tick in meta["phases"].items())
    for idx, (a, t, b, p, name) in enumerate(frames(raw, meta), 1):
        # Item names are missing on build clicks. Keep the most recent cursor
        # item, basis and tick, invalidating it on ambiguous transitions.
        if name in ("clear_cursor", "destroy_opened_item"):
            choice = None
        elif name in ("activate_paste", "copy", "alternative_copy", "setup_blueprint"):
            choice = ("", "copy_or_blueprint", t)
        elif name in ("spawn_item", "set_ghost_cursor"):
            choice = ("", "spawn_or_ghost_cursor", t)
        elif name in ("cursor_transfer", "cursor_split", "pipette"):
            item, basis = decode_target(name, b, tab, meta["version"])
            choice = (item or "", basis or "unknown_cursor", t)
        elif name == "set_filter" and b[4] == 11:
            bar[u16(b, 2)] = (tab["item"].get(u16(b, 5), ""), "slot_filter")
        elif name == "quick_bar_set_slot":
            dst, src = u16(b), u16(b, 3)
            known = bar.pop(src, None) if src != 65535 else None
            bar.pop(dst, None)
            if src != 65535:
                if known and choice and choice[0] == known[0] and t - choice[2] <= 60:
                    bar[dst] = (known[0], "slot_reassigned")
            elif (
                not b[2] and choice and t - choice[2] <= 180 and choice[0] in placeable
            ):
                bar[dst] = (choice[0], "slot_bound_from_cursor")
            choice = None
        elif name == "quick_bar_pick_slot":
            choice = (*bar.get(u16(b), ("", "unknown_slot")), t)

        if name == "remote_view_surface":
            remote = True
        if name == "close_remote_view":
            remote = False
        row = dict(
            input_no=idx,
            tick=t,
            game_seconds=f"{t / 60:.3f}",
            game_time=clock(t),
            kind="other",
            action=name,
            phase=next(label for tick, label in reversed(phases) if tick <= t),
            replay_byte=p,
            action_code=a,
            remote=int(remote),
        )

        def xy(pt, basis, origin=p):
            row.update(x=pt[0], y=pt[1], position_basis=basis, source_byte=origin)

        if name in (
            "selected_entity_cleared",
            "selected_entity_changed_based_on_unit_number",
        ):
            selected = None
        elif name.startswith("selected_entity_changed"):
            cx, cy = selection(name, b, cx, cy)
            if name == "selected_entity_changed":
                absolute = True
            selected = ((cx / 256, cy / 256), p)
            xy(
                selected[0],
                "absolute"
                if name == "selected_entity_changed"
                else "absolute_relative"
                if absolute
                else "relative_calibrated",
            )
        elif name in (
            "build",
            "drop_item",
            "wire_dragging",
            "use_item",
            "change_shooting_state",
        ):
            xy(point(b, int(name == "change_shooting_state")), "direct_xy")
        elif name in ("custom_input", "remote_view_surface"):
            xy(point(b, 2 if name == "custom_input" else 3), "inferred_payload")
        elif name in (
            "open_gui",
            "begin_mining",
            "copy_entity_settings",
            "paste_entity_settings",
            "fast_entity_transfer",
            "rotate_entity",
            "flip_entity",
            "fast_entity_split",
        ):
            if name == "open_gui":
                opened = selected
            if selected:
                xy(selected[0], "linked_selection", selected[1])
        elif name in ("open_character_gui", "close_gui"):
            opened = None
        elif (
            name in ("setup_assembling_machine", "reset_assembling_machine") and opened
        ):
            xy(opened[0], "linked_gui", opened[1])
        elif name in (
            "deconstruct",
            "upgrade",
            "copy",
            "alternative_copy",
            "cancel_deconstruct",
            "select_blueprint_entities",
            "alt_select_blueprint_entities",
        ):
            lo = point(b)
            hi = point(b, 8)
            xy(lo, "area_xy")
            row.update(area_x0=lo[0], area_y0=lo[1], area_x1=hi[0], area_y1=hi[1])
        if name == "start_walking":
            row["direction"] = walk_heading(b)
        if name == "build":
            x, y = point(b)
            it, k, st = choice or ("", "no_cursor", 0)
            row.update(cursor_candidate=it)
            subject = ""
            if not it:
                row["unresolved"] = k
            elif t - st > MAX_CURSOR_AGE:
                row["unresolved"] = "cursor_older_than_15s"
            else:
                if k == "pipette" and it in ORE:
                    it = (
                        "burner-mining-drill"
                        if x % 1 == y % 1 == 0
                        else "electric-mining-drill"
                    )
                    k = "resource_pipette_grid"
                if it not in placeable:
                    row["unresolved"] = "unsupported_cursor"
                elif not grid(it, x, y, b[8]):
                    row["unresolved"] = "grid_mismatch"
                else:
                    subject = it
            mode, fl = b[-2:]
            key = (subject, x, y)
            outcome = (
                "unresolved"
                if not subject
                else "ghost or shift request"
                if fl & 2 or remote or mode
                else "repeat"
                if key in seen
                else "candidate"
            )
            if outcome == "candidate":
                seen.add(key)
            row.update(
                kind="build",
                direction=b[8],
                subject=subject,
                item_basis=k,
                build_mode=(
                    "ghost"
                    if fl & 2
                    else "shift"
                    if mode == 1
                    else "other"
                    if mode
                    else "normal"
                ),
                flags_raw=fl,
                mode_raw=mode,
                model_outcome=outcome,
            )
        elif name == "craft":
            qty = int.from_bytes(b[2:], "little")
            row.update(
                kind="craft",
                subject=tab["recipe"][u16(b)],
                count="max" if qty == 0xFFFFFFFF else qty,
            )
        elif name == "cancel_craft":
            row.update(kind="craft", unresolved="queue_item_unknown")
        elif name in ("start_research", "cancel_research", "move_research"):
            row.update(kind="research")
            if name == "start_research":
                row["subject"] = tab["technology"][u16(b)]
        elif name == "setup_assembling_machine":
            row.update(kind="recipe", subject=tab["recipe"][u16(b)])
        elif name == "reset_assembling_machine":
            row.update(kind="recipe", unresolved="settings_content_unknown")
        elif name in ("copy_entity_settings", "paste_entity_settings"):
            row.update(unresolved="settings_content_unknown")
        elif name in ("stop_mining", "begin_mining"):
            row.update(kind="mine")
        elif name == "launch_rocket":
            row.update(kind="launch", subject="rocket")
        yield row


def export(role, archive, out):
    require(role in ("jehor", "zaspar"), "Unsupported replay")
    meta = json.loads((HERE / (role + ".json")).read_bytes())
    with Path(archive).open("rb") as f:
        total = hashlib.sha256()
        while block := f.read(1 << 20):
            total.update(block)
        require(
            total.hexdigest() == meta["archiveSha256"],
            "Expected the unmodified "
            + role
            + " ZIP, SHA-256 "
            + meta["archiveSha256"],
        )
        with zipfile.ZipFile(f) as z:
            (stream,) = [n for n in z.namelist() if n.endswith("/replay.dat")]
            raw = z.read(stream)
            init = z.read(stream.removesuffix("replay.dat") + "level-init.dat")
    require(
        hashlib.sha256(raw).hexdigest() == meta["replaySha256"]
        and len(raw) == meta["replayBytes"],
        "Input checksum mismatch",
    )
    require(
        ".".join(map(str, struct.unpack_from("<HHH", init))) == meta["version"],
        "Version mismatch",
    )
    tables = prototypes(init)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / ("wr_" + role + "_actions.csv")
    require(dest.resolve() != Path(archive).resolve(), "Cannot overwrite source")
    launches = []
    named = builds = 0
    with tempfile.TemporaryDirectory(dir=out) as d:
        tmp = Path(d) / "rows.csv"
        with tmp.open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS)
            writer.writeheader()
            for row in actions(raw, meta, tables):
                if row["kind"] == "launch":
                    launches.append((row["tick"], row["replay_byte"]))
                if row["kind"] == "build":
                    builds += 1
                    named += int(bool(row["subject"]))
                writer.writerow(row)
        require(
            launches == [(meta["launchTick"], meta["launchByte"])],
            "Launch request mismatch",
        )
        tmp.replace(dest)
    return dict(
        player=role,
        version=meta["version"],
        file=dest.name,
        inputs=meta["inputs"],
        checkpoints=meta["checksums"],
        build_requests=builds,
        inferred_build_items=named,
        launch_request_tick=meta["launchTick"],
        launch_request_byte=meta["launchByte"],
        evidence="input requests only",
        csv_sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("player", choices=("jehor", "zaspar"))
    p.add_argument("archive", type=Path, help="original unmodified ZIP")
    p.add_argument(
        "--out", type=Path, required=True, help="directory for the local CSV"
    )
    args = p.parse_args()
    try:
        print(json.dumps(export(args.player, args.archive, args.out), indent=2))
    except (ValueError, OSError) as e:
        p.error(str(e))
