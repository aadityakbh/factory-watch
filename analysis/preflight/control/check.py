"""Run python3 check.py from any directory. No historical game logs required."""
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PAIRS = (
    ("Gun turrets", "r168", "r170"),
    ("Firearm magazines", "r171", "r172"),
    ("Inserters", "checkpoint-8ulh1ttx", "checkpoint-a8fyb46j"),
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def run(cost):
    data = json.loads((HERE / "fixtures.json").read_text(encoding="utf-8"))
    cases = {entry["id"]: entry for entry in data}
    require(len(data) == len(cases) == 6, "Expected six distinct fixtures")
    for name, short, funded in PAIRS:
        print(name)
        for key in (short, funded):
            case = cases[key]
            anchor, orders = case["anchor"], case["orders"]
            require(anchor["event"] == "done" and anchor["queue"] == 0,
                    f"{key} needs an empty queue after a completed order")
            result = cost.project(anchor["inventory"], orders, anchor["step"] + 1)
            require(result["projected"] == len(orders) and result["stoppedAt"] is None,
                    f"{key} stopped before the last order")
            gap = case["expected"]["firstGap"]
            require(result["firstGap"] == gap and result["gaps"] == ([gap] if gap else []),
                    f"{key} expected {gap}, observed {result['gaps']}")
            end = orders[-1]["step"]
            if key == short:
                require(gap and gap["step"] == end and case["outcome"]["event"] == "blocked",
                        f"{key} needs a recorded block at step {end}")
                reason = "cannot_craft" if gap["action"] == "craft" else "short"
                code = f"{reason}:{gap['item']}:{gap['modeledLimit']}/{gap['request']}"
                require(case["outcome"]["why"] == code, f"{key} blocker mismatch")
                missing = ", ".join(f"{n} {k}" for k, n in gap["missing"].items())
                print(f"  {key} blocked at {end} | {code} | missing {missing}")
            else:
                require(gap is None and case["outcome"]["event"] == "done",
                        f"{key} needs recorded acceptance at step {end}")
                print(f"  {key} funded through {end} | order accepted")
    print("6/6 historical intervals matched. Each begins at an observed empty crafting queue.")
    print("Only the orders shown are tested. A queued craft may finish later.")
    print("Source stock, travel, build access, research timing and launch remain unverified.")
    print("Variable withdrawals prevented earlier forecasts for r168 and checkpoint-8ulh1ttx.")


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("cost", HERE.parent / "cost.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        run(module)
    except (OSError, KeyError, TypeError, ValueError, IndexError) as exc:
        sys.exit(f"Offline check failed | {exc}")
