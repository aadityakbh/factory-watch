// The lane report is slower than the game feed. Check live names against Watch
// on every frame so a finished experiment cannot look like a running game.
function teamRows(data, offline) {
  const view = data.agentView;
  if (offline || !Array.isArray(view?.agents) || !Number.isFinite(view.updatedAt) ||
      !Number.isFinite(data.now) || data.now - view.updatedAt > 45 ||
      view.updatedAt > data.now + 2) return [];
  const active = new Map((data.active || []).map(g => [g.name, g]));
  const pending = new Set(data.queued ? data.pendingNames || [] : []);
  return view.agents.map(row => {
    const games = (row.games || []).filter(g => g && typeof g.case === "string");
    const names = new Set([...(row.running || []), ...(row.queued || []), ...games.map(g => g.case)]);
    const live = [...active.keys()].filter(name => names.has(name));
    const waiting = [...pending].filter(name => names.has(name) && !active.has(name));
    const current = live[0] || waiting[0] || row.case || "";
    const state = live.length ? "Live" : waiting.length ? "Queued" : row.case ? "Last" : "Idle";
    return {...row, games, live, waiting, current, state};
  });
}

function mountTeam(room, head) {
  room.tabs = new Map();
  for (const [key,title] of [["chat","Live chat"],["team","Team"],["log","Game log"]]) {
    const button = btn(head, "roomTab", title, () => {
      room.mode = key;
      drawGameChat();
    });
    button.setAttribute("aria-controls", key === "team" ? "teamReport" : "discussion");
    room.tabs.set(key, button);
  }
  room.mode = location.hash === "#team" ? "team" : "chat";
}

function teamRate(n) {
  return Number.isFinite(n) && n > 0 ? Number(n.toFixed(1)) + "×" : "";
}

function recentComparison(row) {
  const best = row.bestRecent;
  return best?.case && best.result && best.case !== row.case ? best : null;
}

function teamDetail(detail, row, data, lane) {
  const summary = el(detail, "summary");
  const bar = el(summary, "div", "teamBar");
  el(bar, "b", "", row.role + " · " + row.lane);
  const status = row.state === "Last" ? "Idle" : row.state;
  el(bar, "small", "", status + (row.live.length > 1 ? " ×" + row.live.length : ""));
  detail.dataset.state = status;
  if (row.current) el(summary, "div", "teamName", (row.state === "Last" ? "Last · " : "") + row.current);
  if (lane?.note && !((row.live.length || row.waiting.length) && lane.note.startsWith("No game queued.")))
    el(summary, "div", "teamMeaning", lane.note);
  else if (row.goal) el(summary, "div", "teamMeaning", row.goal);
  const body = el(detail, "div", "teamDetails");
  if (lane) runTotals(body, lane);
  const best = recentComparison(row);
  const mark = best || row;
  function line(labelText, value) {
    if (!value || typeof value !== "string") return;
    const line = el(body, "p");
    el(line, "b", "", labelText + " ");
    el(line, "span", "", value);
  }
  line("Latest", [row.case, row.result].filter(Boolean).join(" · "));
  if (best) line("Best recent", [best.case,best.result].join(" · "));
  line("Goal", row.goal);
  line("Next", row.next);
  line("Compared with", [mark.baseline, mark.reference].filter(Boolean).join(" · "));
  const proof = {replay: "From the original map", checkpoint: "From a saved game",
    attempt: "Incomplete attempt", pending: "No completed test yet"};
  if (mark.case) line(proof[mark.proof] || "Test", mark.case);
  const games = new Map(row.games.map(g => [g.case, g]));
  const names = new Set([...row.live, ...row.waiting, ...games.keys()]);
  for (const name of names) {
    const game = games.get(name);
    const liveGame = data.active.find(g => g.name === name);
    const state = liveGame ? "Live" : row.waiting.includes(name) ? "Queued" :
      ({passed:"Finished", cut:"Stopped", interrupted:"Interrupted"})[game?.state];
    if (!state) continue;
    const item = el(body, "div", "laneGame");
    item.dataset.state = state;
    el(item, "b", "", name);
    const minute = liveGame?.tick ? liveGame.tick / 3600 : game?.minute;
    const position = Number.isFinite(minute) && minute >= 0 && state !== "Queued"
      ? Number(minute.toFixed(1)) + (game?.target ? " / " + game.target : "") + " min" : "";
    const elapsed = game?.elapsedSeconds;
    const rate = game?.state === "running" && !liveGame ? "" : teamRate(game?.rate);
    el(item, "small", "", [state, position, Number.isFinite(elapsed) && elapsed >= 0 ?
        Number(elapsed.toFixed(1)) + "s real" : "", rate].filter(Boolean).join(" · "));
    if (game?.checkpoint) item.title = "From save " + game.checkpoint;
  }
}

// Only compare full replays observed at the same game tick. The fastest
// blue-science route may have fewer operating mines and less material.
function comparedReplays(view) {
  if (!Array.isArray(view?.clock102) || !view.paceSource) return null;
  const rows = view.clock102.filter(r => r && typeof r.name === "string" &&
    r.minutes === 102 && r.through >= r.minutes && r.decisions > 0 &&
    ["parts","blueUsed","iron","copper","mining","redCircuits"].every(k =>
      Number.isSafeInteger(r[k]) && r[k] >= 0));
  const a = rows.find(r => r.name === view.paceSource);
  const list = Array.isArray(view.strategy?.series) ? view.strategy.series : [];
  const prior = list.filter(r => r?.proof === "replay" && Number.isFinite(r.at))
    .sort((x,y) => y.at - x.at);
  const other = rows.filter(r => r.name !== view.paceSource && r.plan && r.plan !== a?.plan);
  const b = prior.map(p => other.find(r => r.name === p.case)).find(Boolean) || other[0];
  return a?.plan && b ? [a,b] : null;
}

function replayComparison(intro, room, view) {
  const rows = comparedReplays(view);
  if (!rows) return;
  const [a,b] = rows;
  const titles = ["Current","Earlier"];
  const block = el(intro,"div","replayCompare");
  const toggle = btn(block, "compareButton", "", () => {
    room.compare102 = !room.compare102;
    setOpen();
  });
  const content = el(block,"div","compareBody");
  content.id = "comparison102";
  toggle.setAttribute("aria-controls",content.id);
  function setOpen() {
    content.hidden = !room.compare102;
    toggle.setAttribute("aria-expanded",String(!content.hidden));
    label(toggle, (content.hidden ? "+ " : "− ") + "Compare replays at 102 min");
  }
  setOpen();
  const table = el(content,"table");
  table.setAttribute("aria-label","Verified games at minute 102");
  const headers = el(el(table,"thead"),"tr");
  for (const text of ["From start",...titles]) el(headers,"th","",text).scope="col";
  const body = el(table,"tbody");
  for (const [caption,field] of [
    ["Rocket parts","parts"],["Blue used","blueUsed"],["Iron plates","iron"],
    ["Copper plates","copper"],["Advanced circuits","redCircuits"],["Drills mining","mining"]
  ]) {
    const row = el(body,"tr");
    el(row,"th","",caption).scope = "row";
    for (const run of rows) {
      const cell = el(row,"td","",amount(run[field]));
      if (run[field] > Math.min(a[field],b[field])) cell.className = "higher";
    }
  }
  for (const [letter,run] of [[titles[0],a],[titles[1],b]]) {
    const note = el(content,"small","",letter + " · " + run.name);
    note.title = run.checkpoint + " · " + amount(run.decisions) + " decisions";
  }
}

function runTotals(parent, counts) {
  const whole = n => Number.isSafeInteger(n) && n >= 0;
  const list = pairs => pairs.filter(([key]) => whole(counts[key]))
    .map(([key, unit]) => amount(counts[key]) + " " + unit).join(" · ");
  const first = list([["starts","started"],["completed","ended"]]);
  const mix = list([["restores","from saves"],["replays","from start"]]);
  const outcomes = list([["passed","finished plan"],["cut","cut short"],["infra","interrupted"]]);
  if (first) el(parent,"div","teamVolume",first);
  if (mix) el(parent,"div","teamMix",mix);
  if (outcomes) el(parent,"small","teamBreakdown",outcomes);
  if (Number.isFinite(counts.medianSeconds) && counts.medianSeconds > 0)
    el(parent,"small","teamBreakdown",Number(counts.medianSeconds.toFixed(1)) + "s median runtime");
}

function renderOperations(intro, view, data) {
  const running = data.active.length, waiting = data.queued || 0;
  const limit = data.seats?.cap;
  const totals = el(intro,"div","nowTotals");
  for (const [value,caption] of [[running,"Running"],[waiting,"Queued"],[
    Number.isInteger(limit) ? limit : "—","Start limit"]]) {
    const box = el(totals,"div");
    el(box,"b","",String(value));
    el(box,"small","",caption);
  }
  if (data.saveActivity) el(intro,"p","",data.saveActivity);
  if ((waiting || running) && data.seats?.reason && Number.isInteger(limit) && limit < 6) {
    el(intro,"p","holdNote",data.seats.reason + " · " + (limit === 0
      ? "New starts paused. Active games can finish."
      : limit === 1 ? "One game at a time." : "At most " + limit + " games at a time."));
  }
  if (!running && !waiting && !data.saveActivity) el(intro,"p","","No games waiting to start.");
  const op = view.operations;
  if (op?.minutes > 0) {
    el(intro,"div","sectionTitle","Last " + op.minutes + " real minutes");
    if (op.note) el(intro,"p","",op.note);
    const samples = [op.activeSeconds,op.parallelSeconds];
    if (samples.every(Number.isFinite) && op.activeSeconds >= op.parallelSeconds &&
        op.parallelSeconds >= 0 && op.activeSeconds <= op.minutes * 60 + 1) {
      const duration = op.minutes * 60;
      const parallel = Math.min(op.parallelSeconds,duration);
      const solo = Math.min(op.activeSeconds,duration) - parallel;
      const segments = [[parallel,"2+ games"],[solo,"1 game"],[duration-parallel-solo,"Idle"]];
      const bar = el(intro,"div","activityBar");
      const legend = el(intro,"div","activityLegend");
      let cumulative = 0;
      for (const [seconds,name] of segments) {
        const pct = 100 * seconds / duration;
        el(bar,"i").style.width = pct + "%";
        const rounded = Math.round(cumulative + pct) - Math.round(cumulative);
        cumulative += pct;
        const item = el(legend,"span","",name + " " + rounded + "%");
        item.title = Math.round(seconds) + " real seconds";
      }
    }
    const summary = el(intro,"details","runSummary");
    const label = el(summary,"summary");
    el(label,"span","",op.starts + " starts · " + op.completed + " ended · peak " + op.peak);
    runTotals(summary,op);
    el(summary,"small","","Finishing a plan can mean reaching a test limit. Only a rocket launch counts as a win.");
  }
  const rate = teamRate(view.hour?.gameRate);
  if (rate) {
    const speed = el(intro,"small","teamSpeed",rate + " median sim speed · last hour");
    speed.title = "Game seconds per real second on completed plans, excluding queue time and skipped play before a save.";
  }
}

function drawTeam(room, data, offline) {
  const open = room.mode === "team";
  for (const [key,button] of room.tabs) button.setAttribute("aria-pressed", String(room.mode === key));
  room.report.hidden = !open;
  room.discussion.hidden = open;
  room.replays.hidden = open;
  room.status.hidden = room.mode !== "log";
  room.story.hidden = room.mode !== "chat";
  if (!open) return;
  const rows = teamRows(data, offline);
  const view = data.agentView;
  const key = JSON.stringify([rows, rows.length && view?.operations, view?.hour?.gameRate,
    data.seats, data.active.map(g => [g.name,Math.floor(g.tick / 360)]), data.queued, data.saveActivity]);
  if (key === room.teamKey) return;
  room.teamKey = key;
  const panel = room.report;
  const scroll = panel.scrollTop;
  const intro = document.createElement("div");
  intro.className = "teamIntro";
  if (!rows.length) {
    el(intro,"p","","Waiting for a fresh team update. Game cards use a separate feed.");
    panel.replaceChildren(intro);
    return;
  }
  renderOperations(intro,view,data);
  const current = panel.querySelector(".runSummary");
  const next = intro.querySelector(".runSummary");
  if (next && current?.open) next.open = true;
  const focusedSummary = current?.querySelector("summary") === document.activeElement;
  const panels = new Map([...panel.querySelectorAll(".teamLane")].map(d => [d.lane,d]));
  const lanes = Array.isArray(view.operations?.lanes) ? view.operations.lanes : [];
  const cards = rows.map(row => {
    const lane = row.role + "/" + row.lane;
    const stats = lanes.find(r => r?.role === row.role && r.lane === row.lane);
    const card = panels.get(lane) || document.createElement("details");
    card.className = "teamLane";
    card.lane = lane;
    const stamp = JSON.stringify([row,stats,row.live.map(n => Math.floor(data.active.find(g => g.name === n)?.tick / 360))]);
    if (card.stamp !== stamp) {
      card.stamp = stamp;
      const focused = card.contains(document.activeElement);
      card.replaceChildren();
      teamDetail(card,row,data,stats);
      if (focused) card.querySelector("summary").focus({preventScroll:true});
    }
    return card;
  });
  const hadFocus = panel.contains(document.activeElement) && document.activeElement;
  panel.replaceChildren(intro,...cards);
  if (focusedSummary) next?.querySelector("summary").focus({preventScroll:true});
  if (hadFocus?.isConnected) hadFocus.focus({preventScroll:true});
  panel.scrollTop = scroll;
}
