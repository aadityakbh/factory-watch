"""Check the portable minute series against its receipt and the archived reference."""

import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parents[2] / "runtime/watch/desktop/jehor-scale.json"
REF_FIELDS = {"jehor_iron_plates": "iron", "jehor_green_used": "greenUsed",
              "jehor_blue_made": "blue", "jehor_blue_used": "blueUsed",
              "jehor_rocket_parts": "parts"}
FIRST = {"green_used": 20, "blue_made": 50, "blue_used": 65, "rocket_parts": 60,
         "drills_blocked": 11, "furnaces_out_of_fuel": 11, "furnaces": 11,
         "labs_working": 11, "labs_missing_packs": 11, "labs": 11}
TOTALS = ("iron_plates", "copper_plates", "blue_made", "blue_used", "green_used", "commands")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(data, reference, proof, progress):
    require(sha256(data).hexdigest() == proof["minutes_sha256"], "CSV checksum changed")
    require(sha256(reference).hexdigest() == proof["jehor_sha256"], "Reference checksum changed")
    ref = json.loads(reference)
    rows = list(csv.DictReader(StringIO(data.decode("utf-8"))))
    require(len(rows) == proof["minutes"] == 102, "Expected 102 game minutes")
    require(set(ref) == {str(n) for n in range(2, 103, 2)}, "Incomplete JeHor archive")
    # The extra item log comes from the uninterrupted replay alone. Keep it
    # separate from the five logs compared byte for byte across save points.
    require(sha256(progress).hexdigest() == proof["supplemental_progress_sha256"],
            "Supplemental observations changed")
    items = list(map(json.loads, progress.splitlines()))
    first = FIRST["rocket_parts"]
    require(len(items) == len(rows) - first + 1, "Incomplete rocket part observations")
    for minute, item in enumerate(items, first):
        row = rows[minute - 1]
        require(item["tick"] == 3600 * minute, f"Item observation missing at {minute}")
        require(row["rocket_parts"] == str(item["rocket_parts"]), f"Parts mismatch at {minute}")
        if row["blue_used"]:
            require(row["blue_used"] == str(item["blueUsed"]), f"Science mismatch at {minute}")
    previous = {}
    last_gain = {}
    for minute, row in enumerate(rows, 1):
        require(row["minute"] == str(minute), f"Missing game minute {minute}")
        for column, key in REF_FIELDS.items():
            expected = "" if minute % 2 else str(ref[str(minute)][key])
            require(row[column] == expected, f"JeHor mismatch at minute {minute}, {column}")
        for key, start in FIRST.items():
            require((row[key] == "") == (minute < start), f"Unexpected {key} coverage at {minute}")
        for key in TOTALS:
            if row[key] == "":
                continue
            n = int(row[key])
            require(n >= previous.get(key, 0), f"{key} decreased at minute {minute}")
            if n > previous.get(key, 0):
                last_gain[key] = minute
            previous[key] = n
        if row["blue_used"]:
            require(int(row["blue_used"]) <= int(row["blue_made"]), "More packs used than made")
        if row["labs"]:
            for total, parts in (("drills", ("drills_mining", "drills_blocked")),
                                 ("labs", ("labs_working", "labs_missing_packs")),
                                 ("furnaces", ("furnaces_out_of_fuel",))):
                require(sum(int(row[k]) for k in parts) <= int(row[total]),
                        f"Invalid {total} counts at minute {minute}")
    require(previous["commands"] == proof["commands"], "Command count differs")
    logs = proof["logs"]
    for name, lines in (("decision.txt", 102 * 3600 - 751), ("supply.jsonl", 102),
                        ("machines.jsonl", 102), ("gates.jsonl", 83)):
        require(logs[name]["lines"] == lines, f"Unexpected line count for {name}")
    require(logs["route.jsonl"]["lines"] >= proof["commands"], "Incomplete route log count")
    require(len(logs) == 5 and all(len(bytes.fromhex(item["sha256"])) == 32
                                   for item in logs.values()), "Expected five log digests")
    require(last_gain == proof["last_increase_minute"], "Production timeline differs")
    require(proof["samples"] == {col: sum(row[col] != "" for row in rows)
                                 for col in (*FIRST, *REF_FIELDS)}, "Sample count differs")
    return rows[-1], last_gain


def main():
    reference = REFERENCE.read_bytes()
    maps, plans = set(), set()
    for prefix in ("", "combined-", "sustained-"):
        proof = json.loads((HERE / (prefix + "proof.json")).read_bytes())
        data = (HERE / (prefix + "minutes.csv")).read_bytes()
        progress = (HERE / (prefix + "progress-items.jsonl")).read_bytes()
        end, gain = check(data, reference, proof, progress)
        maps.add(proof["map_sha256"])
        require(len(maps) == 1, "Starting maps differ")
        require(proof["plan_sha256"] not in plans, "Duplicate route")
        plans.add(proof["plan_sha256"])
        print(f"{proof['route']} · {proof['minutes']} game minutes and 51 JeHor samples checked")
        print(f"Iron last increased at minute {gain['iron_plates']}, copper at "
              f"{gain['copper_plates']}, blue made at {gain['blue_made']} "
              f"and blue used at {gain['blue_used']}.")
        print(f"At minute 102 the labs had used {int(end['blue_used']):,} blue packs "
              f"versus JeHor’s {int(end['jehor_blue_used']):,}. "
              f"{end['labs_working']}/{end['labs']} labs were working. "
              f"Rocket parts built {end['rocket_parts']} vs {end['jehor_rocket_parts']}.")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, TypeError) as exc:
        raise SystemExit(f"Check failed. {exc}") from exc
