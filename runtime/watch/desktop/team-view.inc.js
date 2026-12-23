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
  room.chatButton = btn(head, "roomTab", "Live chat", () => chooseTeam(room, false));
  room.teamButton = btn(head, "roomTab", "Team", () => chooseTeam(room, true));
  room.teamButton.setAttribute("aria-controls", "teamReport");
  room.openTeam = location.hash === "#team";
}

function chooseTeam(room, open, lane) {
  room.openTeam = open;
  if (lane) room.lane = lane;
  drawTeam(room, snapshot, stale);
  if (open) {
    const target = [...room.report.querySelectorAll("details")].find(d => d.lane === lane);
    if (target) {
      target.open = true;
      room.report.scrollTop = target.offsetTop;
      target.querySelector("summary").focus({preventScroll:true});
    }
  } else {
    room.chatButton.focus({preventScroll:true});
    if (!room.back.hidden) return;
    room.feed.scrollTop = room.feed.scrollHeight;
  }
}

function teamRate(n) {
  return Number.isFinite(n) && n > 0 ? Number(n.toFixed(1)) + "×" : "";
}

function recentComparison(row) {
  const best = row.bestRecent;
  return best?.case && best.result && best.case !== row.case ? best : null;
}

function teamDetail(detail, row, data) {
  const summary = el(detail, "summary");
  const bar = el(summary, "div", "teamBar");
  el(bar, "b", "", row.role + " · " + row.lane);
  el(bar, "small", "", row.state + (row.live.length > 1 ? " ×" + row.live.length : ""));
  detail.dataset.state = row.state;
  const best = recentComparison(row);
  const mark = best || row;
  const last = !row.live.length && !row.waiting.length;
  if (row.current) el(summary, "div", "teamName", row.current);
  if (mark.result) {
    el(summary, "div", "teamResult", (best ? "Best · " : !last ? "Last · " : "") + mark.result);
    if (!last || best) el(summary, "small", "teamNote", mark.case);
  }
  if (mark.interpretation) el(summary, "div", "teamMeaning", mark.interpretation);
  const body = el(detail, "div", "teamDetails");
  function line(labelText, value) {
    if (!value || typeof value !== "string") return;
    const line = el(body, "p");
    el(line, "b", "", labelText + " ");
    el(line, "span", "", value);
  }
  if (best) line("Latest", [row.case, row.result].filter(Boolean).join(" · "));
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
  const b = rows.find(r => r.name !== view.paceSource && r.plan && r.plan !== a?.plan);
  return a?.plan && b ? [a,b] : null;
}

function replayComparison(intro, room, view) {
  const rows = comparedReplays(view);
  if (!rows) return;
  const [a,b] = rows;
  const titles = a.name.startsWith("east") && b.name.startsWith("steel")
    ? ["East","Steel"] : ["Run 1","Run 2"];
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

function drawTeam(room, data, offline) {
  const rows = teamRows(data, offline);
  const open = !!room.openTeam;
  room.dataset.team = String(open);
  room.chatButton.setAttribute("aria-pressed", String(!open));
  room.teamButton.setAttribute("aria-pressed", String(open));
  room.roster.hidden = open || !rows.length;
  room.report.hidden = !open;
  const view = data.agentView;
  const key = JSON.stringify([open, rows, open && view?.updatedAt, data.seats?.reason, data.seats?.cap, data.queued]);
  if (key === room.teamKey) return;
  room.teamKey = key;
  const roster = room.roster;
  if (!open) {
    while (roster.children.length > rows.length) roster.lastChild.remove();
    rows.forEach((row,i) => {
      let b = roster.children[i];
      if (!b) {
        b = btn(roster, "laneQuick", "", () => chooseTeam(room, true, b.lane));
        el(b,"b"); el(b,"em"); el(b,"small");
      }
      b.lane = row.role + "/" + row.lane;
      b.dataset.state = row.state;
      label(b.children[0], row.role + " · " + row.lane);
      label(b.children[1], row.current || "—");
      label(b.children[2], row.state + (row.live.length > 1 ? " " + row.live.length : ""));
      b.title = [row.goal, row.current, row.result].filter(Boolean).join(" · ");
    });
    return;
  }
  const panel = room.report;
  const panels = new Map([...panel.querySelectorAll("details")].map(d => [d.lane, d]));
  const scroll = panel.scrollTop;
  const intro = document.createElement("div");
  intro.className = "teamIntro";
  if (!rows.length) {
    el(intro, "p", "", "Waiting for a fresh team update. Live chat and game cards use separate readings.");
    panel.replaceChildren(intro);
    return;
  }
  el(intro, "b", "", view.summary || "JeHor · 1:42:41 real time");
  if (view.pace) el(intro, "p", "", view.pace);
  replayComparison(intro, room, view);
  const h = view.hour;
  if (teamRate(h?.gameRate)) {
    const speed = teamRate(h.gameRate);
    const note = el(intro, "small", "", speed + " median sim speed · last hour");
    note.title = "Game seconds per real second on completed plans, excluding queue time and skipped play before a save.";
  }
  const limit = data.seats?.cap;
  if ((data.queued || data.active.length) && data.seats?.reason && Number.isInteger(limit)) {
    el(intro,"p","holdNote",data.seats.reason + " · " + (limit === 0
      ? "New starts paused. Games in progress can finish."
      : "Starts limited to " + limit + " at a time."));
  }

  const cards = rows.map(row => {
    const lane = row.role + "/" + row.lane;
    const card = panels.get(lane) || document.createElement("details");
    card.lane = lane;
    const stamp = JSON.stringify(row);
    if (card.stamp !== stamp) {
      card.stamp = stamp;
      const focused = card.contains(document.activeElement);
      card.replaceChildren();
      teamDetail(card, row, data);
      if (focused) card.querySelector("summary").focus({preventScroll:true});
    }
    return card;
  });
  const keepCompare = panel.querySelector(".compareButton") === document.activeElement;
  const hadFocus = panel.contains(document.activeElement) ? document.activeElement : null;
  panel.replaceChildren(intro, ...cards);
  if (keepCompare) intro.querySelector(".compareButton")?.focus({preventScroll:true});
  if (hadFocus?.isConnected) hadFocus.focus({preventScroll:true});
  panel.scrollTop = scroll;
}
