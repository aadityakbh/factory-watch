"""Read-only research projection for one-engineer Factorio 2.1.28 practices.

A lab-second is one unboosted laboratory running for one game second. Only
work required by the rocket silo counts. Completed orders do not by themselves
prove the technology finished. An active successor in the controller's FIFO
queue, a known prerequisite or an explicit game flag provides that evidence.

The observer uses absolute map ticks (60 Hz), not host time, plan duration,
or time since a checkpoint. It never infers a launch from a passed test.
"""
import hashlib
import json
import math
import stat
from functools import lru_cache
from pathlib import Path

HZ = 60
RECORD = 426719
WINDOW = 600 * HZ
MIN_WINDOW = 180 * HZ
DATA = Path(__file__).resolve().parents[1] / 'recipes'
TECH = json.loads((DATA / 'technology.json').read_bytes())


@lru_cache(maxsize=128)
def _needs(name):
    if name not in TECH:
        return frozenset()
    return frozenset({name}).union(*(_needs(k) for k in TECH[name]['prerequisites']))


COST = {name: TECH[name].get('count', 0) * TECH[name].get('time', 0)
        for name in _needs('rocket-silo')}
TOTAL = sum(COST.values())
# Installed base prototypes. 100 parts at 3 s per craft in a speed-1 silo.
# Four speed module 3s add 0.5 each. Beacons change this conditional floor.
BASE_PARTS = 100 * json.loads((DATA / 'recipes.json').read_bytes())['rocket-part']['time']
FAST_PARTS = BASE_PARTS / (1 + 4 * .5)
GATES = {'engine': 'engine', 'greenTech': 'logistic-science-pack',
         'gathering': 'oil-gathering', 'processing': 'oil-processing',
         'plastics': 'plastics', 'sulfurTech': 'sulfur-processing',
         'advanced': 'advanced-circuit', 'blueTech': 'chemical-science-pack',
         'advancedOil': 'advanced-oil-processing', 'silo': 'rocket-silo'}
LIMITS = ('Research only, assuming the same pace and continued supply. '
          'Parts alone need at least 100 s with four speed 3 modules, no beacons '
          'and all inputs ready. Construction, shortages and launch time are unknown.')


def _stamp(path):
    try:
        st = path.lstat()
        if stat.S_ISREG(st.st_mode) and path.resolve(strict=True) == path:
            return st.st_ino, st.st_size, st.st_mtime_ns
    except (OSError, RuntimeError):
        pass
    return None


def _object(raw):
    try:
        obj = json.loads(raw)
        if type(obj) is dict:
            return obj
    except (ValueError, RecursionError):
        pass
    return {}


def _tick(t):
    return type(t) is int and 0 < t < 2**53


def _orders(path, stamp):
    """Return only the research queue. Long launch plans must match their seal."""
    if not stamp or not 0 < stamp[1] <= 64 * 1024 * 1024:
        return ()
    if stamp[1] <= 8 * 1024 * 1024:
        return _small_orders(path, stamp)
    meta = path.with_name('metadata.json')
    seal = _stamp(meta)
    if path.name != 'plan.jsonl' or not seal or not 0 < seal[1] <= 16384:
        return ()
    try:
        return _long_orders(path, stamp, meta, seal)
    except (OSError, ValueError, RuntimeError):
        return ()


@lru_cache(maxsize=16)
def _long_orders(path, stamp, meta, seal):
    """One bounded pass. Don't materialize the full plan or trust a partial queue."""
    with meta.open('rb') as stream:
        info = _object(stream.read(seal[1] + 1))
    last = info.get('last')
    expected = info.get('route_source')
    if type(last) is not int or last < 0 or not isinstance(expected, str) or len(expected) != 64:
        return ()
    orders, consumed, step = [], 0, 0
    h = hashlib.sha256()
    with path.open('rb') as stream:
        while consumed < stamp[1]:
            line = stream.readline(65537)
            consumed += len(line)
            if consumed > stamp[1] or len(line) > 65536 or not line.endswith(b'\n') or step > last:
                return ()
            h.update(line)
            if b'research"' in line or step == last:
                obj = _object(line)
                if type(obj.get('step')) is not int or obj['step'] != step:
                    return ()
                op = obj.get('action')
                if op in ('research', 'cancel-research'):
                    req = obj.get('request')
                    name = req.get('technology') if isinstance(req, dict) else None
                    if not isinstance(name, str) or not name or len(orders) >= 256:
                        return ()
                    orders.append((step, op, name))
            step += 1
    if (step != last + 1 or h.hexdigest() != expected or
            _stamp(path) != stamp or _stamp(meta) != seal):
        return ()
    return tuple(orders)


@lru_cache(maxsize=32)
def _small_orders(path, stamp):
    """Keep the original policy for small practice plans without metadata."""
    result = []
    with path.open('rb') as source:
        for line in source.read(stamp[1]).splitlines():
            if b'research"' not in line:
                continue
            obj = _object(line)
            op, step, request = obj.get('action'), obj.get('step'), obj.get('request')
            if (op in ('research', 'cancel-research') and type(step) is int and
                    isinstance(request, dict) and isinstance(request.get('technology'), str)):
                result.append((step, op, request['technology']))
                if len(result) > 256:
                    return ()
    return tuple(result)


@lru_cache(maxsize=64)
def _samples(path, stamp):
    if not stamp:
        return {}
    with path.open('rb') as source:
        start = max(0, stamp[1] - 65536)
        source.seek(start)
        data = source.read(stamp[1] - start)
    # Drop a partial first line, and ignore unfinished writes at the end.
    if start:
        data = data.partition(b'\n')[2]
    records = {}
    for line in data.splitlines()[-128:]:
        obj = _object(line)
        if _tick(obj.get('tick')):
            records[obj['tick']] = obj
    return records


def _files(folder):
    out = folder / 'profile/script-output'
    return tuple((p, _stamp(p)) for p in (out / 'supply.jsonl', out / 'gates.jsonl'))


def _series(files, through):
    supply, gates = (_samples(*pair) for pair in files)
    return {t: (row, gates.get(t, {})) for t, row in supply.items() if t <= through}


def _credit(supply, flags, orders):
    active, fraction = supply.get('research'), supply.get('progress')
    if not isinstance(active, str) or not active:
        return None
    if active != '-' and not (type(fraction) in (int, float) and 0 <= fraction <= 1):
        return None
    complete = set()
    for key, name in GATES.items():
        if flags.get(key) is True:
            complete.update(_needs(name))
    if supply.get('steel') is True:
        complete.update(_needs('steel-processing'))
    if active != '-':
        complete.update(_needs(active) - {active})
        # supply.step is the index of the NEXT action. Exclude unexecuted
        # orders, including queued research beyond this active technology.
        step = supply.get('step')
        queue = []
        if type(step) is int:
            for index, operation, name in orders:
                if index >= step:
                    break
                if operation == 'cancel-research':
                    if name in queue:
                        queue.remove(name)
                elif name not in queue:
                    queue.append(name)
        if active in queue:
            for earlier in queue[:queue.index(active)]:
                complete.update(_needs(earlier))
        if active in complete:
            return None  # conflicting snapshots
    partial = COST.get(active, 0) * fraction if active != '-' else 0
    return sum(COST.get(k, 0) for k in complete) + partial


def _timeline(series, orders):
    """Keep earlier FIFO proof when a later gate confirms the last active tech."""
    credited = {}
    previous = 0
    witnessed = None
    for tick in sorted(series):
        supply, flags = series[tick]
        amount = _credit(supply, flags, orders)
        if amount is None:
            continue
        active = supply['research']
        if active != '-':
            witnessed = (active, amount, supply['progress'])
        elif witnessed:
            name, partial, fraction = witnessed
            # An empty queue alone proves nothing. The completion flag must
            # name the technology actually observed in progress earlier.
            if ((name == 'steel-processing' and supply.get('steel') is True) or
                    any(v == name and flags.get(k) is True for k, v in GATES.items())):
                amount = max(amount, partial + (1 - fraction) * COST.get(name, 0))
                witnessed = None
        previous = max(previous, amount)
        credited[tick] = previous
    return credited


def _empty(reason):
    return dict(sampleTick=None, recordTick=RECORD, remainingLabSeconds=None,
                donePct=None, effectiveLabs=None, windowSeconds=None,
                siloTick=None, siloGapSeconds=None, minLabs=None,
                partsFloorSeconds=FAST_PARTS, partsBaseSeconds=BASE_PARTS,
                basis=reason, caveat=LIMITS)


@lru_cache(maxsize=48)
def _estimate(sample, files, plan, meta):
    series = _series(files, sample)
    # For a short restored segment, only read ancestors linked by validated
    # checkpoint hash, step and tick. Never extrapolate from another branch.
    if min(series) > sample - WINDOW and meta:
        from milestone import path_to_start
        for ancestor in path_to_start(plan[0].parent):
            earlier = _series(_files(ancestor), min(series) - 1)
            series.update(earlier)
            if min(series) <= sample - WINDOW:
                break
    orders = _orders(*plan)
    credited = _timeline(series, orders)
    if sample not in credited:
        return _empty('No valid research sample')
    answer = _empty('Waiting for three game minutes of research data')
    remaining = TOTAL - credited[sample]
    answer.update(sampleTick=sample, remainingLabSeconds=round(remaining, 2),
                  donePct=round(100 * credited[sample] / TOTAL, 2))
    if remaining > 0:
        answer['donePct'] = min(99.99, answer['donePct'])
    if remaining <= 0:
        answer.update(basis='Silo research complete. Launch unconfirmed.', minLabs=0)
        return answer
    if sample < RECORD:
        answer['minLabs'] = math.ceil(remaining * HZ / (RECORD - sample))
    times = [t for t in credited if sample - WINDOW <= t <= sample]
    elapsed = (sample - times[0]) / HZ
    if elapsed < MIN_WINDOW / HZ:
        return answer
    rate = (credited[sample] - credited[times[0]]) / elapsed
    answer.update(windowSeconds=elapsed, effectiveLabs=round(rate, 2))
    anchor = max(t for t in times if sample - t >= MIN_WINDOW)
    if rate < .005 or credited[sample] - credited[anchor] < .01:
        answer['basis'] = 'No recent progress on required research'
        return answer
    if series[sample][0]['research'] == '-':
        answer['basis'] = 'Research queue idle'
        return answer
    projected = sample + math.ceil(remaining * HZ / rate)
    answer.update(siloTick=projected, siloGapSeconds=round((projected - RECORD) / HZ, 1),
                  basis=f'Required research over {elapsed / 60:g} game minutes')
    return answer


def outlook(folder, row):
    """Return a JSON-safe estimate. Positive siloGapSeconds means later.

    donePct refers to required research only. minLabs is the least number of
    continuously working equivalent base labs needed by the reference tick,
    without reserving time to build anything. Missing evidence yields null.
    """
    if not folder or not isinstance(row, dict) or row.get('type') == 'Guest':
        return _empty('No practice telemetry')
    if row.get('infrastructure'):
        return _empty('Test interrupted')
    tick = row.get('tick', row.get('sample'))
    if not _tick(tick):
        return _empty('Waiting for a game clock')
    try:
        folder = Path(folder).absolute()
        files = _files(folder)
        sample = max((t for t in _samples(*files[0]) if t <= tick), default=None)
        if not sample or tick - sample > 3600:
            return _empty('Waiting for current research data')
        plan = folder / 'plan.jsonl'
        return dict(_estimate(sample, files, (plan, _stamp(plan)), _stamp(folder / 'metadata.json')))
    except (ValueError, OSError, RuntimeError, ImportError, OverflowError):
        return _empty('Research data unavailable')
