// Times are absolute map ticks. The denominator is always the reference time
// for this exact milestone, never the elapsed time since a checkpoint.
function usableSplit(e) {
  return typeof e?.label === "string" && e.label.trim() !== "" &&
    Number.isSafeInteger(e.us) && e.us > 0 &&
    Number.isSafeInteger(e.ref) && e.ref > 0 && e.ref <= 426719;
}

function latestSplit(row, tick = row.tick) {
  return row.splits?.findLast((e) => usableSplit(e) && e.us <= tick);
}

// Some monitor versions abbreviate large research thresholds.
function splitName(label) {
  return label.replace(/^(Use [\d,]+ (?:green|blue))$/, "$1 packs");
}

function paceScore(e) {
  if (!usableSplit(e)) return null;
  const { us, ref } = e;
  const diff = us - ref;
  const pct = (diff * 100) / ref;
  const seconds = Math.round(Math.abs(diff) / 60);
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  const duration = !mins ? (secs || "<1") + "s" :
    mins + "m" + (secs ? " " + String(secs).padStart(2, "0") + "s" : "");
  const percent = Math.abs(pct) < 0.05 ? "<0.1%" :
    Number(Math.abs(pct).toFixed(1)) + "%";
  const direction = diff < 0 ? "ahead" : "behind";
  // Sampling windows are open on the left and closed on the right.
  const lowUs = e.usFrom ?? (us - (e.window ? 3600 : 7200));
  const lowRef = e.refFrom ?? (ref - (e.window ? 720 : 7200));
  const overlap = e.approx && lowUs < ref && lowRef < us;
  const text = overlap ? "Order unclear" : !diff ? "Even (0%)" :
    (e.approx ? "≈" : "") + duration + " " + direction + " (" + percent + ")";
  const tone = overlap ? "unknown" :
    diff <= 0 ? "good" : pct <= 10 ? "close" : pct <= 25 ? "behind" : "low";
  const max = Math.max(us, ref);
  const label = e.step != null ? "Place " + e.label.toLowerCase() :
    e.label === "Engine units" ? "Make engine units" :
    e.label === "Red circuits" ? "Make red circuits" :
    splitName(e.label).replace(/^First (.+)$/, "Make $1");
  return {
    label, text, tone, us, ref, diff, pct,
    ourWidth: us / max, refWidth: ref / max,
  };
}

// Choose a series independently of which player is ahead. Once the game starts
// consuming a new science color, an unrelated build cannot replace that clock.
function splitFamily(e) {
  const m = /^(Burner drill|Electric drill) #([0-9]+)$/.exec(e.label);
  if (m) return m[1] === "Burner drill" ? 1 : 2;
  const s = /^Use [\d,]+ (green|blue)(?: packs)?$/.exec(e.label);
  return s ? (s[1] === "green" ? 3 : 4) : 0;
}

function paceAnchor(row, tick = row.tick) {
  let choice;
  for (const mark of row.splits || []) {
    if (!usableSplit(mark) || !(mark.us <= tick) || !splitFamily(mark)) continue;
    if (!choice || splitFamily(mark) > splitFamily(choice) ||
        (splitFamily(mark) === splitFamily(choice) && mark.us >= choice.us && mark.ref >= choice.ref))
      choice = mark;
  }
  return choice || latestSplit(row, tick);
}

function intervalChange(row, mark) {
  // Only compare elapsed durations between the same two exact placements.
  if (!mark || mark.approx || !splitFamily(mark)) return null;
  let prev;
  for (const item of row.splits || []) {
    if (!usableSplit(item) || item.approx || item.us >= mark.us || item.ref >= mark.ref ||
        splitFamily(item) !== splitFamily(mark)) continue;
    if (!prev || item.us > prev.us) prev = item;
  }
  if (!prev) return null;
  const us = mark.us - prev.us, ref = mark.ref - prev.ref;
  return {from: prev.label, to: mark.label, us, ref, loss: us - ref};
}

// Compare native simulation ticks to elapsed wall time. The viewer's own
// review speed never changes the game clock or the measured average.
function practicePlayback(r, now) {
  if (!r.continuous || r.name !== "launch-practice") return null;
  const end = r.state === "running" ? now : r.ended;
  const seconds = end - r.started;
  if (!Number.isFinite(end) || !Number.isFinite(r.started) || !(seconds > 0)) return null;
  const ticks = r.tick - (r.startTick ?? 751) + 1;
  const speed = Number.isFinite(ticks) && ticks > 0 ? ticks / (60 * seconds) : 0;
  return {seconds: Math.floor(seconds), speed: speed >= 1 ? Math.round(speed) + "× avg" : ""};
}

// Only consumption counters match across maps. Placement clocks stay with
// their original map replay. Keep open/closed bounds for both sample windows.
function scienceClock(mark, samples) {
  const parts = /^Use ([\d,]+) (blue|green)(?: packs)?$/.exec(mark?.label);
  if (!parts) return mark;
  const n = Number(parts[1].replaceAll(",", ""));
  const key = parts[2] + "Used";
  const time = Object.keys(samples).find(min => samples[min][key] >= n);
  if (!time || !(n > 0)) return mark;
  return {...mark, runner:"JeHor", approx:true, ref:Number(time)*3600,
    refFrom:(Number(time)-2)*3600,
    usFrom:mark.usFrom ?? (mark.us - (mark.window ? 3600 : 7200))};
}
