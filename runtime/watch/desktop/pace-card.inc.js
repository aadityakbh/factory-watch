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
// The controller can report the same reason while walking at the deadline
// or after an individual action stalls. Use only the newest terminal receipt.
function stopLabel(r) {
  if (r.reason === "wall limit") return "Wall time limit";
  if (r.reason === "command time limit") return "Controller limit";
  if (r.reason === "no new decision log") return "Log stalled";
  if (r.reason === "engine failed") return "Engine failure";
  if (r.infrastructure) return "System stop";
  const receipt = r.logs?.[0];
  if (receipt?.event === "cut" && r.target > 0 && receipt.tick === r.target * 3600)
    return "Game time limit";
  if (receipt?.event === "blocked") return "Action blocked";
  if (receipt?.event === "failed") return "Action failed";
  return "Stopped";
}

function collaboration(r) {
  const q = r.coordination;
  if (!Number.isSafeInteger(q?.accepted) || q.accepted < 0) return null;
  const field = (v) => typeof v === "string" ? v.trim().slice(0, 60) : "";
  const label = amount(q.accepted) + " accepted";
  const source = field(q.source), phase = field(q.phase);
  const detail = [label, source && "Source " + source, phase && "Phase " + phase];
  const badge = phase === "scouting" ? "Scout" :
    phase === "listening" ? "Listening" :
    phase === "rejected" ? "Relay rejected" : label;
  return { label: badge, detail: detail.filter(Boolean).join(" · ") };
}

function runStatus(r, review) {
  if (stale) return "Last reading";
  if (review) return "Replay";
  if (r.type === "Guest") return "Reference";
  if (r.infrastructure || r.state === "cut") return stopLabel(r);
  const resumed = r.startTick > 751;
  const knownStart = resumed || r.startTick === 751;
  if (r.state === "running") {
    if (!knownStart) return "Live";
    return resumed ? "Live · resumed" : "Live · from start";
  }
  if (r.verifiedFromStart) return "Verified from start";
  if (!knownStart) return "Finished";
  return resumed ? "Finished · resumed" : "Finished · from start";
}

// One short explanation on the card. The log retains the complete receipt.
function activity(r) {
  if (stale) return "Feed paused";
  if (r.type === "Guest") return "Recorded inputs";
  if (r.infrastructure) return "Unscored · system stop";
  if (r.state === "cut") {
    if (stopLabel(r) === "Game time limit") return "Unfinished at " + r.target + " min";
    const [reason, item, qty] = String(r.reason || "").split(":");
    if (reason === "short" && item)
      return (
        compact(item).replace(/^./, (x) => x.toUpperCase()) + " short" + (qty ? " · " + qty : "")
      );
    if (reason === "approach") {
      const goal = scienceLabel(r.move).split(" at (")[0].replace(/^Walking to /i, "");
      return goal && goal.length <= 22 ? "Stopped · " + goal : "Stopped while walking";
    }
    if (reason === "missing_item" && item) return "Missing " + compact(item);
    return why(r);
  }
  if (r.state === "running" && r.phase === "idle") return "Now · Observing production";
  const done = r.phase === "done" || r.state === "passed";
  const move = done ? r.logs?.find((item) => item.event === "done")?.move : r.move;
  if (move) {
    const step = scienceLabel(move)
      .replace(/ at \(-?[\d.]+, -?[\d.]+\)$/, "")
      .replace(/^Queue research on /i, "Research ")
      .replace(/^Walking to /i, "Go to ");
    if (step && step.length <= 31) return (done ? "Last · " : "Now · ") + step;
  }
  const purple = r.stats?.PurpleMade ?? r.stats?.Purple;
  if (Number.isSafeInteger(purple) && purple > 0) return amount(purple) + " purple made";
  const description = statusLine(r);
  const marker = description.indexOf(" research · ");
  return marker < 0 ? description : "Research · " + description.slice(0, marker);
}

function paceCard(c, r, a, t, e) {
  if (!c.ours) makeScore(c);
  const review = !!c.rate;
  const mode = stale ? "stale" : review ? "replay" : r.state;
  const shared = stale || review || r.type === "Guest" ? null : collaboration(r);
  const status = runStatus(r, review) + (shared ? " · " + shared.label : "");
  const match = stale || r.type === "Guest" || r.infrastructure ? null : e;
  if (c.captionRow !== r || c.captionSplit !== e || c.captionStatus !== status) {
    c.captionSplit = e;
    c.captionStatus = status;
    c.activity = activity(r);
    c.meter.title =
      r.state === "cut"
        ? [why(r), scienceLabel(r.move)].filter(Boolean).join(" · ")
        : [scienceLabel(r.move), statusLine(r)].filter(Boolean).join(" · ");
    const owner = raceOwner(r);
    const labelName = r.name.replace(/[-_]/g, " ");
    const runName = labelName.charAt(0).toUpperCase() + labelName.slice(1);
    label(c.name, runName);
    label(c.state, owner);
    c.state.title = [owner, r.name, shared?.detail, statusLine(r), e ? subtitle(e) + " · " + gap(e) : ""]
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
  const g = paceScore(match);
  if (!g) {
    if (stale) return clearScore(c, "Feed paused");
    if (r.type === "Guest") return clearScore(c, "Human replay");
    if (r.infrastructure) return clearScore(c, "System stop");
    if (r.state === "cut" && !review) return clearScore(c, "Stopped before a timed milestone");
    return clearScore(c, review || r.state === "running" ? "Waiting for a timed milestone" : "No timed milestone");
  }
  const last = r.state === "cut" && !review;
  c.node.dataset.pace = last ? "unknown" : g.tone;
  label(c.match, "Split · " + g.label);
  label(c.direction, g.text);
  label(c.ours.value, timing(match, "us"));
  label(c.zaspar.value, timing(match, "ref"));
  c.ours.ink.style.width = 100 * g.ourWidth + "%";
  c.zaspar.ink.style.width = 100 * g.refWidth + "%";
  c.op.hidden = false;
  const title = (last ? "Stopped early. " : "") + "Split · " + g.label + " · " + clocks(match) +
    " · " + g.text + ". " + hint(match) + " Shorter bars are faster. The percentage uses Zaspar’s time for this action.";
  c.op.title = title;
  c.op.parentNode.title = title;
  c.op.parentNode.setAttribute("aria-label", title + " Open run details.");
}
function explainPace(box, r, tick) {
  const mark = split(r, tick);
  const g = r.infrastructure || r.type === "Guest" ? null : paceScore(mark),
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
  const shared = r.type === "Guest" ? null : collaboration(r);
  if (shared) el(p, "p", "muted", "Coordination · " + shared.detail);
  if (team?.helpers?.length)
    el(p, "p", "muted", "Strategy contributors · " + team.helpers.join(", "));
  el(
    p,
    "p",
    "",
    statusLine(r) + " · " + proof(r) + (r.target ? " · Test ends at " + clock(r.target * 60) : ""),
  );
  if (g) {
    el(p, "h3", "", "Split · " + g.label + " · " + g.text);
    el(p, "b", "", clocks(mark) + " · game time from the start");
    el(p, "p", "muted", hint(mark) +
      " Shorter bars mean less time. The percentage is the time difference divided by Zaspar’s time for this action.");
    if (mark.us <= r.startTick) {
      el(p, "p", "muted", "This milestone comes from the shared route before this saved game.");
    }
  } else {
    el(p, "p", "muted", "No comparable timed action at this point.");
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
