"""Extracted boundaries of the Zaspar experiment driver. No launcher or scheduler."""

import hashlib
import json
import shutil
from pathlib import Path
from zipfile import ZipFile

MOD = Path("mods/one-engineer_1.0.0")
OUTPUT = Path("profile/script-output")

# materialize.py, after drive.lua records completion and increments the Lua index.
# The earlier starter.py trials used this hook without the queue/idle assertion.
SAVE = """    if s.step == TARGET then
      assert(not p.walking_state.walking and p.crafting_queue_size == 0)
      storage.cut = {
        index = index, tick = game.tick, step = s.step,
        position = p.position, start = start, first = first
      }
      flush()
      log("FORK cut "..s.step.." tick "..game.tick)
    end
"""

# cut.py with the expected-step check from resume_blue.py. This runs immediately
# after the driver acquires player 1, before its normal new-game initialization.
RESTORE = """  if not start then
    assert(storage.cut and storage.cut.step == TARGET, "wrong save")
    local a = storage.cut
    log("RESTORE at "..game.tick.." from "..a.tick.." next "..a.index
      .." players "..#game.players.." online "..#game.connected_players)
    assert(game.tick == a.tick + 1 and #game.players == 1
      and p and p.character and p.connected, "different clock or engineer")
    assert(a.start == 751 and dist(a.position, p.position) < 0.25
      and route.moves[a.index].step == a.step + 1)
    index, start, began = a.index, a.start, a.tick
    first = a.first
    storage.cut = nil
  end
"""


def rows(data: bytes) -> list[dict]:
    return [json.loads(line) for line in data.splitlines()]


def require_prefix(saved: list, proposed: list, step: int) -> None:
    """A branch may replace future requests only. Steps are zero-based."""
    end = step + 1
    if step < 0 or min(len(saved), len(proposed)) < end:
        raise ValueError("plan does not reach the checkpoint")
    if saved[:end] != proposed[:end]:
        raise ValueError(f"plan differs at or before step {step}")


def compare_log(reference: bytes, before: bytes, after: bytes, *, window=False) -> None:
    """Compare entire logs, or a declared shorter window as in the two restart tests."""
    combined = before + after
    expected = reference[: len(combined)] if window else reference
    if combined != expected:
        mismatch = next(
            (i for i, (a, b) in enumerate(zip(combined, expected)) if a != b),
            min(len(combined), len(expected)),
        )
        line = combined[:mismatch].count(b"\n") + 1
        raise ValueError(f"replay differs at byte {mismatch} (line {line})")


def save_digest(path: Path) -> str:
    with ZipFile(path) as archive:
        if (
            not any("/level.dat" in name for name in archive.namelist())
            or archive.testzip()
        ):
            raise ValueError("invalid Factorio save container")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def copy_save(source: Path, destination: Path) -> str:
    digest = save_digest(source)
    with source.open("rb") as src, destination.open("xb") as dst:
        shutil.copyfileobj(src, dst)
    if save_digest(destination) != digest:
        raise ValueError("save copy failed verification")
    return digest


def insert_hook(control: Path, marker: str, replacement: str, step: int) -> None:
    driver = control.read_text()
    if driver.count(marker) != 1 or type(step) is not int or step < 0:
        raise ValueError("unexpected driver or step")
    control.write_text(driver.replace(marker, replacement.replace("TARGET", str(step))))


def materialize(parent: Path, destination: Path, step: int, *, runner) -> dict:
    """Advance a fresh copy using an injected, isolated Factorio runner."""
    reference = parent / OUTPUT
    events = rows((reference / "route.jsonl").read_bytes())
    index = next(
        i for i, e in enumerate(events) if e["step"] == step and e["event"] == "done"
    )
    cut = events[index]
    decisions = (reference / "decision.txt").read_bytes()
    needle = f"{cut['tick']} {step} done -1 ".encode()
    start = decisions.index(needle)
    if cut["queue"] or (start and decisions[start - 1 : start] != b"\n"):
        raise ValueError("checkpoint requires an idle engineer and empty queue")
    end = decisions.index(b"\n", start) + 1

    destination.mkdir()
    shutil.copytree(parent / "mods", destination / "mods")
    original, copy = parent / "start.zip", destination / "start.zip"
    digest = copy_save(original, copy)
    marker = "    if splits[s.step] then"
    insert_hook(destination / MOD / "control.lua", marker, SAVE + marker, step)
    runner(
        destination,
        ["--until-tick", str(cut["raw_tick"] + 1), "--load-game"],
        copy,
        600,
    )

    updated = save_digest(copy)
    if save_digest(original) != digest or updated == digest:
        raise ValueError("expected only the private save to change")
    output = destination / OUTPUT
    if rows((output / "route.jsonl").read_bytes()) != events[: index + 1]:
        raise ValueError("recorded events differ through the cut")
    if (output / "decision.txt").read_bytes() != decisions[:end]:
        raise ValueError("recorded decisions differ through the cut")
    meta = dict(
        parent=parent.name,
        after_step=step,
        raw_tick=cut["raw_tick"],
        start_sha=digest,
        checkpoint=updated,
        identical_ticks=decisions[:end].count(b"\n"),
    )
    (destination / "checkpoint.json").write_text(json.dumps(meta, indent=2) + "\n")
    return meta


def moves(directory: Path) -> list:
    text = (directory / MOD / "route.lua").read_text()
    return json.loads(text.split("[=[", 1)[1].rsplit("]=]", 1)[0])["moves"]


def prepare_resume(checkpoint: Path, branch: Path, step: int) -> str:
    """Prepare an isolated profile containing a fresh driver and proposed route."""
    require_prefix(moves(checkpoint), moves(branch), step)
    last = rows((checkpoint / OUTPUT / "route.jsonl").read_bytes())[-1]
    if last["event"] != "done" or last["step"] != step:
        raise ValueError("checkpoint is not at the requested action boundary")
    digest = copy_save(checkpoint / "start.zip", branch / "start.zip")
    marker = "  local p=game.get_player(1)\n"
    insert_hook(branch / MOD / "control.lua", marker, marker + RESTORE, step)
    return digest
