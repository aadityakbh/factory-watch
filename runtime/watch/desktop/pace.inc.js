// Measured production pace, not an inference from an early placement.
const scaleData = RECORD_DATA;
// Published Any% real time and the observed victory-save tick are independent.
const jehor = Object.freeze({time: "01:42:41", launchRequest: 368453, victorySave: 369616});
const inGame = (t) => (Number.isFinite(t) ? clock(Math.round(t / 60)) : "—");
// A first positive two-minute sample is an upper bound, not an exact event tick.
function measuredPhase(short, name, metric, task) {
  const minute = Object.keys(scaleData).find(m => scaleData[m][metric] > 0);
  const tick = minute ? Number(minute) * 3600 : null;
  const reading = minute ? scaleData[minute][metric] + " by " + inGame(tick) : "no sample";
  return { short, tick, title: name + " · " + reading, task };
}
const five = [
  measuredPhase("Drills", "Electric drills made", "drills",
    "Power electric mining and keep the smelters supplied. The reference counts drills made, including any waiting to be placed."),
  measuredPhase("Green", "Green packs used", "greenUsed",
    "Supply labs with red and green science. A pack counts here when a lab uses it."),
  measuredPhase("Blue", "Blue packs made", "blue",
    "Supply engines, advanced circuits and sulfur. These packs count when the factory makes them, before delivery to a lab."),
  measuredPhase("Chips", "Processing units made", "processors",
    "Feed advanced circuits, electronic circuits and sulfuric acid to a processing unit assembler."),
  {
    short: "Launch", tick: jehor.victorySave,
    title: "Victory save · " + finishClock(jehor.victorySave) + " game time",
    task: "Research the silo, assemble 100 rocket parts and launch. The game must confirm victory.",
  },
];
const raceOwner = (r) =>
  (activeChats() && snapshot?.staff?.assignments?.[r.name]?.owner) ||
  { combine: "Ideas", search: "Swarms", "zaspar-sprint": "Player", "control-checks": "Watch", "jehor-sprint": "JeHor map" }[
    r.group
  ] ||
  r.group ||
  "Practice";
const activeChats = () =>
  snapshot?.staff?.asOf && Date.now() / 1000 - snapshot.staff.asOf < 90
    ? snapshot.staff.roles.filter((x) => x.status === "active")
    : null;
const atHour = (t) =>
  Math.floor(t / 3600) + "h " + String(Math.floor((t % 3600) / 60)).padStart(2, "0") + "m";
function phaseAt(r, a, t, review) {
  if (r.type === "Guest") return Math.min(4, five.filter((e) => e.tick && e.tick < t).length);
  const s = review ? {} : r.stats || {};
  if (s.Processors || a?.us?.processors || s.Parts > 0 || (!review && r.launches > 0)) return 4;
  if (s.LDS || s.Yellow || s.PurpleMade || s.Purple || s.Blue || a?.us?.blue) return 3;
  if (s.Green || a?.us?.greenUsed) return 2;
  if (s.Installed || a?.us?.drills || r.splits?.some((e) => e.us <= t && e.label === "Electric drill #1")) return 1;
  return !a && !s.Iron && !r.splits?.some((e) => e.us <= t) ? -1 : 0;
}
function chapter(c, r, a, t) {
  const host = c.canvas.parentNode;
  if (!c.phaseStrip) {
    const wrap = el(host, "div", "speedSteps fastChapters paceChapters");
    const rail = el(wrap, "div", "stepRail");
    const bar = (c.phaseStrip = { buttons: [], index: -2 });
    for (const [i, {short, title, task}] of five.entries()) {
      const b = btn(rail, "speedStep", short, () => {
        detail("JeHor · Phase " + (i + 1) + " of 5");
        const box = el(m, "section", "engineDetails");
        el(box, "h3", "", title);
        el(box, "p", "", task);
        el(
          box,
          "p",
          "muted",
          "The first four times are the earliest two-minute readings that show each item. " +
            "On each card, the highlighted phase estimates our next task. JeHor’s recorded real time was " + jehor.time + ".",
        );
        for (const [j, x] of five.entries()) {
          const line = el(box, "p");
          if (j === i) el(line, "b", "", x.title);
          else line.textContent = x.title;
        }
        btn(box, "textbutton", "Open run details ↗", () => {
          dialog.close();
          inspectEngine(c);
        });
      });
      b.title = "JeHor · " + title + (i === 4 ? " · " + jehor.time + " real time" : " game time");
      b.setAttribute("aria-label", b.title);
      bar.buttons.push(b);
    }
  }
  const v = c.phaseStrip,
    k = phaseAt(r, a, t, !!c.rate);
  if (v.index !== k) {
    v.index = k;
    v.buttons.forEach((b, i) => {
      b.classList.toggle("past", i < k);
      b.classList.toggle("now", i === k);
      if (i === k) b.setAttribute("aria-current", "step");
      else b.removeAttribute("aria-current");
    });
  }
}
function launchModel(r) {
  const s = r.outlook;
  if (r.type === "Guest") return "Recorded inputs";
  if (r.infrastructure) return "Unscored";
  if (!s || !Number.isFinite(s.sampleTick)) return "Launch · awaiting data";
  if (!Number.isFinite(s.siloTick)) {
    if (s.minLabs === 0) return "Research complete";
    if (s.effectiveLabs === 0 || /idle|No recent/.test(s.basis)) return "Research stalled";
    return "Research " + s.donePct.toFixed(1) + "%";
  }
  const seconds = s.siloTick / 60 + s.partsBaseSeconds + (jehor.victorySave - jehor.launchRequest) / 60;
  return "Launch if sustained ≈ " + atHour(seconds);
}
// The history service reports a confirmed full game separately from checkpoint launches.
function verifiedPractice({ wins, finishTick }) {
  if (!Number.isSafeInteger(wins) || wins < 1 ||
      !Number.isSafeInteger(finishTick) || finishTick < 1) return null;
  return { count: amount(wins) + (wins === 1 ? " full win" : " full wins"), tick: finishTick };
}
// The feed gives the fastest verified full-game launch, not a sprint tally.
// Compare raw ticks before rounding the two clocks for display.
function rocketsByTarget(best, wins, target) {
  if (!best || !target) return "—";
  if (best.tick >= target) return "0";
  return wins === 1 ? "1" : "≥1";
}
function finishClock(tick) {
  if (!Number.isSafeInteger(tick) || tick <= 0) return "—";
  const hundredths = Math.round((tick % 60) * 100 / 60);
  return clock(Math.floor(tick / 60)) + "." + String(hundredths).padStart(2, "0");
}

function launchLine(plan) {
  let line = $("launchLine");
  if (!plan?.next) {
    if (line) line.hidden = true;
    return;
  }
  if (!line) {
    line = el($("launchStrip").parentElement, "div", "launchLine");
    line.id = "launchLine";
    const open = btn(line, "launchTask", "", compare);
    line.task = el(open, "span");
    line.people = el(open, "b");
  }
  line.hidden = false;
  const old = stale || snapshot.now - plan.updatedAt > 900;
  label(line.task, (old ? "Last plan" : "Next") + " · " + plan.next);
  label(line.people, Object.keys(plan.owners || {}).join(" · ") + " ↗");
  line.title = [plan.route, plan.blocker, plan.next].filter(Boolean).join(" · ");
}

function planDetails(box, plan) {
  if (!plan) return;
  const section = el(box, "section", "reviewPanel launchPlan");
  const v = plan.verified;
  el(section, "h3", "", "Launch route · " + plan.route);
  el(section, "p", "muted", [plan.checkpoint, "Plan updated " + time(plan.updatedAt)].filter(Boolean).join(" · "));
  if (v) {
    el(section, "p", "", "Verified from the start · " + v.name + " · " + v.minutes +
        " min · " + v.parts + " of 100 rocket parts · " + v.launches + (v.launches === 1 ? " launch" : " launches"));
  }
  if (plan.blocker) el(section, "p", "", plan.blocker);
  el(section, "p", "", "Next · " + plan.next);
  for (const [name, task] of Object.entries(plan.owners || {}))
    el(section, "p", "muted", name + " · " + task);
  for (const trial of plan.trials || [])
    el(section, "p", "", trial.name + " · " + trial.state + " · " + trial.why);
}

function evidenceLinks(field, proof, stats) {
  if (!proof || proof.id !== stats.archivedTrialId || proof.event?.launch_tick !== stats.archivedFinishTick) return;
  el(field, "p", "", "Continuous practice · " + finishClock(stats.archivedFinishTick) + " · " + proof.id);
  const links = el(field, "div", "launchEvidence");
  for (const [title, value] of [["Victory event", proof.event], ["Launch receipt", proof.receipt], ["Decision audit", proof.audit]]) {
    if (!value) continue;
    const view = el(links, "details");
    el(view, "summary", "", title);
    el(view, "pre", "", JSON.stringify(value, null, 2));
  }
}

function summarizeRace(box) {
  planDetails(box, snapshot.launchPlan);
  const stats = snapshot.race || {},
    archive = stats.archive || {},
    hour = stats.hour || snapshot.lastHour || {},
    progress = stats.improvement;
  const earlier = verifiedPractice(stats),
    ref = jehor.victorySave;
  const field = el(box, "section", "reviewPanel raceSummary");
  el(
    field,
    "h3",
    "",
    earlier ? "Earlier practice · " + earlier.count : "Waiting for full-game evidence",
  );
  if (earlier) {
    const gap = earlier.tick - ref;
    const comparison = ref
      ? " JeHor’s victory save reads " + finishClock(ref) +
        (gap ? ", " + inGame(Math.abs(gap)) + (gap > 0 ? " faster." : " slower.") : ", a tie.")
      : "";
    el(
      field,
      "p",
      "",
      "Best game time " + finishClock(earlier.tick) + "." + comparison +
        " Only full games won before that save count in the game-time comparison. The Any% time to beat is " +
        jehor.time + " in real time. These automated games are practice. " +
        "Factorio confirmed the practice victory and the rocket launch. Playback speed does not change game time.",
    );
  }
  evidenceLinks(field, snapshot.earlierProof, stats);
  for (const idea of snapshot.launchPlan ? [] : snapshot.lesson?.options || []) {
    el(field, "h4", "", idea.title + " · untested");
    el(field, "p", "", idea.reason + " " + idea.test);
    el(field, "p", "muted", "Compare at " + inGame(idea.compareAtTick) + " · " + idea.success);
    el(field, "p", "muted", "Replay evidence at " + inGame(idea.sourceTick) +
      " · move " + amount(idea.sourceStep + 1) + " · target " + idea.targetId);
  }
  if (Number.isFinite(stats.watchEndings) && Number.isFinite(stats.endings))
    el(
      field,
      "p",
      "",
      "A checkpoint is a saved game. Both launch tests resumed from the same save with 99 of the 100 rocket parts built. " +
        amount(stats.watchEndings) +
        " of " +
        amount(stats.watchTrials) +
        " first attempts launched. " +
        amount(stats.endings) +
        " of " +
        amount(stats.endingTrials) +
        " follow-ups launched, including repeats. Full wins count only games played from the start.",
    );
  else if (Number.isFinite(stats.endings))
    el(
      field,
      "p",
      "muted",
      amount(stats.endings) +
        " checkpoint endings launched out of " +
        amount(stats.endingTrials) +
        " attempts. These restart near the end and are excluded from full wins.",
    );
  if (Number.isFinite(progress?.delta)) {
    el(
      field,
      "b",
      "",
      progress.delta === 0
        ? "No gain at minute 72"
        : amount(progress.delta) + " more blue packs used by minute 72",
    );
    el(
      field,
      "p",
      "",
      amount(progress.previous) +
        " → " +
        amount(progress.current) +
        (progress.basis === "hour" ? " versus an hour ago" : " since the earliest comparable test") +
        ". JeHor had used " +
        amount(scaleData[72].blueUsed) +
        ". Blue science packs let labs research new technology. Only verified runs from the opening count here. The difference is a count of packs at the same game minute. It cannot predict launch time.",
    );
  }
  el(
    field,
    "p",
    "",
    "Record date · Not enough full finishes for a trend. Improving blue science alone cannot predict a launch date.",
  );
  el(
    field,
    "small",
    "",
    amount(archive.total) +
      " archived practice tests · " +
      amount(hour.total) +
      " tests in the last hour" +
      (Number.isFinite(hour.distinct)
        ? " · " + amount(hour.distinct) + " distinct decision logs"
        : "") +
      ". Computer interruptions are excluded.",
  );
  const chats = activeChats();
  const detail = el(field, "details"),
    n = snapshot.active.length;
  el(
    detail,
    "summary",
    "",
    n +
      " games live · " +
      (snapshot.queued || 0) +
      " queued · " +
      (chats ? chats.length + " active Codex chat" + (chats.length === 1 ? "" : "s") : "Chat count unavailable"),
  );
  if (snapshot.seats?.reason)
    el(
      detail,
      "p",
      "",
      snapshot.seats.reason + " · " +
        (snapshot.seats.cap === 0 ? "New starts paused." : "Estimated limit of " + snapshot.seats.cap + " concurrent games.") +
        " Existing games can finish. The remaining cards show recent results.",
    );
  el(
    detail,
    "p",
    "",
    "Shorter bars mean less time to the named action. Green means even or ahead. Amber, orange and coral show increasing delays. Gray marks stopped or uncertain results. Approximate times come from production samples.",
  );
  el(
    detail,
    "p",
    "",
    "Each practice game has one automated player. Codex chats design, test and review routes. They share the checkpoint evidence.",
  );
  if (chats) for (const chat of chats) el(detail, "p", "muted", chat.role);
  if (chats)
    el(
      detail,
      "small",
      "",
      "Visible Factorio chats only, sampled at " +
        time(snapshot.staff.asOf) +
        ". Helpers are excluded.",
    );
}
// Fetch the evidence only on request. Watch never polls the analytics feed.
function showHandoff(box) {
  const details = el(box, "details", "reviewPanel");
  el(details, "summary", "", "How the teams share actions");
  const result = el(details, "p", "muted");
  details.addEventListener("toggle", async () => {
    if (!details.open || result.textContent) return;
    label(result, "Checking shared runs…");
    try {
      const response = await fetch("/api/swarm", {
        cache: "no-store",
        signal: AbortSignal.timeout(5000),
      });
      if (!response.ok) throw Error("Missing transfer evidence");
      const { transfers } = await response.json();
      const last = transfers?.latest;
      if (!last || !Number.isSafeInteger(last.actions) || !Number.isSafeInteger(last.added)) {
        label(result, "No verified cross-team continuation in this reading.");
        return;
      }
      label(result, last.targetName + " repeated " + amount(last.actions) +
        " actions from " + last.sourceName + " on the same save, then added " +
        amount(last.added) + " actions. Swarm analytics shows the other experiments.");
    } catch {
      label(result, "Shared action history is unavailable.");
    }
  });
}
function raceBar() {
  if (!snapshot) return;
  if (!$("launchStrip")) {
    const strip = el(document.querySelector(".mission"), "div", "launchStrip");
    strip.id = "launchStrip";
    for (const key of ["goal", "endings", "save", "wins", "parts", "clock"]) {
      const cell = btn(strip, "recordCell", "", compare);
      cell.id = "metric-" + key;
      el(cell, "small");
      el(cell, "b");
    }
  }
  launchLine(snapshot.launchPlan);
  if (typeof drawGameChat === "function") drawGameChat();
  const hist = snapshot.race || {};
  const kpi = (id, name, value, title, fn = compare) => {
    const b = $("metric-" + id);
    label(b.firstChild, name);
    label(b.lastChild, value);
    b.title = title;
    b.onclick = fn;
  };
  const n = snapshot.active.length,
    queued = snapshot.queued || 0,
    seats = snapshot.seats || {};
  const hr = hist.hour || snapshot.lastHour || {};
  const status = $("sync");
  const chats = activeChats();
  const limit = Number.isInteger(seats.cap) ? seats.cap : null;
  const capacity = !seats.reason || limit == null ? "" :
    limit === 0 ? seats.reason : seats.reason === "Memory pressure"
      ? ("Low RAM · limit " + limit)
      : "Limit " + limit + "/6";
  const past = Math.max(0, entries.length - n);
  const empty = !n && !queued;
  const msg = limit === 0 ? (n ? n + " live · Starts held" : "New starts held") : n ? "Running" : "Waiting to start";
  const activity = !n && snapshot.saveActivity ? snapshot.saveActivity :
    empty ? "Queue empty" : msg + (capacity ? " · " + capacity : "");
  label(status, stale ? "Offline · last readings" : activity);
  status.title =
    (seats.reason ? seats.reason + " · " : "") +
    (limit != null ? "Estimated capacity for new starts. Existing games can finish. " : "") +
    "Observed " +
    time(snapshot.now) +
    " · " +
    Math.max(0, entries.length - n) +
    " past cards. One automated player per game.";
  status.classList.toggle("quiet", !n && !stale);
  status.classList.toggle("waiting", stale);
  let review = $("reviewToggle");
  if (!review) {
    review = btn(status.parentElement, "reviewToggle", "", compare);
    review.id = "reviewToggle";
  }
  label(review, "Team review ↗");
  review.title = chats ? chats.length + " active Factorio chat" + (chats.length === 1 ? "" : "s") : "Game evidence and decisions";
  // The host retains the original metric IDs for its Archive controls.
  const earlier = verifiedPractice(hist);
  const ref = jehor.victorySave;
  const tests = (value) =>
    Number.isInteger(value) ? amount(value) + (value === 1 ? " test" : " tests") : "—";
  const games = (value) => amount(value) + (value === 1 ? " game" : " games");
  kpi(
    "goal",
    "Live games",
    stale ? "Last reading" : n + " live · " + past + " past",
    "Only Live cards are playing now. The others show recent results." +
      (snapshot.active.some((r) => r.continuous) ? " One live engine is replaying the earlier win with a different ending." : ""),
  );
  $("metric-goal").dataset.idle = String(stale || n === 0);
  kpi(
    "endings",
    "Queued",
    stale ? "—" : games(queued),
    "Games waiting to start." + (queued && seats.reason ? " " + seats.reason + "." : ""),
  );
  const pair = !stale && snapshot.agentView && comparedReplays(snapshot.agentView);
  const v = pair ? pair[0] : snapshot.launchPlan?.verified;
  if (v && Number.isSafeInteger(v.parts) && v.parts >= 0 && v.parts <= 100) {
    kpi("save", "Rocket parts · " + v.minutes + "m", v.parts + " / 100",
        (pair ? "Verified game at minute 102 · " : "Last verified full route · ") + v.name +
        (pair ? ". Compare both verified games in Live chat." : ". Open the current plan and assignments."));
  } else kpi(
    "save",
    "Finished · last hour",
    tests(hr.passed),
    "Tests that finished their planned actions, including short experiments. Open the archive for grades.",
    archiveGrades,
  );
  kpi(
    "wins",
    "Wins vs JeHor · game",
    rocketsByTarget(earlier, hist.wins, ref),
    "Full games won before JeHor’s recorded victory save at 1:42:40.27 in game time. Saved endings are excluded.",
  );
  kpi(
    "parts",
    "Practice wins",
    earlier ? amount(hist.wins) + " · " + finishClock(earlier.tick) : "—",
    earlier
      ? "Best verified game time from the opening to a launch. Open the evidence and separate checkpoint results."
      : "No verified full game in this reading.",
  );
  $("metric-parts").dataset.verified = String(!!earlier);
  kpi(
    "clock",
    "JeHor · real time",
    jehor.time,
    "Solo Any% target on 2.0.28. The simulation speed and the practice game clock are separate measures.",
  );
  let count = $("iterationCount");
  if (!count) {
    count = btn(status.parentElement, "iterationCount", "", compare);
    count.id = "iterationCount";
    status.before(count);
  }
  label(count, amount(hr.total) + " tests/h" + (chats ? " · " + chats.length + " chat" + (chats.length === 1 ? "" : "s") : ""));
  count.title =
    "Tests completed or stopped in the last hour. " +
    (chats ? "Active Codex chats are separate from the in-game player." : "");
}
function archiveGrades() {
  detail("Archive · scored practice tests");
  const box = el(m, "section", "engineDetails");
  const a = snapshot.race?.archive || {},
    score = snapshot.moveArchive;
  el(box, "h3", "", amount(a.total) + " tests · " + amount(a.distinct) + " distinct decision logs");
  el(
    box,
    "p",
    "",
    amount(a.passed) +
      " finished their assigned orders. " +
      amount(a.cut) +
      " stopped. " +
      amount(a.infra) +
      " computer interruptions were excluded.",
  );
  if (score?.counts) {
    const p = el(box, "section", "reviewPanel");
    el(
      p,
      "b",
      "",
      amount(score.scored) +
        " sessions with move receipts · " +
        amount(score.empty) +
        " without usable moves",
    );
    const grades = el(p, "div", "gradeTable");
    score.counts.forEach((n, i) => {
      const block = el(grades, "span");
      block.dataset.tone = i >= 4 ? "good" : i ? "behind" : "neutral";
      el(block, "b", "", amount(n));
      el(block, "small", "", gradeTitle[i]);
    });
    el(
      p,
      "p",
      "muted",
      "Grades apply to local actions since the save. Repeated trials can include the same moves. A completed test is a win only if Factorio confirms a launch from the start.",
    );
    const list = el(box, "table", "batchTable");
    for (const key of ["Latest tests", "Goal", "Result", "Moves", "Graded", "Kinda", "Super", "GOD"])
      el(list, "th", "", key);
    for (const r of score.recent) {
      const row = el(list, "tr");
      for (const field of [
        r.name,
        r.minute + "m",
        r.state === "cut" ? "Stopped" : "Finished",
        amount(r.total),
        amount(r.evaluated),
        ...r.counts.slice(4).map(amount),
      ])
        el(row, "td", "", field);
    }
  } else el(box, "p", "", "Move archive is loading.");
  btn(box, "textbutton", "Full wins and replay evidence ↗", () => link.click());
}
function verifiedCases(box) {
  const tests = PINNED_CASES;
  const late = tests[1];
  if (!late) return;
  const report = el(box, "section", "reviewPanel pinnedReplay");
  el(report, "h3", "", "Why the factory stalls after blue science");
  el(
    report,
    "p",
    "",
    "The 118-minute route stopped building at " +
      inGame(late.lastBuilding) +
      ". After minute 68, " +
      amount(late.transfers) +
      " of " +
      amount(late.after68) +
      " moves were transfers. The bot built " +
      late.builds +
      " new machines in that time.",
  );
  el(report, "b", "", "Keep the lab timing. Replace hand delivery with continuous supply.");
  el(
    report,
    "p",
    "",
    "The next test must increase blue science use while keeping steel, copper and circuit production growing. Adding labs alone leaves more machines waiting for packs.",
  );
  const table = el(report, "table", "batchTable"),
    h = el(table, "tr");
  for (const title of ["Verified plan", "Blue made", "Blue used", "Iron made"])
    el(h, "th", "", title);
  for (const x of tests) {
    const tr = el(table, "tr");
    tr.title =
      x.name + " · " + amount(x.orders) + " moves · " + amount(x.decisions) + " decisions · " + x.id;
    el(tr, "td", "", x.minute + "m · " + x.name.replace("-start", ""));
    for (const [a, b] of [
      [x.blueMade, x.targetMade],
      [x.blueUsed, x.targetUsed],
      [x.iron, x.targetIron],
    ])
      el(tr, "td", "", amount(a) + " / " + amount(b));
  }
  el(
    report,
    "small",
    "",
    "Us / Zaspar at the same game minute. Two different routes. Each matched five logs from the original practice save. Neither launched.",
  );
}
// Archive retains the original nine chapters. Only active Watch uses five.
const archiveChapters = speedChaptersBar;
speedChaptersBar = function (q, fast) {
  if (!fast || !q.d?.liveRow) return archiveChapters(q, fast);
  const r = q.d.liveRow,
    t = q.rate && Number.isFinite(q.t) ? q.t : r.tick;
  chapter(q, r, sampleAt(r, t), t);
};
