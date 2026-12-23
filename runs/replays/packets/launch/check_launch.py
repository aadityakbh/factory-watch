"""Check the game clock and observed victories in two edited-for-privacy logs."""

import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOGS = {
    "reference.txt": (
        "5829d8d02e8f3c8ef1cd47ee3c20e866f7d299e10ec0a3f5ced6811a643c19cd",
        (424665, 425557, 426719),
    ),
    "revised.txt": (
        "af8f2f0cd170e111c09beb6c07424dcf8b0cc688527fdc0717f206ae5750c527",
        (422736, 423626, 424788),
    ),
}


def check(name: str) -> int:
    digest, expected = LOGS[name]
    data = (HERE / name).read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{name} has changed")
    text = data.decode("utf-8")
    if (
        "Factorio 2.0.77 (build 84539," not in text
        or "Checksum of base: 1879415942" not in text
        or not text.strip().endswith("Goodbye")
        or re.search(
            r"desync|crc test|mismatch|error |SIGTERM|SIGINT|fatal|cannot play replay",
            text,
            re.I,
        )
    ):
        raise ValueError(f"{name} failed engine log checks")

    def records(tag: str) -> list[dict]:
        marker = f" {tag} "
        return [
            json.loads(line.split(marker, 1)[1])
            for line in text.splitlines()
            if marker in line
        ]

    (victory,) = records("LAB_ROCKET")
    if victory["won"] is not True or victory["version"] != "2.0.77":
        raise ValueError(f"{name} lacks a confirmed victory")
    finish = victory["tick"]
    if [r["tick"] for r in records("LAB_MINUTE")] != list(range(3600, finish, 3600)):
        raise ValueError(f"{name} has missing or unordered minute samples")
    events = records("FINISH_WINDOW")
    if any(r["speed"] != 1 for r in events + records("RACE_FLOW") + records("SUPPLY")):
        raise ValueError(f"{name} has an unexpected game speed")
    times = {e["status"]: e["tick"] for e in reversed(events)}
    actual = (times["create_rocket"], times["launch_starting"], finish)
    if actual != expected or finish - actual[1] != 1162:
        raise ValueError(f"{name} has inconsistent launch timing")
    print(f"{name}  creation {actual[0]}  launch {actual[1]}  victory {finish}")
    return finish


if __name__ == "__main__":
    gain = check("reference.txt") - check("revised.txt")
    print(f"Assisted ending saved {gain:,} ticks ({gain / 60:.3f} game seconds).")
