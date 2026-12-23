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
    const keyLabel = el(line, "span", "seriesName", name);
    const gauge = el(line, "span", "gauge");
    gauge.setAttribute("aria-hidden", "true");
    const ink = el(gauge, "span", "ink");
    const value = el(line, "span", "readout");
    return { ink, value, keyLabel };
  }
  c.ours = series("Ours", "ours");
  c.zaspar = series("Zaspar", "zaspar");
  c.node.querySelector(".engFoot button:last-of-type").title = "Run details, grades and decisions";
}

// The JeHor map reports production every two minutes. Comparing these
// counters with placement times from a different map would invent a split.
const openingMetrics = [
  ["iron", "Iron", "iron plates made"],
  ["gears", "Gears", "gears made"],
  ["redUsed", "Red used", "red science packs used"],
];
function openingSummary(a) {
  const counts = openingMetrics.map(([key, , name]) =>
    name + " " + amount(a.us?.[key]) + " vs " + amount(scaleData[a.minute]?.[key]));
  return "Game minute " + a.minute + " · Ours vs JeHor · " + counts.join(" · ") +
    ". Counts are cumulative. A dash means no reading.";
}
function openingCard(c, a, status) {
  if (c.lastScoreSample === a && c.lastScoreStatus === status &&
      c.lastScoreId === c.d.id && c.node.dataset.pace === "opening") return;
  c.lastScoreSample = a;
  c.lastScoreStatus = status;
  c.lastScoreId = c.d.id;
  const host = c.op.parentNode;
  if (!c.opening) {
    const table = el(host, "span", "openingTable");
    const minute = el(table, "span", "openingMinute");
    for (const [, name] of openingMetrics) el(table, "span", "openingMetric", name);
    const row = name => {
      el(table, "span", "openingRunner", name);
      return openingMetrics.map(() => el(table, "span", "openingValue"));
    };
    c.opening = {minute, ours: row("Ours"), ref: row("JeHor")};
  }
  c.node.dataset.pace = "opening";
  c.op.hidden = true;
  const {minute, ours, ref} = c.opening;
  label(minute, a.minute + " min");
  for (const [i, [key]] of openingMetrics.entries()) {
    const us = a.us?.[key], them = scaleData[a.minute]?.[key];
    label(ours[i], amount(us));
    label(ref[i], amount(them));
    ours[i].dataset.delta = !Number.isFinite(us) || !Number.isFinite(them) || us === them
      ? "neutral" : us > them ? "more" : "less";
  }
  host.title = openingSummary(a);
  host.setAttribute("aria-label", host.title + " Open run details.");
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
    if (r.continuous) return "Live · practice";
    if (!knownStart) return "Live";
    return resumed ? "Live · from save" : "Live · from start";
  }
  if (r.verifiedFromStart) return "Verified from start";
  if (!knownStart) return "Finished";
  return resumed ? "Done · from save" : "Finished · from start";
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
  if (r.state === "passed") {
    const s = r.stats || {};
    if (s.Parts > 0) return amount(s.Parts) + (s.Parts === 1 ? " rocket part" : " rocket parts");
    if (s.RocketFuel > 0) return amount(s.RocketFuel) + " rocket fuel made";
    if (s.Yellow > 0) return amount(s.Yellow) + " yellow used";
    if (s.Purple > 0) return amount(s.Purple) + " purple used";
    if (s.PurpleMade > 0) return amount(s.PurpleMade) + " purple made";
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

// Pack use is cumulative across technologies. Research is the engine's
// fraction of the current technology. Never divide one to estimate the other.
function researchReading(r) {
  const s = r.stats || {};
  if (r.infrastructure || r.type === "Guest" || r.continuous || s.Parts > 0) return null;
  const yellow = Number.isInteger(s.Yellow) && s.Yellow > 0;
  const fuel = Number.isSafeInteger(s.RocketFuel) && s.RocketFuel > 0;
  if (!fuel && !yellow && !(Number.isInteger(s.Purple) && s.Purple > 0)) return null;
  const pack = r.research === "rocket-silo" && Number.isSafeInteger(s.Yellow) && s.Yellow >= 0
    ? amount(s.Yellow) + " yellow used" :
    fuel ? amount(s.RocketFuel) + " rocket fuel" :
    r.research === "rocket-fuel" && Number.isInteger(s.BlueUsed) ? amount(s.BlueUsed) + " blue used" :
    yellow ? amount(s.Yellow) + " yellow used" : amount(s.Purple) + " purple used";
  const progress = r.progress;
  const studying = r.research && r.research !== "-" && Number.isFinite(progress)
    && progress >= 0 && progress <= 1;
  const title = studying ? compact(r.research).replace(/^./, s => s.toUpperCase()) : "Factory activity";
  const detail = r.research === "productivity-module-3" ? " This technology requires 300 research units." : "";
  const lab = r.labSnapshot;
  function ratio(name, n, total) {
    if (!Number.isInteger(n) || !Number.isInteger(total) || n < 0 || total < 1 || n > total)
      return {name, text: "—", fraction: 0};
    return {name, text: n + " / " + total, fraction: n / total};
  }
  const first = studying ? {name: "Research", fraction: progress, text: researchPercent(progress)}
    : ratio("Drills mining", s.Drills, s.Installed);
  const second = ratio("Labs active", lab?.working, lab?.total);
  const explanation = title + " · " + first.name + " " + first.text + "." + detail +
    " " + pack + " across the game. " + second.name + " " + second.text +
    ". Open the log for the last measured comparison.";
  return {title, pack, first, second, explanation};
}

function researchPercent(progress) {
  // Keep the display below 100% while the labs are still finishing a unit.
  return (progress === 1 ? 100 : Math.min(99.9, Math.round(progress * 1000) / 10)) + "%";
}

function researchCard(c, score) {
  c.node.dataset.pace = "research";
  label(c.match, score.title);
  label(c.direction, score.pack);
  for (const [line, reading] of [[c.ours, score.first], [c.zaspar, score.second]]) {
    label(line.keyLabel, reading.name);
    label(line.value, reading.text);
    line.ink.style.width = 100 * reading.fraction + "%";
  }
  c.op.hidden = false;
  c.op.title = c.op.parentNode.title = score.explanation;
  c.op.parentNode.setAttribute("aria-label", score.explanation);
  c.lastScoreId = null;
}

function launchCard(c, r) {
  const total = Number.isSafeInteger(r.lastStep) ? r.lastStep + 1 : 0;
  const done = Math.min(r.completed || 0, total);
  const parts = Number.isSafeInteger(r.parts) ? r.parts : null;
  c.node.dataset.pace = r.launches === 1 ? "good" : "unknown";
  const playback = practicePlayback(r, snapshot.now);
  label(c.match, playback ? clock(playback.seconds) + " real" : "Full game");
  label(c.direction, r.launches === 1 ? "Victory confirmed" :
    r.state === "running" ? playback?.speed || "To launch" : "Stopped");
  label(c.ours.keyLabel, "Moves");
  label(c.zaspar.keyLabel, "Parts");
  label(c.ours.value, total ? amount(done) : "—");
  label(c.zaspar.value, parts == null ? "—" : amount(parts) + " / 100");
  c.ours.ink.style.width = (total ? done / total * 100 : 0) + "%";
  c.zaspar.ink.style.width = (parts == null ? 0 : Math.min(100, parts)) + "%";
  const title = (playback
    ? "Replaying our 84h practice win from the opening with a different ending. Speed compares game time with real elapsed time. "
    : "Continuous practice from the opening. ") + moves(r) +
    ". Moves track planned actions, not predicted time remaining. Parts count physical rocket parts.";
  c.op.hidden = false;
  c.op.title = c.op.parentNode.title = title;
  c.op.parentNode.setAttribute("aria-label", title + " Open run details.");
  c.lastScoreSample = null;
  c.lastScoreId = null;
}

// Keep running games first. An open recording can use a history slot even
// when it scrolls out of the latest results. Follow releases that slot.
function visibleRuns(active, recent, cards) {
  const live = new Map(active.map(r => [trialKey(r), r]));
  const history = new Map(recent.map(r => [trialKey(r), r]));
  const fixed = new Set();
  const rows = [];
  for (const c of cards) {
    const {id, liveRow} = c.d;
    if (live.has(id)) {
      rows.push(live.get(id));
      live.delete(id);
    } else if (liveRow.ended && (c.rate || c.held)) {
      fixed.add(id);
      if (!history.has(id)) history.set(id, liveRow);
    }
  }
  rows.push(...live.values());
  const free = Math.max(0, 6 - rows.length - fixed.size);
  let used = 0;
  for (const [id, row] of history) {
    if (fixed.has(id) || used++ < free) rows.push(row);
  }
  return rows.slice(0, 6);
}

// Each card owns its canvas, playback clock and control handlers. Move those
// together when a live game arrives instead of resetting the old slot.
function alignCards(cards, rows) {
  const next = rows.map(row => cards.find(c => c?.d?.id === row.id));
  if (!next.some((c, i) => c && c.i !== i)) return false;
  const spare = cards.filter(c => c && !next.includes(c));
  const length = Math.max(cards.length, rows.length);
  for (let i = 0; i < length; i++) {
    const c = cards[i] = next[i] || spare.shift();
    if (!c || c.i === i) continue;
    c.i = i;
    c.pick.setAttribute("aria-label", "Playback speed for view " + (i + 1));
    if (c.lane) {
      c.lane.textContent = String.fromCharCode(65 + i);
      c.lane.setAttribute("aria-label", tag(i));
      c.name.title = c.name.title.replace(/^Game [A-F] · /, tag(i) + " · ");
    }
  }
  return true;
}

// A finished card is parked on its last observation. Only live views and
// active replays can be paused. A replay uses the existing speed picker.
function watchPlayback(c) {
  if (!c.watchPause) {
    c.watchPause = c.pause.onclick;
    c.pause.onclick = function (event) {
      if (!c.d?.liveRow || c.held || c.rate || c.d.liveRow.state === "running") {
        c.watchPause.call(this, event);
      } else {
        c.pick.value = String(replayRate(c.d, 150));
        c.pick.onchange();
      }
      if (c.d?.liveRow) watchPlayback(c);
    };
  }
  const play = !c.held && !c.rate && c.d.liveRow.state !== "running";
  label(c.pause, play ? "↻" : c.held ? "▶" : "Ⅱ");
  const hint = play ? "Replay recorded actions" : c.held ? "Resume this view" : "Pause this view only";
  if (c.pause.title !== hint) c.pause.title = hint;
}

function paceCard(c, r, a, t, e) {
  if (!c.ours) makeScore(c);
  watchPlayback(c);
  const review = !!c.rate;
  const mode = stale ? "stale" : review ? "replay" : r.state;
  const shared = stale || review || r.type === "Guest" ? null : collaboration(r);
  const status = runStatus(r, review) + (shared ? " · " + shared.label : "");
  const match = stale || r.type === "Guest" || r.infrastructure ? null : e;
  const trackResearch = !stale && !review;
  if (c.captionRow !== r || c.captionSplit !== e || c.captionStatus !== status) {
    c.researchScore = trackResearch ? researchReading(r) : null;
    c.captionSplit = e;
    c.captionStatus = status;
    const s = r.stats || {};
    c.activity = c.researchScore && r.state === "passed" && s.Installed > 0 && Number.isInteger(s.Drills)
      ? s.Drills + " of " + s.Installed + " drills mining" : activity(r);
    c.meter.title =
      r.state === "cut"
        ? [why(r), scienceLabel(r.move)].filter(Boolean).join(" · ")
        : [scienceLabel(r.move), statusLine(r)].filter(Boolean).join(" · ");
    const owner = raceOwner(r);
    const labelName = r.name.replace(/[-_]/g, " ");
    const runName = labelName.charAt(0).toUpperCase() + labelName.slice(1);
    label(c.name, r.continuous && r.name === "launch-practice" ? "84h win replay" : runName);
    label(c.state, owner);
    const mark = r.group === "jehor-sprint" ? null : scienceClock(match, scaleData);
    c.state.title = [owner, r.name, shared?.detail, statusLine(r),
      mark ? subtitle(mark) + " vs " + (mark.runner || "Zaspar") + " · " + gap(mark) : ""]
      .filter(Boolean)
      .join(" · ");
  }
  label(c.endBadge, status);
  label(c.meter, review ? "Replay · " + c.rate + "×" : c.activity);
  if (c.node.dataset.mode !== mode) c.node.dataset.mode = mode;
  chapter(c, r, a, t);
  if (r.continuous && !stale && !review) return launchCard(c, r);
  if (trackResearch && c.researchScore) {
    if (c.drawnResearch !== c.researchScore) {
      researchCard(c, c.researchScore);
      c.drawnResearch = c.researchScore;
    }
    return;
  }
  c.drawnResearch = null;
  if (r.group === "jehor-sprint" && !stale && !r.infrastructure && r.type !== "Guest") {
    if (a) return openingCard(c, a, status);
    c.lastScoreId = null;
    // A restored game can start between samples. Never borrow a later reading.
    const next = 2 * (Math.floor(Math.max(t || 0, r.startTick || 0) / 7200) + 1);
    const limit = review ? r.tick / 3600 : r.state === "running" ? r.target || Infinity : 0;
    return clearScore(c, next <= limit && scaleData[next]
      ? "Next comparison · " + next + " min" : "No matching game minute");
  }
  label(c.ours.keyLabel, "Ours");
  if (c.lastScoreSample === match && c.lastScoreStatus === status && c.lastScoreId === c.d.id)
    return;
  c.lastScoreSample = match;
  c.lastScoreStatus = status;
  c.lastScoreId = c.d.id;
  const shown = scienceClock(match, scaleData);
  label(c.zaspar.keyLabel, shown?.runner || "Zaspar");
  const g = paceScore(shown);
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
  label(c.ours.value, timing(shown, "us"));
  label(c.zaspar.value, timing(shown, "ref"));
  c.ours.ink.style.width = 100 * g.ourWidth + "%";
  c.zaspar.ink.style.width = 100 * g.refWidth + "%";
  c.op.hidden = false;
  const title = (last ? "Stopped early. " : "") + "Split · " + g.label + " · " + clocks(shown) +
    " · " + g.text + ". " + hint(shown) + " Shorter bars are faster. The percentage uses " + (shown.runner || "Zaspar") + "’s time for this action.";
  c.op.title = title;
  c.op.parentNode.title = title;
  c.op.parentNode.setAttribute("aria-label", title + " Open run details.");
}
function explainPace(box, r, tick) {
  const opening = r.group === "jehor-sprint";
  const mark = opening ? null : scienceClock(split(r, tick), scaleData);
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
    statusLine(r) + " · " + proof(r) + (r.continuous ? " · Full practice" : r.target ? " · Test ends at " + clock(r.target * 60) : ""),
  );
  if (tick >= r.tick) {
    const data = researchReading(r);
    if (data) {
      el(p, "p", "", data.pack + " across the game · " + data.second.text + " labs active");
      if (r.research === "rocket-silo") {
        const {RocketFuel, Parts} = r.stats;
        const stock = [];
        if (Number.isSafeInteger(RocketFuel)) stock.push(amount(RocketFuel) + " rocket fuel made");
        if (Number.isSafeInteger(Parts)) stock.push(amount(Parts) + " / 100 rocket parts");
        if (stock.length) el(p, "p", "", stock.join(" · "));
        el(p, "p", "muted", "The percentage tracks silo research. The factory still has to build the silo, assemble 100 rocket parts and launch.");
      }
      if (r.research === "productivity-module-3")
        el(p, "p", "muted", "This technology requires 300 research units. Labs can consume packs before they finish a unit. The research bar follows the game’s own measurement.");
    }
  }
  if (r.continuous && tick >= r.tick) {
    const playback = practicePlayback(r, snapshot.now);
    if (playback) {
      el(p, "h3", "", "84h win replay · new ending");
      el(p, "p", "", clock(r.tick / 60) + " in game · " + clock(playback.seconds) + " real" +
        (playback.speed ? " · " + playback.speed : ""));
      el(p, "p", "muted", "This one-off run repeats the earlier win from the original map and tests a shorter final circuit delivery. The other live trials are exploring faster routes.");
    }
    el(p, "h3", "", "Launch practice · " + moves(r));
    el(p, "p", "", "This game starts at the opening and continues past the sprint deadline. One hundred parts and a confirmed rocket launch are required for a win.");
  } else if (opening && !r.infrastructure) {
    const sample = sampleAt(r, tick);
    if (sample) {
      el(p, "h3", "", "Opening · game minute " + sample.minute);
      const table = el(p, "table", "openingDetails");
      const header = el(table, "tr");
      for (const name of ["Total by this minute", "Ours", "JeHor"]) el(header, "th", "", name);
      for (const [key, , name] of openingMetrics) {
        const row = el(table, "tr");
        el(row, "td", "", name[0].toUpperCase() + name.slice(1));
        el(row, "td", "", amount(sample.us?.[key]));
        el(row, "td", "", amount(scaleData[sample.minute]?.[key]));
      }
      el(p, "p", "muted", "A dash means no reading. The counts show production and lab use at the same game minute.");
    } else el(p, "p", "muted", "No shared game minute recorded at this point.");
    el(p, "p", "muted", "JeHor’s victory save shows " + finishClock(jehor.victorySave) +
      " in game. The recorded real time was " + jehor.time + ".");
  } else if (g) {
    const change = intervalChange(r, mark);
    if (change) {
      const interval = clock(Math.round(change.us / 60)) + " vs " + clock(Math.round(change.ref / 60));
      el(p, "p", "", change.from + " to " + change.to + " · " + interval +
        (change.loss ? " · " + Math.abs(change.loss / 60).toFixed(1) + "s " + (change.loss > 0 ? "lost" : "gained") : " · equal"));
    }
    el(p, "h3", "", "Split · " + g.label + " · " + g.text);
    el(p, "b", "", clocks(mark) + " · game time from the start");
    el(p, "p", "muted", hint(mark) +
      " Shorter bars mean less time. The percentage is the time difference divided by " +
      (mark.runner || "Zaspar") + "’s time for this action.");
    if (splitFamily(mark)) {
      el(p, "p", "muted", "Drill placement and pack use have separate clocks. Other builds stay in the milestone log.");
    }
    if (mark.us <= r.startTick) {
      el(p, "p", "muted", "This milestone comes from the shared route before this saved game.");
    }
  } else {
    el(p, "p", "muted", "No comparable timed action at this point.");
  }
  if (tick >= r.tick) {
    for (const idea of snapshot?.lesson?.options || []) {
      if (r.trialId !== idea.targetId && r.trialId !== idea.sourceId) continue;
      el(p, "h4", "", idea.title + " · untested");
      el(p, "p", "", idea.test);
      el(p, "p", "muted", "Compare at " + inGame(idea.compareAtTick) + " · " + idea.success);
    }
  }
  if (o && Number.isFinite(o.donePct)) {
    el(p, "h4", "", launchModel(r) + " · " + o.donePct.toFixed(1) + "% of required research");
    const more =
      !opening && Number.isFinite(o.minLabs) && o.minLabs > 0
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
