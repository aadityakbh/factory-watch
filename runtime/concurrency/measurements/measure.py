"""Recompute the recorded measurements from the three anonymous CSVs. Python 3.10+."""

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
START = datetime.fromisoformat("2026-12-23T14:14:00-05:00")
SECOND = 1_000_000  # integer microseconds
HALF = 480 * SECOND
MAX_GAP = 1.5 * SECOND
SAVE_TICK = 39629


def rows(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        yield from csv.DictReader(stream)


def timestamp(offset):
    return (START + timedelta(microseconds=offset)).isoformat(timespec="milliseconds")


@dataclass(frozen=True)
class Trial:
    engine: str
    start: int
    end: int
    outcome: str
    target: int
    selected: bool
    game_seconds: float
    action_seconds: float
    reason: str


def trials():
    result = {}
    for r in rows("trials.csv"):
        start = int(r["start_us"])
        end = start + int(r["elapsed_ms"]) * 1000 if r["elapsed_ms"] else 2 * HALF
        target = int(r["target_min"])
        selected = r["common_save"] == "1" and target in (20, 24)
        outcome = r["outcome"]
        engine = r["engine"]
        if engine in result or not 0 <= start < end <= 2 * HALF:
            raise ValueError("Duplicate trial or invalid time bounds")
        if (outcome == "partial") != (not r["elapsed_ms"]):
            raise ValueError("Inconsistent trial duration")
        game = action = 0
        if selected and outcome == "passed":
            tick, last = int(r["endpoint_tick"]), int(r["last_action_tick"])
            if tick != target * 3600 or not SAVE_TICK <= last <= tick:
                raise ValueError("Invalid endpoint or action clock")
            game, action = (tick - SAVE_TICK) / 60, (last - SAVE_TICK) / 60
        result[engine] = Trial(
            engine, start, end, outcome, target, selected, game, action, r["cut_reason"]
        )
    return result


@dataclass(frozen=True)
class Sample:
    time: int
    swap: float
    watch: float
    games: dict[str, float]


def samples():
    windows = ([], [])
    for r in rows("host.csv"):
        entries = [x.split("=") for x in r["engines_mib"].split()]
        games = {engine: float(mib) for engine, mib in entries}
        if len(games) != len(entries):
            raise ValueError("Repeated process in sample")
        windows[int(r["window"]) - 1].append(
            Sample(
                int(r["offset_us"]),
                float(r["swap_out_mib"]),
                float(r["watch_mib"]),
                games,
            )
        )
    return windows


def spans(window, left, right):
    """Assign each half of a short gap to its nearest observation. Clip outside the window."""
    for a, b in zip(window, window[1:]):
        if b.time <= a.time or b.swap < a.swap:
            raise ValueError("Inconsistent host clock or cumulative swap counter")
        if b.time - a.time > MAX_GAP:
            continue
        mid = (a.time + b.time) / 2
        for lo, hi, sample in ((a.time, mid, a), (mid, b.time, b)):
            lo, hi = max(left, lo), min(right, hi)
            if hi > lo:
                yield sample, (hi - lo) / SECOND


def observed_games(sample, jobs):
    return sum(
        jobs[k].start <= sample.time < jobs[k].end for k in sample.games if k in jobs
    )


def host(windows, jobs):
    counts, swap, observed = [Counter(), Counter()], [], []
    jehor, peak = Counter(), Counter()
    for i, window in enumerate(windows):
        lo, hi = i * HALF, (i + 1) * HALF
        left = window[0].time < lo <= window[1].time
        right = window[-2].time < hi <= window[-1].time
        if not (left and right):
            raise ValueError("Missing boundary observations")
        if window[0].swap != window[1].swap or window[-1].swap != window[-2].swap:
            raise ValueError("Ambiguous swap change at boundary")
        if i and window[0].swap != windows[i - 1][-1].swap:
            raise ValueError("Discontinuous swap counter at join")
        swap.append(window[-1].swap - window[0].swap)
        observed.extend(window[1:-1])  # omit the two samples outside the window
        for sample, seconds in spans(window, lo, hi):
            counts[i][len(sample.games)] += seconds
            jehor[observed_games(sample, jobs)] += seconds
        for sample in window[1:-1]:
            n = len(sample.games)
            peak[n] = max(peak[n], sum(sample.games.values()))
    return observed, counts, jehor, peak, swap


def episodes(jobs):
    """Combine overlapping trial intervals. Adjacent intervals do not overlap."""
    batch, end = [], 0
    for job in sorted(jobs, key=lambda j: j.start):
        if batch and job.start >= end:
            yield batch, (end - batch[0].start) / SECOND
            batch = []
        batch.append(job)
        end = max(job.end, end)
    if batch:
        yield batch, (end - batch[0].start) / SECOND


def compare(jobs, observed):
    groups, excluded = defaultdict(list), Counter()
    for batch, wall in episodes(j for j in jobs.values() if j.outcome != "partial"):
        n = sum(j.selected for j in batch)
        if not n:
            continue
        ids = {j.engine for j in batch}
        end = max(j.end for j in batch)
        frames = [s.games for s in observed if batch[0].start <= s.time < end]
        seen = set().union(*frames)
        peak = max(map(len, frames), default=0)
        if n != len(batch) or seen - ids:
            excluded["other workloads"] += n
        elif ids - seen or (peak == 1 and n > 1):
            excluded["unconfirmed overlap"] += n
        else:
            groups[peak].append((batch, wall))
    return groups, excluded


def rate(groups):
    return sum(j.game_seconds for batch, _ in groups for j in batch) / sum(
        t for _, t in groups
    )


def matched(groups, size):
    """Compare all-pass solo and paired 20-minute episodes with a trimmed sensitivity check."""
    clean = [
        (batch, t)
        for batch, t in groups
        if len(batch) == size
        and all(j.target == 20 and j.outcome == "passed" for j in batch)
    ]
    ranked = sorted(clean, key=lambda pair: rate([pair]))
    runtimes = [(j.end - j.start) / SECOND for batch, _ in clean for j in batch]
    return len(clean), rate(clean), rate(ranked[1:-1]), median(runtimes)


def webkit():
    """Each period has seven recorded polls. Preserve order within each browser session."""
    periods = defaultdict(dict)
    for row in rows("webkit.csv"):
        period, poll = divmod(int(row["poll"]) - 1, 10)
        key = row["experiment"], int(row["session"]), period
        if poll in periods[key]:
            raise ValueError("Duplicate WebKit poll")
        periods[key][poll] = row["mode"], float(row["total_mib"])
    results = defaultdict(list)
    for (name, session, _), values in sorted(periods.items()):
        if (
            set(values) != set(range(3, 10))
            or len({v[0] for v in values.values()}) != 1
        ):
            raise ValueError("Incomplete or mixed WebKit period")
        results[name].append(
            (session, values[3][0], median(v[1] for v in values.values()))
        )
    return results


def contrasts(periods):
    visible, hidden = (median(v for _, mode, v in periods if mode == m) for m in "VH")
    return visible, hidden, visible - hidden


def main():
    jobs = trials()
    obs, counts, jehor, peak, swap = host(samples(), jobs)
    groups, excluded = compare(jobs, obs)
    print(timestamp(0), "to", timestamp(2 * HALF))
    print("Seconds without coverage", round(2 * HALF / SECOND - sum(jehor.values()), 2))
    print(
        "Exactly N processes | host seconds by half | JeHor seconds | combined peak MiB"
    )
    for n in sorted(peak):
        print(
            f"{n} | {counts[0][n]:.1f} / {counts[1][n]:.1f} | {jehor[n]:.1f} | {peak[n]:.1f}"
        )
    print("Swap writes (MiB)", *swap)
    for s in obs:
        if observed_games(s, jobs) == max(jehor):
            print("Peak JeHor sample", timestamp(s.time), *sorted(s.games))
    for a, b in zip(obs, obs[1:]):
        if a.swap < b.swap:
            print(
                "Swap increase",
                timestamp(a.time),
                timestamp(b.time),
                len(a.games),
                len(b.games),
                "games",
            )
    print(
        "Median engine and peak native app (MiB)",
        median(m for s in obs for m in s.games.values()),
        max(s.watch for s in obs),
    )
    print("JeHor outcomes", dict(Counter(j.outcome for j in jobs.values())))
    print(
        "Common-save cuts", dict(Counter(j.reason for j in jobs.values() if j.reason))
    )
    print("Excluded trials", dict(excluded))
    print(
        "Peak | episodes | passes at 20 / 24 | cuts | busy s | game s | game s/s | last action s/s"
    )
    for n, parts in sorted(groups.items()):
        done = [j for batch, _ in parts for j in batch]
        passes = Counter(j.target for j in done if j.outcome == "passed")
        wall = sum(t for _, t in parts)
        actions = sum(j.action_seconds for j in done)
        simulated = sum(j.game_seconds for j in done)
        print(
            f"{n} | {len(parts)} | {passes[20]} / {passes[24]} | {len(done) - sum(passes.values())}"
            f" | {wall:.2f} | {simulated:.1f} | {rate(parts):.1f} | {actions / wall:.1f}"
        )
    solo, pair = [matched(groups[n], n) for n in (1, 2)]
    for label, (n, speed, _, duration) in (("Solo", solo), ("Paired", pair)):
        print(
            f"{label} 20 min, {n} episodes, {speed:.1f} game s/s, median runtime {duration:.2f}s"
        )
    print(f"Paired / solo {pair[1] / solo[1]:.2f}x, trimmed {pair[2] / solo[2]:.2f}x")
    browser = webkit()
    for name, periods in browser.items():
        v, h, delta = contrasts(periods)
        print(
            f"WebKit {name} visible {v:.1f}, hidden {h:.1f}, difference {delta:.1f} MiB"
        )
    fresh, toggle = browser["fresh"], browser["toggle"]
    for session in (1, 2):
        periods = [p for p in toggle if p[0] == session]
        order = "".join(p[1] for p in periods)
        print(
            f"Toggle session {order}, visible minus hidden {contrasts(periods)[2]:.1f} MiB"
        )
    print(
        "Fresh pair differences",
        *[round(contrasts(fresh[i : i + 2])[2], 1) for i in range(0, 8, 2)],
    )
    print(
        "Visible to hidden differences",
        *[
            round(a[2] - b[2], 1)
            for a, b in zip(toggle, toggle[1:])
            if a[0] == b[0] and a[1] == "V" and b[1] == "H"
        ],
    )


if __name__ == "__main__":
    main()
