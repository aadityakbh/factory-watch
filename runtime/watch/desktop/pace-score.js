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
