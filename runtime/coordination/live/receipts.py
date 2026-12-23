"""Audit handoffs from compact receipts or export them from local practice logs."""

import argparse
import hashlib
import json
from itertools import islice
from pathlib import Path


def check(value, reason):
    if not value:
        raise ValueError(reason)


def read(p):
    return json.loads(p.read_bytes())


def entries(p):
    with p.open("rb") as f:
        for line in f:
            yield json.loads(line)


def capture(root, wave, role, first, last, deposits):
    folder = root / "chains" / wave
    runs = read(folder / "runs.json")
    ref = wave + "-scout"
    label = wave + "-" + role
    peers = []
    for name in (ref, label):
        run = runs[name]
        path = root / "experiments" / run["id"]
        meta = read(path / "metadata.json")
        out = path / "profile/script-output"
        check(
            read(path / "supply-result.json") == run and meta["name"] == name,
            "unmatched run",
        )
        done = {
            r["step"]: r for r in entries(out / "route.jsonl") if r["event"] == "done"
        }
        n = done[last]["raw_tick"] - meta["after_tick"]
        with (out / "decision.txt").open("rb") as f:
            data = b"".join(islice(f, n))
        check(data.count(b"\n") == n, "incomplete decisions")
        prefix = [r for r in entries(out / "route.jsonl") if r["step"] <= last]
        peers.append(
            dict(
                name=name,
                run=run["id"],
                start=run["start"],
                end=run["start"] + run["seconds"],
                save=meta["checkpoint"],
                origin=meta["after_tick"],
                decisions=n,
                decisionHash=hashlib.sha256(data).hexdigest(),
                routeHash=hashlib.sha256(
                    json.dumps(prefix, sort_keys=True).encode()
                ).hexdigest(),
                result=run["state"],
                reason=run["reason"],
            )
        )
    orders = {
        r["step"]: r
        for r in entries(path / "plan.jsonl")
        if first <= r["step"] <= last + deposits
    }
    actions = []
    for i in range(first, last + deposits + 1):
        r = done[i]
        request = orders[i]["request"]
        actions.append(
            dict(
                step=i,
                tick=r["raw_tick"],
                queue=r["queue"],
                action=r["action"],
                item=request.get("item"),
                count=request.get("count"),
                moved=r.get("moved"),
            )
        )
    events = [
        r
        for r in entries(folder / "exchange.jsonl")
        if r["role"] in (label, ref) and r["phase"] != "ready"
    ]
    native = list(entries(out / "handoffs.jsonl"))
    return dict(
        peers=peers,
        first=first,
        last=last,
        deposits=deposits,
        before=done[first - 1]["raw_tick"],
        events=events,
        native=native,
        actions=actions,
    )


def verify(batch):
    a, b = batch["peers"]
    start = max(a["start"], b["start"])
    stop = min(a["end"], b["end"])
    keys = ("save", "origin", "routeHash", "decisions", "decisionHash")
    check(
        all(a[k] == b[k] and a[k] for k in keys) and a["run"] != b["run"],
        "incompatible games",
    )
    first, last = batch["first"], batch["last"]
    done = batch["actions"]
    check(
        [r["step"] for r in done] == list(range(first, last + batch["deposits"] + 1)),
        "missing action",
    )
    grants = [r for r in batch["events"] if r["role"] == a["name"]]
    followers = [r for r in batch["events"] if r["role"] == b["name"]]
    n = last - first + 1
    check(
        len(grants) == n and len(followers) == len(batch["native"]) == 2 * n + 1,
        "incomplete exchange",
    )
    for event, logged in zip(followers, batch["native"]):
        check(
            logged["source"] == a["name"]
            and all(
                event.get(k) == logged.get(k)
                for k in ("phase", "step", "tick", "received")
            ),
            "receiver log mismatch",
        )
    prev = batch["before"]
    for i, g in enumerate(grants):
        accepted, executed = followers[i * 2 : i * 2 + 2]
        r = done[i]
        check(
            (g["phase"], accepted["phase"], executed["phase"])
            == ("done", "accepted", "executed")
            and g["step"] == accepted["step"] == executed["step"] == r["step"]
            and g["at"] <= accepted["at"] <= executed["at"]
            and g["action"] == r["action"]
            and accepted["received"]
            <= accepted["tick"]
            == prev
            < r["tick"]
            == executed["tick"]
            == g["tick"]
            and r["queue"] == 0,
            "offer did not precede a matching execution",
        )
        if r["action"] in ("extract", "insert"):
            check(r["count"] == r["moved"] > 0, "incomplete shared transfer")
        prev = r["tick"]
    after = followers[-1]
    check(
        after["step"] == last + 1
        and after["phase"] == "chained"
        and after["tick"] == prev
        and prev - a["origin"] == a["decisions"],
        "incorrect branch point",
    )
    for row in done[n:]:
        check(
            row["action"] == "insert"
            and row["item"] == "coal"
            and row["moved"] == row["count"] > 0
            and row["tick"] > prev,
            "unconfirmed fuel delivery",
        )
        prev = row["tick"]
    return dict(
        receiver=b["name"],
        shared=n,
        deposits=batch["deposits"],
        overlap=round(max(0, stop - start), 3),
        live=all(start <= e["at"] <= stop for e in batch["events"]),
        outcome=b["result"],
        reason=b["reason"],
    )


def export(root):
    yield capture(root, "relay4094000", "chain", 1879, 1899, 38)
    for label in ("stock", "reserve", "carry"):
        yield capture(root, "stock9999000", label, 9328, 9329, 5)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--export", type=Path, metavar="CONTROL_RUNS")
    args = ap.parse_args()
    data = (
        list(export(args.export))
        if args.export
        else read(Path(__file__).with_name("receipts.json"))
    )
    result = list(map(verify, data))
    print(
        json.dumps(data if args.export else result, indent=None if args.export else 2)
    )
