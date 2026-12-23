"""Verify extracted furnace logs, or pass the path to their ZIP. Standard library only."""

import csv
import io
import json
import sys
import zipfile
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent


def check(ok, what):
    if not ok:
        raise ValueError(what)


def verify(filename=None):
    # An extracted copy reads its own files. The Watch installation can also
    # check an archive against its separately published manifest and table.
    with zipfile.ZipFile(filename) if filename else nullcontext() as z:
        if z:
            check(len(z.namelist()) == len(set(z.namelist())), "duplicate ZIP entries")
        read = z.read if z else lambda name: (HERE / name).read_bytes()
        proof = json.loads(read("manifest.json"))
        if filename and (HERE / "furnace-proof.json").is_file():
            check(
                json.loads((HERE / "furnace-proof.json").read_bytes()) == proof,
                "wrong manifest",
            )
        if filename and (HERE / "furnaces.csv").is_file():
            table = (HERE / "furnaces.csv").read_bytes()
            if "furnaces.csv" in z.namelist():
                check(
                    z.read("furnaces.csv").splitlines() == table.splitlines(),
                    "wrong table",
                )
        else:
            table = read("furnaces.csv")
        check_record(read, proof, table)


def check_record(read, proof, table):
    result = proof["result"]
    check(
        result["state"] == "passed"
        and result["checkpoint"] is None
        and result["minute"] == 72,
        "wrong experiment",
    )
    data = [
        r
        for r in csv.DictReader(io.StringIO(table.decode("utf-8")))
        if r["attempt"] == result["id"]
    ]
    check([int(r["minute"]) for r in data] == list(range(42, 73, 2)), "minutes")
    check(all(r["route"] == proof["name"] for r in data), "route name")
    check(
        set(proof["matches"])
        == {
            "decision.txt",
            "machines.jsonl",
            "route.jsonl",
            "supply.jsonl",
            "gates.jsonl",
        },
        "file set",
    )
    for file, m in proof["matches"].items():
        blob = read(file)
        check(
            sha256(blob).hexdigest() == m["sha256"] and blob.count(b"\n") == m["lines"],
            file,
        )
        if file == "decision.txt":
            check(m["sha256"] == result["decision"], "decisions")
            check(m["lines"] == 72 * 3600 - 751, "time span")
            check(
                all(
                    int(line.partition(b" ")[0]) == k
                    for k, line in enumerate(io.BytesIO(blob))
                ),
                "continuous inputs",
            )
    orders = read("plan.jsonl")
    check(sha256(orders).hexdigest() == proof["plan_sha256"], "plan")
    plan = [(r["step"], r["action"]) for r in map(json.loads, io.BytesIO(orders))]
    actions = [
        r
        for r in map(json.loads, io.BytesIO(read("route.jsonl")))
        if r["event"] == "done"
    ]
    check(
        [step for step, _ in plan] == list(range(result["step"] + 1)), "order sequence"
    )
    check(plan == [(a["step"], a["action"]) for a in actions], "actions")
    check(actions[-1]["raw_tick"] == result["last_tick"], "last action")
    supply = {r["tick"]: r for r in map(json.loads, io.BytesIO(read("supply.jsonl")))}
    gates = {r["tick"]: r for r in map(json.loads, io.BytesIO(read("gates.jsonl")))}
    check(supply[72 * 3600] == result["measured"], "last measurement")
    for row in data:
        t = int(row["minute"]) * 3600
        for k, src in (
            ("iron", "iron"),
            ("copper", "copper"),
            ("powered", "powered"),
            ("installed", "installed"),
            ("mining", "mining"),
            ("boilerFuel", "fuel"),
        ):
            check(int(row[k]) == supply[t][src], k)
        for k, src in (
            ("blue", "blue"),
            ("usedBlue", "blueUsed"),
            ("usedGreen", "greenUsed"),
            ("steel", "steelMade"),
        ):
            check((int(row[k]) if row[k] else None) == gates[t].get(src), k)
        check(row["oil"] == str(gates[t].get("advancedOil", "")), "research")
    check(gates[72 * 3600].get("advancedOil") is True, "oil incomplete at 72 minutes")
    first = min(t for t, g in gates.items() if g.get("advancedOil") is True)
    check(
        all(g.get("advancedOil") is True for t, g in gates.items() if t >= first),
        "inconsistent oil samples",
    )
    print(
        "Verified",
        len(plan),
        "orders and",
        len(data),
        "measurements against five recorded logs.",
    )
    print(
        "First sample confirming Advanced Oil Processing at game minute", first // 3600
    )


if __name__ == "__main__":
    if len(sys.argv) > 2:
        sys.exit("Usage: python3 -B check_furnaces.py [archive.zip]")
    verify(sys.argv[1] if len(sys.argv) == 2 else None)
