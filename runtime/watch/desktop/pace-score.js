// Counts at the same game minute. Zaspar sets the measure, even if the
// practice run has not reported that measure yet.
function paceScore(sample) {
  if (!Number.isFinite(sample?.minute) || sample.minute < 0) return null;
  const k = ["blueUsed", "greenUsed", "iron"].find(
    (key) => Number.isSafeInteger(sample.zaspar?.[key]) && sample.zaspar[key] > 0,
  );
  if (!k) return null;
  const us = sample.us?.[k],
    ref = sample.zaspar[k];
  if (!Number.isSafeInteger(us) || us < 0) return null;
  const percent = (100 * us) / ref;
  // Keep rounding from making a near miss look like a matched target.
  const rounded = +percent.toFixed(1);
  const text =
    rounded === 0 && us
      ? "<0.1%"
      : rounded === 100 && us !== ref
        ? us < ref
          ? "<100%"
          : ">100%"
        : rounded + "%";
  const tone = us >= ref ? "good" : percent >= 85 ? "close" : percent >= 50 ? "behind" : "low";
  return { k, us, ref, percent, text, tone };
}
