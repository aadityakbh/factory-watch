"""The sprint clock uses absolute map ticks. Only an on-time native ascent can win."""

import json
from pathlib import Path

REFERENCE = 426719
DEADLINE = REFERENCE + 60 * 3600
MINUTE = (DEADLINE + 3599) // 3600
END = MINUTE * 3600
LAUNCH = "launch-rocket"


def contender(rows):
    return bool(
        rows and rows[-1].get("action") == LAUNCH and rows[-1].get("accepted") is True
    )


def horizon(variants, minutes):
    """One batch shares a clock. Leave short tests and historical routes alone."""
    if (
        type(minutes) is int
        and 118 <= minutes < MINUTE
        and any(map(contender, variants.values()))
    ):
        return MINUTE
    return minutes


def _replace(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"unexpected generated controller near {before!r}")
    return text.replace(before, after, 1)


def _last(path):
    with path.open("rb") as f:
        f.seek(max(0, f.seek(0, 2) - 65536))
        raw = f.read()
    if not raw.endswith(b"\n"):
        raise ValueError(f"missing or partial {path.name}")
    return json.loads(raw.splitlines()[-1])


def install(folder: Path):
    """Patch just this prepared 179-minute sandbox, before the engine starts."""
    if not contender([_last(folder / "plan.jsonl")]):
        return False
    mod = folder / "mods/one-engineer_1.0.0"
    control, actor = mod / "control.lua", mod / "curriculum.lua"
    script, logic = control.read_text(), actor.read_text()
    if f"  if game.tick=={END} then" not in script or (folder / "console.log").exists():
        raise ValueError("need an unstarted 179-minute trial")
    # Preserve observation, decision logging, idle ticks and the normal end sample.
    # Bypass walking and every action except the read-only part of launch().
    script = _replace(
        script,
        "  if need then\n",
        f"""  if game.tick>{DEADLINE} then
    halt(p)
    if p.mining_state.mining then p.mining_state={{mining=false}} end
    ok,why=act(p,s)
  elseif need then
""",
    )
    script = _replace(
        script,
        'if s.action=="launch-rocket" then bound=21600 end',
        f'if s.action=="launch-rocket" or game.tick>{DEADLINE} then bound=budget end',
    )
    guard = "  if active.id~=s.step then"
    logic = _replace(
        logic,
        guard,
        f"""  if game.tick>{DEADLINE} then
    if s.action=="launch-rocket" and pending and pending.ascent and
       pending.ascent<={DEADLINE} and pending.finished_at_ascent then
      return launch(p,s)
    end
    return false,"finish_deadline"
  end
"""
        + guard,
    )
    # Fresh-from-start controllers lack the checkpoint-only flows.jsonl hook.
    key = "    s.launch={order_tick="
    logic = _replace(
        logic,
        key,
        """    local parts=p.force.get_item_production_statistics(p.surface).get_input_count("rocket-part")
    s.launch={rocket_parts=parts,order_tick=""",
    )
    actor.write_text(logic)
    control.write_text(script)
    return True


def _check(ok, reason):
    if not ok:
        raise ValueError(reason)


def _native(folder):
    out = folder / "profile/script-output"
    event = json.loads((out / "ascent.jsonl").read_bytes())  # exactly one JSON object
    final = _last(out / "route.jsonl")
    result = final["launch"]
    order, tick, finish = event["order_tick"], event["launch_tick"], final["raw_tick"]
    step = event["step"]
    _check(
        all(type(i) is int and i > 0 for i in (order, tick, finish, event["silo"]))
        and order < tick <= finish,
        "invalid victory clock",
    )
    _check(
        final["action"] == LAUNCH
        and final["event"] == "done"
        and final["step"] == step
        and event["player"] == 1
        and all(event[k] == result[k] for k in ("silo", "order_tick", "launch_tick")),
        "different launch",
    )
    _check(
        event["finished"] is True
        and result["finished"] is True
        and (result["finished_now"] is True or result["continuing"] is True)
        and type(result["rockets"]) is int
        and result["rockets"] == 1,
        "unconfirmed native victory",
    )
    with (out / "route.jsonl").open("rb") as f:
        _check(
            any(
                a.get("raw_tick") == order
                and a.get("step") == step
                and a.get("event") == "wait"
                and a.get("action") == LAUNCH
                and a.get("why") == "awaiting_ascent"
                for a in map(json.loads, f)
            ),
            "missing launch request",
        )
    flow = out / "flows.jsonl"
    parts = result.get("rocket_parts")
    if flow.exists():
        row = _last(flow)
        _check(
            row["event"] == "done"
            and row["step"] == step
            and row["raw_tick"] == finish
            and row["launched"] == 1
            and row["rocket_parts"] == 100,
            "inconsistent terminal flow",
        )
        if parts is None:
            parts = row["rocket_parts"]
    _check(parts == 100, "expected 100 rocket parts")
    return dict(
        launch_tick=tick,
        order_tick=order,
        finished_tick=finish,
        silo=event["silo"],
        step=step,
        rocket_parts=parts,
        launched=1,
    )


def audit(folder: Path):
    """Audit a completed trial after the caller checks engine success and sample tick."""
    try:
        result = _native(folder)
        tick = result["launch_tick"]
        _check(
            tick <= DEADLINE and result["finished_tick"] < END, "outside sprint window"
        )
        final = _last(folder / "plan.jsonl")
        _check(
            contender([final]) and final["step"] == result["step"],
            "not the planned final launch",
        )
        return dict(
            result,
            won=True,
            deadline_tick=DEADLINE,
            seconds=tick / 60,
            behind_record_ticks=tick - REFERENCE,
        )
    except (OSError, KeyError, IndexError, TypeError, AttributeError) as exc:
        raise ValueError(f"incomplete victory evidence: {exc}") from exc
