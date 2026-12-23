"""Count observed JeHor processes in the short follow-up sample, offline."""

from collections import Counter
from datetime import datetime

if __package__:
    from .measure import rows
else:
    from measure import rows


def read_frames():
    starts = {}
    for row in rows("active_starts.csv"):
        trial = row["trial"]
        if trial in starts:
            raise ValueError("Duplicate trial start")
        starts[trial] = datetime.fromisoformat(row["started"])

    frames, seen = [], set()
    for row in rows("active.csv"):
        at = datetime.fromisoformat(row["observed"])
        workers = {}
        for item in row["engines_mib"].split():
            trial, mib = item.split("=")
            if trial not in starts or starts[trial] > at or trial in workers:
                raise ValueError("Missing, future or repeated trial")
            workers[trial] = float(mib)
        seen.update(workers)
        frames.append((at, float(row["swap_out_mib"]), workers))
    if seen != set(starts):
        raise ValueError("Unobserved trial in start table")
    return starts, frames


def durations(frames):
    """Hold each count until the next reading. The last sample gets no extra time."""
    seconds = Counter()
    for (start, old, live), (stop, new, _) in zip(frames, frames[1:]):
        elapsed = (stop - start).total_seconds()
        if elapsed <= 0 or new < old:
            raise ValueError("Reversed clock or swap counter")
        if elapsed <= 1.5:
            seconds[len(live)] += elapsed
    return seconds


def main():
    starts, frames = read_frames()
    seconds = durations(frames)
    total = sum(seconds.values())
    high = sum(t for n, t in seconds.items() if n >= 3)
    first, last = frames[0][0], frames[-1][0]
    print(first.isoformat(), "to", last.isoformat())
    print(
        f"{len(frames)} samples, {len(starts)} matched trials, {len(frames[0][2])} active at start"
    )
    print(f"Total span {(last - first).total_seconds():.6f}s, observed {total:.6f}s")
    for n, value in sorted(seconds.items()):
        print(f"Exactly {n} games for {value:.3f}s")
    print(f"At least 3 games for {high:.3f}s ({high / total:.2%})")
    peak = max(sum(live.values()) for _, _, live in frames)
    print(f"Peak matched physical footprint {peak:.1f} MiB")
    print(f"System swap writes {frames[-1][1] - frames[0][1]:.2f} MiB")


if __name__ == "__main__":
    main()
