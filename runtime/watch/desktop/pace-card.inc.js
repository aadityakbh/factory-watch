const gradeTitle = [
  "Ungraded",
  "−3 Major loss",
  "−2 Loss",
  "−1 Small loss",
  "+1 Gain",
  "+2 Strong gain",
  "+3 Best grade",
];
function makeScore(c) {
  const row = c.op.parentNode;
  c.node.classList.add("paced");
  row.classList.add("reflection", "paceScore");
  c.sub.replaceChildren();
  c.sub.className = "matchLabel";
  c.match = el(c.sub, "span", "matchName");
  c.direction = el(c.sub, "span", "distance");
  c.op.replaceChildren();
  c.op.classList.add("countBars");
  function series(name, key) {
    const line = el(c.op, "span", "countRow " + key);
    el(line, "span", "seriesName", name);
    const gauge = el(line, "span", "gauge");
    gauge.setAttribute("aria-hidden", "true");
    const ink = el(gauge, "span", "ink");
    const value = el(line, "span", "readout");
    return { ink, value };
  }
  c.ours = series("Ours", "ours");
  c.zaspar = series("Zaspar", "zaspar");
  c.node.querySelector(".engFoot button:last-of-type").title = "Run details, grades and decisions";
}

function clearScore(c, reason) {
  c.node.dataset.pace = "unknown";
  label(c.match, reason);
  label(c.direction, "");
  c.op.hidden = true;
  c.op.title = c.op.parentNode.title = reason;
  c.op.parentNode.setAttribute("aria-label", reason + ". Open run details.");
}
function runStatus(r, review) {
  if (stale) return "Last reading";
  if (review) return "Replay";
  if (r.type === "Guest") return "Reference";
  if (r.infrastructure) return "Unscored";
  if (r.state === "running") return "Live";
  if (r.state === "cut") return "Stopped";
  return r.verifiedFromStart ? "Verified start" : "Finished";
}

// One short explanation on the card. The log retains the complete receipt.
function activity(r) {
  if (stale) return "Feed paused";
  if (r.type === "Guest") return "Recorded inputs";
  if (r.infrastructure) return "Engine interrupted";
  if (r.state === "cut") {
    const [reason, item, qty] = String(r.reason || "").split(":");
    if (reason === "short" && item)
      return (
        compact(item).replace(/^./, (x) => x.toUpperCase()) + " short" + (qty ? " · " + qty : "")
      );
    if (reason === "approach") return "Stopped on approach";
    return why(r);
  }
  const purple = r.stats?.PurpleMade ?? r.stats?.Purple;
  if (Number.isSafeInteger(purple) && purple > 0) return amount(purple) + " purple made";
  if (r.state === "running" && r.move && !["done", "idle"].includes(r.phase)) {
    const step = scienceLabel(r.move).replace(/ at \(-?\d+, -?\d+\)$/, "");
    if (step.length <= 28) return step;
  }
  const description = statusLine(r);
  const marker = description.indexOf(" research · ");
  return marker < 0 ? description : "Research · " + description.slice(0, marker);
}

function paceCard(c, r, a, t, e) {
  if (!c.ours) makeScore(c);
  const review = !!c.rate;
  const mode = stale ? "stale" : review ? "replay" : r.state;
  const status = runStatus(r, review);
  const match = stale || r.type === "Guest" || r.infrastructure ? null : a;
  if (c.captionRow !== r || c.captionSplit !== e || c.captionStatus !== status) {
    c.captionSplit = e;
    c.captionStatus = status;
    c.activity = activity(r);
    c.meter.title =
      r.state === "cut"
        ? why(r)
        : [scienceLabel(r.move), statusLine(r)].filter(Boolean).join(" · ");
    const owner = raceOwner(r);
    const labelName = r.name.replace(/-start$/, "").replace(/[-_]/g, " ");
    const runName = labelName.charAt(0).toUpperCase() + labelName.slice(1);
    label(c.name, runName);
    label(c.state, owner);
    c.state.title = [owner, r.name, statusLine(r), e ? subtitle(e) + " · " + gap(e) : ""]
      .filter(Boolean)
      .join(" · ");
  }
  label(c.endBadge, status);
  label(c.meter, review ? "Replay · " + c.rate + "×" : c.activity);
  if (c.node.dataset.mode !== mode) c.node.dataset.mode = mode;
  chapter(c, r, a, t);
  if (c.lastScoreSample === match && c.lastScoreStatus === status && c.lastScoreId === c.d.id)
    return;
  c.lastScoreSample = match;
  c.lastScoreStatus = status;
  c.lastScoreId = c.d.id;
  const g = deficit(match);
  if (!g) {
    if (stale) return clearScore(c, "Feed paused");
    if (r.type === "Guest") return clearScore(c, "Human replay");
    if (r.infrastructure) return clearScore(c, "System stop");
    if (r.state === "cut" && !review) return clearScore(c, "Stopped early");
    if (!a && t > 426719) return clearScore(c, "Past Zaspar’s finish");
    return clearScore(c, a ? "No matching count" : "Awaiting sample");
  }

  // A stopped trial still has a historical measurement. Only an active or
  // completed trial gets a colored bar. Never assign a zero to a missing sample.
  const last = r.state === "cut" && !review;
  c.node.dataset.pace = last ? "unknown" : g.tone;
  label(c.match, metricNames[g.k] + " · " + match.minute + " min");
  label(c.direction, g.text);
  label(c.ours.value, amount(g.us));
  label(c.zaspar.value, amount(g.ref));
  c.ours.ink.style.width = 100 * g.ourWidth + "%";
  c.zaspar.ink.style.width = 100 * g.refWidth + "%";
  c.op.hidden = false;
  const title =
    (last ? "Stopped early. " : "") + g.detail + " · " + g.text + ". " + trend(r, match);
  c.op.title = title;
  c.op.parentNode.title = title;
  c.op.parentNode.setAttribute("aria-label", title + " Open run details.");
}
function explainPace(box, r) {
  const g = r.infrastructure || r.type === "Guest" ? null : deficit(sampleAt(r)),
    a = r.grades,
    o = r.outlook;
  const p = el(box, "section", "reviewPanel paceReport");
  const owner = raceOwner(r),
    team = snapshot.staff?.assignments?.[r.name];
  el(
    p,
    "b",
    "",
    owner +
      " · " +
      r.name +
      " · " +
      (r.type === "Guest" ? "Recorded input replay" : "1 automated player"),
  );
  if (team?.helpers?.length)
    el(p, "p", "muted", "Strategy contributors · " + team.helpers.join(", "));
  el(
    p,
    "p",
    "",
    statusLine(r) + " · " + proof(r) + (r.target ? " · Test ends at " + clock(r.target * 60) : ""),
  );
  if (g) {
    el(p, "b", "", g.detail + " · " + g.text);
    el(
      p,
      "p",
      "muted",
      "Ahead or behind refers to our count at the same game minute as Zaspar. Iron measures plates made. Green and blue measure science packs our labs used. The gap cannot predict launch time. Gray shows the last reading before a stop.",
    );
  } else if (r.infrastructure || r.type === "Guest") {
    el(p, "p", "muted", "Excluded from the practice comparison with Zaspar.");
  } else {
    el(
      p,
      "p",
      "muted",
      "No matching count for Zaspar’s game minute. The comparison is unavailable.",
    );
  }
  if (o && Number.isFinite(o.donePct)) {
    el(p, "h4", "", launchModel(r) + " · " + o.donePct.toFixed(1) + "% of required research");
    const more =
      Number.isFinite(o.minLabs) && o.minLabs > 0
        ? amount(o.minLabs) +
          " continuously active base labs needed to finish research by Zaspar’s victory, even before assembly."
        : "";
    el(
      p,
      "p",
      "",
      o.basis +
        ". " +
        (Number.isFinite(o.effectiveLabs)
          ? o.effectiveLabs.toFixed(1) + " base labs’ worth of progress. "
          : "") +
        more,
    );
    if (Number.isFinite(o.siloTick)) {
      el(
        p,
        "p",
        "",
        "At this pace, silo research would finish around " +
          inGame(o.siloTick) +
          " game time. Add five minutes to assemble 100 parts at base speed and about 19 seconds from launch to victory.",
      );
      el(
        p,
        "small",
        "",
        "Scenario only. Assumes the same average research pace, no bottlenecks, and the silo and all materials ready immediately. It ignores missing production lines and setup time. The actual practice plan can end much sooner without a launch.",
      );
    } else
      el(
        p,
        "small",
        "",
        "Launch time is unavailable until the factory sustains measurable research.",
      );
  }
  if (a?.total) {
    el(
      p,
      "h4",
      "",
      "Move grades · " + amount(a.evaluated) + " of " + amount(a.total) + " assessed",
    );
    const wrap = el(p, "div", "gradeTable");
    for (const [i, n] of a.counts.entries()) {
      const cell = el(wrap, "span", "");
      cell.dataset.tone = i >= 4 ? "good" : i ? "behind" : "neutral";
      el(cell, "b", "", amount(n));
      el(cell, "small", "", gradeTitle[i]);
    }
    el(
      p,
      "p",
      "muted",
      "Only moves settled after this save count. A long detour may cost a grade. An efficient bulk transfer can earn +1. The strongest grades require downstream evidence. Ungraded moves lack enough evidence.",
    );
    const details = el(p, "details");
    const recent = a.recent || [];
    el(details, "summary", "", "View " + recent.length + " recent moves and reasons");
    for (const e of recent) {
      const entry = el(details, "div", "receiptEntry");
      el(entry, "b", "", inGame(e.tick) + " · #" + amount(e.step + 1) + " " + scienceLabel(e.move));
      el(entry, "p", "", gradeTitle[e.level] + " · " + e.reason);
      if (e.evidence) el(entry, "small", "", e.evidence);
    }
  }
  const obs = r.stats || {},
    lv = r.labSnapshot;
  el(
    p,
    "p",
    "muted",
    [
      lv ? lv.working + "/" + lv.total + " labs working" : "",
      Number.isFinite(obs.Drills) && obs.Installed
        ? obs.Drills + "/" + obs.Installed + " drills mining"
        : "",
      Number.isFinite(obs.Steel) ? amount(obs.Steel) + " steel" : "",
      Number.isFinite(obs.Blue) ? amount(obs.Blue) + " blue made" : "",
    ]
      .filter(Boolean)
      .join("  ·  "),
  );
}
