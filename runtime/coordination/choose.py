"""Simulate one synchronized proposal. No command is sent to a game."""

import argparse
import json
from dataclasses import asdict, dataclass
from pathlib import Path

from archive import START, capture, confirmation, require

HERE = Path(__file__).resolve().parent
ONE, TWO = "checkpoint-dj0izvpa", "checkpoint-pgt12r2k"
TICK = 405124


@dataclass(frozen=True)
class Offer:
    sender: str
    tick: int
    step: int
    origin: str
    plans: str
    receipts: str
    decisions: str
    last_decision: str
    observation: dict
    proposal: dict


def offer(run, tick, root=None):
    if root:
        return Offer(**capture(root, run, tick))
    path = HERE / f"offers-{tick}.json"
    require(path.is_file(), "tick unavailable in demo")
    record = json.loads(path.read_bytes()).get(run)
    require(record and record["tick"] == tick, "offer unavailable")
    return Offer(**record)


def stopped(decision, receipt, tick, step):
    x, y = receipt["position"]["x"], receipt["position"]["y"]
    require(
        receipt["event"] == "done"
        and receipt["raw_tick"] == tick
        and receipt["step"] == step
        and receipt["tick"] == tick - START,
        "incomplete action",
    )
    expected = f"{tick - START} {step} done -1 {int(x * 256)} {int(y * 256)} {receipt.get('moved', 0)}"
    require(decision.split() == expected.split(), "in-flight action or movement")


def choose(receiver, donor):
    """Compare only the two offers, using a donor selected before the round."""
    require(receiver.sender != donor.sender, "same sender")
    require(receiver.origin == donor.origin, "different origin")
    require(
        (receiver.tick, receiver.step) == (donor.tick, donor.step),
        "stale or misaligned",
    )
    for peer in (receiver, donor):
        stopped(peer.last_decision, peer.observation, peer.tick, peer.step)
        require(peer.observation["queue"] == 0, "pending handcrafts")
        require(
            peer.proposal["step"] == peer.step + 1
            and peer.proposal["accepted"] is True,
            "wrong next order",
        )
    require(receiver.observation == donor.observation, "divergent observation")
    for attr in ("plans", "receipts", "decisions"):
        require(getattr(receiver, attr) == getattr(donor, attr), "divergent " + attr)
    return dict(
        mode="offline",
        submitted_to_recipient=False,
        at=receiver.tick,
        issue_at=receiver.tick + 1,
        receiver=receiver.sender,
        donor=donor.sender,
        changed=receiver.proposal != donor.proposal,
        original=receiver.proposal,
        proposed=donor.proposal,
    )


def confirm(result, record):
    """The donor's own recorded outcome is available only after choosing."""
    r = record["receipt"]
    order = result["proposed"]
    require(
        record["sender"] == result["donor"] and record["order"] == order,
        "unrelated donor record",
    )
    stopped(record["decision"], r, result["issue_at"], order["step"])
    require(
        r["action"] == order["action"] == "craft" and r["queue"] > 0, "craft not queued"
    )
    return dict(
        tick=r["raw_tick"],
        step=r["step"],
        queued=order["request"],
        queue_entries=r["queue"],
    )


def demo(tick=TICK, donor_tick=None, root=None, evidence=False):
    require(donor_tick is None or donor_tick <= tick, "donor ahead of recipient")
    receiver = offer(ONE, tick, root)
    donor = offer(TWO, tick if donor_tick is None else donor_tick, root)
    result = choose(receiver, donor)
    if evidence:
        result["offers"] = [asdict(receiver), asdict(donor)]
    if tick == TICK:
        if root:
            record = confirmation(root, TWO, tick + 1)
        else:
            record = json.loads((HERE / "donor-405125.json").read_bytes())
        result["recorded_donor_only"] = confirm(result, record)
        if evidence:
            result["donor_evidence"] = record
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, help="reconstruct from original practice archive"
    )
    parser.add_argument("--tick", type=int, default=TICK)
    parser.add_argument("--donor-tick", type=int)
    parser.add_argument("--evidence", action="store_true")
    try:
        result = demo(**vars(parser.parse_args()))
    except (ValueError, OSError, KeyError, StopIteration) as exc:
        parser.exit(1, json.dumps({"rejected": str(exc)}) + "\n")
    print(json.dumps(result, separators=(",", ":")))
