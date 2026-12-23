"""Optional read-only reconstruction from the original local Factorio archives."""

import hashlib
import json
from itertools import islice

START = 751  # Absolute map tick of decision zero.


def require(ok, message):
    if not ok:
        raise ValueError(message)


MOD = "mods/one-engineer_1.0.0"
HEADER = b'return helpers.json_to_table([=[{"moves":['


def sha(data):
    return hashlib.sha256(data).hexdigest()


def origin(root, folder, meta):
    """Bind the local map, save, actor, build and restore clock before reading any decisions."""
    cp = root / "experiments" / meta["parent"]
    info = json.loads((cp / "checkpoint.json").read_bytes())
    start, step = info["raw_tick"], info["after_step"]
    require(
        (start, step) == (meta["after_tick"], meta["after_step"]), "restore mismatch"
    )
    require(sha((root / "baseline.zip").read_bytes()) == meta["save"], "wrong baseline")
    require(
        sha((folder / "start.zip").read_bytes())
        == info["checkpoint"]
        == sha((cp / "start.zip").read_bytes())
        == meta["checkpoint"],
        "wrong checkpoint",
    )
    with (folder / "console.log").open() as console:
        build = console.readline().strip().partition("; ")[2]
        require(build.startswith("Factorio "), "missing build")
        header = []
        for line in console:
            if "RESTORE at " in line:
                require(
                    f"RESTORE at {start + 1} from {start} next {step + 2} players 1 online 1"
                    in line,
                    "wrong restore clock or player",
                )
                break
            if (
                "Map version " in line
                or "Prototype list checksum:" in line
                or "Checksum for script __level__/" in line
            ):
                header.append(line.strip().split(" ", 1)[1])
        else:
            raise ValueError("missing restore")
    require(len(header) == 3, "incomplete startup")
    files = [
        "mods/mod-list.json",
        MOD + "/control.lua",
        MOD + "/curriculum.lua",
        MOD + "/info.json",
    ]
    hashes = [sha((folder / f).read_bytes()) for f in files]
    config = (folder / "config.ini").read_text()
    private = next(
        line[11:] for line in config.splitlines() if line.startswith("write-data=")
    )
    require(private.endswith("/" + folder.name + "/profile"), "wrong profile")
    config = config.replace(private, "<run>/profile")
    return sha(
        json.dumps(
            [
                meta["save"],
                info["checkpoint"],
                start,
                step,
                build,
                header,
                hashes,
                config,
            ]
        ).encode()
    )


def read_line(fp):
    line = fp.readline()
    require(line.endswith(b"\n"), "missing or partial record")
    return line


def capture(root, run, tick):
    """Reconstruct a stopped clock. Read only completed receipts and ONE unexecuted order."""
    folder = root / "experiments" / run
    meta = json.loads((folder / "metadata.json").read_bytes())
    identity = origin(root, folder, meta)
    out = folder / "profile/script-output"
    first, after = meta["after_tick"], meta["after_step"]
    require(tick > first, "no completed actions")
    step = after + 1
    decisions, receipts, commands = hashlib.sha256(), hashlib.sha256(), hashlib.sha256()
    with (out / "decision.txt").open("rb") as fp:
        for t in range(first + 1, tick + 1):
            raw = read_line(fp)
            elapsed, index, status, heading, x, y, moved = raw.split()
            require(int(elapsed) == t - START and int(index) == step, "decision gap")
            decisions.update(raw)
            if status == b"done":
                step += 1
    require(status == b"done" and heading == b"-1", "in-flight action or movement")
    final_decision = raw.decode().strip()
    step -= 1
    with (
        (folder / "plan.jsonl").open("rb") as plan,
        (out / "route.jsonl").open("rb") as events,
    ):
        installed = bytearray(HEADER)
        last = first
        for i in range(step + 1):
            raw = read_line(plan)
            row = json.loads(raw)
            require(row["step"] == i and row["accepted"] is True, "bad plan prefix")
            commands.update(raw)
            installed.extend(raw[:-1] + b",")
            if i <= after:
                continue
            while True:
                event = read_line(events)
                r = json.loads(event)
                require(
                    r["step"] == i
                    and r["action"] == row["action"]
                    and last <= r["raw_tick"] <= tick
                    and r["tick"] == r["raw_tick"] - START,
                    "receipt mismatch",
                )
                receipts.update(event)
                last = r["raw_tick"]
                if r["event"] == "done":
                    break
                require(
                    r["event"] in ("wait", "resize") and last < tick,
                    "incomplete receipt",
                )
        position = r["position"]
        require(
            last == tick
            and (position["x"] * 256, position["y"] * 256, r.get("moved", 0))
            == (int(x), int(y), int(moved)),
            "observation mismatch",
        )
        require(r["queue"] == 0, "pending handcrafts")
        raw = read_line(plan)
        next_order = json.loads(raw)
        require(
            next_order["step"] == step + 1 and next_order["accepted"] is True,
            "bad next step",
        )
        installed.extend(raw[:-1])
    with (folder / MOD / "route.lua").open("rb") as fp:
        require(fp.read(len(installed)) == installed, "controller and plan differ")
    return dict(
        sender=meta["name"],
        tick=tick,
        step=step,
        origin=identity,
        plans=commands.hexdigest(),
        receipts=receipts.hexdigest(),
        decisions=decisions.hexdigest(),
        last_decision=final_decision,
        observation=r,
        proposal=next_order,
    )


def confirmation(root, run, tick):
    """Read the donor's next tick strictly after the completed selection."""
    folder = root / "experiments" / run
    out = folder / "profile/script-output"
    meta = json.loads((folder / "metadata.json").read_bytes())
    with (out / "decision.txt").open() as fp:
        decision = next(islice(fp, tick - meta["after_tick"] - 1, None)).strip()
    with (out / "route.jsonl").open() as fp:
        receipt = next(v for v in map(json.loads, fp) if v["raw_tick"] >= tick)
    with (folder / "plan.jsonl").open() as fp:
        action = json.loads(next(islice(fp, receipt["step"], None)))
    return dict(sender=meta["name"], decision=decision, receipt=receipt, order=action)
