"""Exclude unsubmitted furnace alternatives that cannot start by minute 178.

This is a generator filter. It never rewrites the scheduler or a receipt.
Only use cuts observed by this worker with the same loaded controller.
"""

from hashlib import sha256
import json
import re

PAIR = re.compile(r"extra178-(?:2|4|6|8|10)-(?:joint|split)-[ns]-(?:east|all)")
SAVE = "9096dcbe174a50e6d095ab97897d9c7b1217826a94c494cb8b3bb67220425feb"


def identity(item, binary):
    """The only eligible alternatives differ in the final furnace visits."""
    cp = item["cp"]
    if (
        item["minutes"] != 178
        or cp.name != "checkpoint-iny85lk0"
        or not PAIR.fullmatch(item["name"])
        or item.get("proof")
        or item.get("retry")
        or item.get("live_inputs") is not None
        or item.get("control")
        or item["plan"][-1]["action"] == "launch-rocket"
    ):
        return None
    try:
        files = (binary, cp / "start.zip", cp / "checkpoint.json")
        stamps = tuple(
            (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
            for s in (p.stat() for p in files)
        )
    except OSError:
        return None
    return item["name"].rsplit("-", 1)[0], cp, stamps


def cut(proposal, result, folder, queue):
    """Return an inclusive prefix digest only for a verified clock stop."""
    try:
        if (
            result["state"] != "cut"
            or result.get("infrastructure")
            or result["reason"] not in ("approach", "transferring")
        ):
            return None
        cp, step = proposal["cp"], result["step"]
        if not proposal.get("identity") or proposal["identity"] != identity(
            proposal, queue.B
        ):
            return None
        meta = json.loads((folder / "metadata.json").read_bytes())
        measured = result["measured"]
        plan = proposal["plan"]
        if not (
            result["id"] == folder.name
            and result["checkpoint"] == meta["parent"] == cp.name
            and result == json.loads((folder / "supply-result.json").read_bytes())
            and result["minute"] == 178
            and result["last_tick"] == measured["tick"] == 640800
            and 10959 < step == measured["step"] < meta["last"] == len(plan) - 1
            and plan[step]["accepted"] is True
            and meta["after_tick"] == 607815
            and meta["after_step"] == 10959
            and meta["checkpoint"] == SAVE
            and meta["route_source"]
            == proposal["digest"]
            == sha256((folder / "plan.jsonl").read_bytes()).hexdigest()
            and sha256((folder / "start.zip").read_bytes()).hexdigest() == SAVE
        ):
            return None
        mod = "mods/one-engineer_1.0.0"
        for name in ("curriculum.lua", "control.lua"):
            if (folder / mod / name).read_bytes() != (
                cp.parent / "checkpoint-xscyd0e7" / mod / name
            ).read_bytes():
                return None
        trace = (folder / "profile/script-output/decision.txt").read_bytes()
        if (
            sha256(trace).hexdigest() != result["decision"]
            or trace.count(b"\n") != 32984
            or not trace.startswith(b"607065 10960 ")
            or not trace.rstrip()
            .rsplit(b"\n", 1)[-1]
            .startswith(f"640048 {step} ".encode())
        ):
            return None
        return step, sha256(queue.encode(plan[: step + 1])).digest(), folder.name
    except (OSError, ValueError, IndexError, TypeError, KeyError):
        return None


def duplicate(plan, evidence, encode):
    if evidence is None:
        return False
    step, digest, _ = evidence
    return len(plan) > step + 1 and sha256(encode(plan[: step + 1])).digest() == digest
