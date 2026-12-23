// Compare cumulative counts at the same game minute. The reference picks
// the measure even when the practice run has not reported that count yet.
function paceScore(sample) {
  if (!Number.isFinite(sample?.minute) || sample.minute < 0) return null;
  const k = ["blueUsed", "greenUsed", "iron"].find(
    (key) => Number.isSafeInteger(sample.zaspar?.[key]) && sample.zaspar[key] > 0,
  );
  if (!k) return null;
  const us = sample.us?.[k],
    ref = sample.zaspar[k];
  if (!Number.isSafeInteger(us) || us < 0) return null;
  const diff = us - ref;
  const n = Math.abs(diff);
  const unit = k === "iron" ? "plate" : "pack";
  const text = diff === 0
    ? "Even"
    : n.toLocaleString("en-US") + " " + unit + (n === 1 ? "" : "s") +
      (diff > 0 ? " ahead" : " behind");
  const ratio = us / ref;
  const tone = ratio >= 1 ? "good" : ratio >= 0.85 ? "close" : ratio >= 0.5 ? "behind" : "low";
  const maximum = Math.max(us, ref);
  return { k, us, ref, diff, text, tone, ourWidth: us / maximum, refWidth: ref / maximum };
}
