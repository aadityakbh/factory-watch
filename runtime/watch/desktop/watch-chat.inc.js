// Only strategy updates published for this dashboard. No access to private chats.
function gamePosts(data) {
  const posts = new Map();
  for (const item of data.board || []) {
    if (item.id && item.author && item.text) posts.set("team-" + item.id, item);
  }
  for (const item of data.ideas || []) {
    posts.set("idea-" + item.id, {
      author: "Ideas", at: item.at, case: item.run, kind: item.kind, id: item.id,
      title: item.title, text: item.body, step: item.step, source: item.source,
    });
  }
  // Keep each engine receipt distinct even when several finish between polls.
  for (const finished of data.recent || []) {
    if (!finished?.ended) continue;
    const id = "engine-" + (finished.trialId || finished.key ||
      String(finished.name) + "-" + finished.ended);
    const outcome = finished.infrastructure ? "The engine stopped. This trial is unscored." :
      finished.state === "cut" ? stopLabel(finished) + " · " + why(finished) :
      finished.verifiedFromStart ? "Replay verified from the opening." :
      finished.startTick > 751 ? "Checkpoint test done" : "Orders completed";
    const s = finished.stats || {};
    const report = [inGame(finished.tick), outcome];
    const same = finished.scale?.at(-1);
    if (!finished.infrastructure && !finished.continuous && finished.type !== "Guest" &&
        same?.minute > 0 && same.minute * 3600 === finished.tick) {
      const metric = [["blueUsed", "blue used"], ["greenUsed", "green used"], ["iron", "iron plates"]]
        .find(([k]) => Number.isSafeInteger(same.us?.[k]) && Number.isSafeInteger(scaleData[same.minute]?.[k]) && scaleData[same.minute][k] > 0);
      if (metric) {
        const [k, unit] = metric;
        report.push(unit + " " + amount(same.us[k]) + " vs JeHor " + amount(scaleData[same.minute][k]));
      }
    }
    if (!finished.infrastructure && (s.PurpleMade || s.Yellow || s.Parts || s.RocketFuel)) {
      if (finished.research === "rocket-silo" && Number.isFinite(finished.progress) &&
          finished.progress >= 0 && finished.progress <= 1) {
        report.push("Silo research " + researchPercent(finished.progress));
        if (Number.isInteger(s.Yellow)) report.push(s.Yellow + " yellow used");
      } else if (Number.isSafeInteger(s.RocketFuel) && s.RocketFuel > 0) {
        report.push(s.RocketFuel + " rocket fuel made");
      } else if (finished.research === "rocket-fuel" && Number.isFinite(finished.progress) &&
          finished.progress >= 0 && finished.progress <= 1) {
        report.push("Fuel research " + researchPercent(finished.progress));
      } else {
        if (Number.isInteger(s.Purple)) report.push(s.Purple + " purple used");
        if (Number.isInteger(s.Yellow)) report.push(s.Yellow + " yellow used");
      }
      if (Number.isInteger(s.Parts)) report.push(s.Parts + (s.Parts === 1 ? " rocket part" : " rocket parts"));
    }
    posts.set(id, {id, author: "Watch", at: finished.ended, kind: "Game log",
      case: finished.name, text: report.join(" · ")});
  }
  return [...posts.values()].filter(r => Number.isFinite(r.at))
    .sort((a,b) => a.at - b.at).slice(-60);
}

function chatReplay(id) {
  const c = currentTrials().find(c => c.d.id === id);
  if (!c || c.d.liveRow.state === "running") return;
  c.pick.value = String(replayRate(c.d, 150));
  c.pick.onchange();
  c.node.scrollIntoView({ block: "nearest" });
}

function roomStatus(data, offline) {
  const last = data.recent[0], first = data.active[0];
  const waiting = data.queued || 0, name = data.pendingNames?.[0];
  const held = waiting && data.seats?.cap === 0;
  const reason = held ? data.seats.reason || "New starts held" : "";
  const elapsed = Math.floor((data.now - last?.ended) / 60);
  const ago = elapsed >= 60 ? Math.floor(elapsed / 60) + "h ago" : elapsed > 0 ? elapsed + "m ago" : "";
  const result = last ? last.infrastructure ? "interrupted" : last.state === "cut" ? stopLabel(last)
    : last.verifiedFromStart ? "verified" : "orders completed" : "";
  const detail = last ? ["Last", last.name, result, ago].filter(Boolean).join(" · ") : "Waiting for a result";
  if (offline) return {lamp: "Offline", current: "Last reading", queue: "", detail};
  const queued = name ? [name, waiting > 1 ? "+" + (waiting - 1) : ""].filter(Boolean).join(" ")
    : waiting + " queued";
  if (first) return {
    lamp: data.active.length + " live",
    current: first.name + " · " + (first.tick ? inGame(first.tick) : "Starting"),
    queue: waiting ? [name ? "Queued · " + queued : queued, reason].filter(Boolean).join(" · ") : "",
    detail,
  };
  if (data.saveActivity) return {lamp: "Save", current: data.saveActivity,
    queue: waiting ? (name ? "Queued · " + queued : queued) : "", detail};
  if (waiting) return {lamp: "Waiting", current: name ? "Queued · " + queued : queued,
    queue: reason || "Waiting for a slot", detail};
  return {lamp: "Idle", current: "No game running · Queue empty", queue: "", detail};
}

// Editorial notes come from the team's public feed. Machine receipts and
// individual move reports stay available in Game log without entering chat.
function strategyPosts(view) {
  const rows = Array.isArray(view?.strategy?.messages) ? view.strategy.messages : [];
  const byId = new Map();
  for (const item of rows) {
    if (!item || item.kind !== "race" || !Number.isFinite(item.at) || typeof item.author !== "string" ||
        typeof item.text !== "string" || !item.text.trim()) continue;
    const id = item.id || JSON.stringify([item.author,item.at,item.text]);
    byId.set(id,{...item,id});
  }
  return [...byId.values()].sort((a,b) => b.at - a.at).slice(0,30);
}

function strategyRace(view) {
  const st = view?.strategy;
  const valid = n => Number.isSafeInteger(n) && n >= 0;
  const sample = scaleData[102];
  const target = st?.reference?.blue ?? sample?.blueUsed;
  if (!valid(target) || !target || (st && st.clock !== 102)) return null;
  const records = Array.isArray(view?.clock102) ? view.clock102 : [];
  const receipts = new Map(records.filter(r => r && r.minutes === 102 && r.through >= 102 &&
    r.plan && r.decisions > 0 && valid(r.blueUsed) && valid(r.parts)).map(r => [r.name,r]));
  const points = Array.isArray(st?.series) ? st.series : [...receipts.values()].map(x =>
    ({case:x.name, proof:"replay", parts:x.parts,blue:x.blueUsed,iron:x.iron,mining:x.mining}));
  const plans = new Set();
  const series = points.filter(row => {
    const replay = receipts.get(row?.case);
    if (!replay || row.proof !== "replay" || row.blue !== replay.blueUsed ||
        row.parts !== replay.parts || plans.has(replay.plan)) return false;
    plans.add(replay.plan);
    return true;
  }).sort((a,b) => (a.at || 0) - (b.at || 0));
  const focus = series.find(r => r.case === view.paceSource);
  if (!focus) return null;
  const start = series.find(p => p.case === st?.baseline?.case) || series[0];
  const gap = target - start.blue;
  const change = gap > 0 ? Math.round((focus.blue - start.blue) / gap * 1000) / 10 : null;
  const parts = st?.reference?.parts ?? sample?.parts;
  return {focus,series,start,target,change,parts:valid(parts) ? parts : null};
}

function drawStrategy(room, view) {
  const brief = room.story;
  const strategy = view?.strategy;
  const key = JSON.stringify([strategy?.verdict,strategy?.decision,strategy?.series,strategy?.reference,
    strategy?.clock,strategy?.baseline,view?.paceSource,view?.clock102,view?.next]);
  if (room.storyKey === key) return;
  room.storyKey = key;
  const focusButton = document.activeElement === brief.querySelector(".compareButton");
  brief.replaceChildren();
  if (!view) {
    el(brief,"p","","Waiting for a fresh strategy report.");
    return;
  }
  const race = strategyRace(view);
  if (race) {
    const {focus,series,start,target,parts,change} = race;
    const caption = el(brief,"div","strategyHeading");
    el(caption,"span","","Verified from start");
    el(caption,"b","","102 min");
    const verdict = strategy?.verdict;
    const repeated = focus.parts === 0 && parts === 91 && verdict === "No rocket parts by minute 102. JeHor had 91.";
    if (verdict && !repeated) el(brief,"div","strategyVerdict",verdict);
    const score = el(brief,"div","strategyScore");
    if (verdict) score.title = verdict;
    el(score,"b","","Rocket parts");
    el(score,"strong","",amount(focus.parts));
    if (parts !== null) el(score,"span","","vs JeHor " + amount(parts));
    const trend = el(brief,"div","blueTrend");
    el(trend,"b","","Blue science used");
    el(trend,"span","","JeHor " + amount(target));
    const focusAt = series.indexOf(focus);
    const points = series.slice(series.indexOf(start) + 1,focusAt).slice(-2);
    const line = el(brief,"div","blueSteps");
    for (const point of [...new Set([start,...points,focus])]) {
      if (line.children.length) el(line,"span","","→");
      const value = el(line,"b","",amount(point.blue));
      value.title = point.title || point.case;
    }
    const track = el(brief,"div","researchTrack");
    track.setAttribute("role","img");
    track.setAttribute("aria-label",amount(focus.blue) + " blue packs used. JeHor used " + amount(target));
    const base = Math.min(focus.blue,start.blue,target);
    el(track,"i").style.width = 100 * base / target + "%";
    el(track,"i").style.width = 100 * (Math.min(focus.blue,target) - base) / target + "%";
    if (start !== focus && change !== null) {
      const label = change >= 0 ? " of the blue science gap closed" : " wider science gap";
      const text = el(brief,"small","gapClosed",Math.abs(change) + "%" + label);
      text.title = "Change in blue science used since " + start.case +
        ", divided by the initial gap of " + amount(target - start.blue) + " packs. This does not predict a finish time.";
    }
    const prior = series[focusAt - 1];
    if (prior && [prior.iron,focus.iron,prior.mining,focus.mining].every(Number.isSafeInteger)) {
      const iron = focus.iron - prior.iron;
      const text = (iron >= 0 ? "+" : "−") + amount(Math.abs(iron)) + " iron";
      const trade = el(brief,"div","tradeoff");
      el(trade,"small","","Since the run that used " + amount(prior.blue) + " packs");
      el(trade,"div","",text + " · Drills mining " + prior.mining + " → " + focus.mining);
      trade.title = (prior.title || prior.case) + " → " + (focus.title || focus.case);
    }
  } else if (strategy?.verdict) el(brief,"b","",strategy.verdict);
  else el(brief,"b","","Waiting for matched replays at 102 minutes.");
  const decision = strategy?.decision || view.next;
  if (decision) {
    const p = el(brief,"p","strategyDecision");
    el(p,"b","","Next test ");
    el(p,"span","",decision);
  }
  replayComparison(brief,room,view);
  if (focusButton) brief.querySelector(".compareButton")?.focus({preventScroll:true});
}

function drawPosts(room, rows, log) {
  const feed = room.feed;
  const key = JSON.stringify([log,rows]);
  if (room.posts === key) return;
  const scroller = room.discussion;
  const nearTop = scroller.scrollTop < 24;
  const anchor = !nearTop && [...feed.children].find(x =>
    x.getBoundingClientRect().bottom > scroller.getBoundingClientRect().top);
  const before = anchor && anchor.getBoundingClientRect().top;
  room.posts = key;
  const previous = new Map([...feed.children].map(x => [x.postId,x]));
  const items = [];
  for (const post of rows) {
    const id = [post.author,post.kind,post.id].join("/");
    const old = previous.get(id);
    const value = JSON.stringify(post);
    if (old && old.postValue === value) {
      items.push(old);
      continue;
    }
    const row = document.createElement("div");
    row.className = "roomPost";
    row.postId = id;
    row.postValue = value;
    items.push(row);
    const meta = el(row,"div","postMeta");
    el(meta,"b","",post.author).dataset.role = post.author;
    if (log && post.kind) el(meta,"span","",post.kind);
    const stamp = el(meta,"time","",time(post.at));
    stamp.title = new Date(post.at * 1000).toLocaleString();
    if (post.title) el(row,"strong","",post.title);
    el(row,"p","",post.text);
    if (log && post.case) {
      const ref = el(row,"small","",post.case + (post.step == null ? "" : " · Step " + post.step));
      ref.title = post.source || post.case;
    } else if (post.case) row.title = post.case;
  }
  if (!items.length) items.push(el(feed,"p","emptyRoom",log ?
    "Waiting for recorded game updates." : "No new team commentary yet."));
  feed.replaceChildren(...items);
  if (nearTop) scroller.scrollTop = 0;
  else if (anchor?.isConnected) scroller.scrollTop += anchor.getBoundingClientRect().top - before;
}

function drawGameChat() {
  const arena = $("arena");
  if (!arena) return;
  let room = $("watchRoom");
  if (!room) {
    room = el(arena,"aside","watchRoom");
    room.id = "watchRoom";
    room.setAttribute("aria-label","Strategy and team activity");
    const head = el(room,"div","roomHead");
    mountTeam(room,head);
    room.lamp = el(head,"span");
    room.report = el(room,"section","teamReport");
    room.report.id = "teamReport";
    room.report.tabIndex = 0;
    room.report.setAttribute("aria-label","Team activity and game capacity");
    room.discussion = el(room,"div","discussion");
    room.discussion.id = "discussion";
    room.discussion.tabIndex = 0;
    room.story = el(room.discussion,"section","strategyBrief");
    room.status = el(room.discussion,"section","roomStatus");
    room.current = el(room.status,"b");
    room.queue = el(room.status,"span");
    room.detail = el(room.status,"span");
    room.feed = el(room.discussion,"div","roomFeed");
    room.feed.setAttribute("role","log");
    room.replays = el(room,"details","recentShelf");
    room.shelf = el(room.replays,"summary","","Recent replays");
    room.links = el(room.replays,"div","roomReplays");
    room.results = new Map();
    if (location.hash === "#live-chat" || location.hash === "#team")
      requestAnimationFrame(() => room.scrollIntoView({block:"nearest"}));
  }
  const status = roomStatus(snapshot,stale);
  room.dataset.live = String(!stale && snapshot.active.length > 0);
  label(room.lamp,status.lamp);
  label(room.current,status.current);
  room.queue.hidden = !status.queue;
  label(room.queue,status.queue);
  label(room.detail,status.detail);
  drawTeam(room,snapshot,stale);
  const current = gamePosts(snapshot);
  for (const post of current) {
    if (post.kind === "Game log" && post.id?.startsWith("engine-")) room.results.set(post.id,post);
  }
  const keep = [...room.results.values()].sort((a,b) => b.at - a.at).slice(0,60);
  room.results = new Map(keep.map(x => [x.id,x]));
  if (room.mode === "team") return;
  const log = room.mode === "log";
  const view = teamRows(snapshot,stale).length ? snapshot.agentView : null;
  if (!log) drawStrategy(room,view);
  if (room.lastMode !== room.mode) {
    room.discussion.scrollTop = 0;
    room.feed.setAttribute("aria-label",log ? "Game receipts" : "Team strategy commentary");
    room.lastMode = room.mode;
  }
  const rows = log ? current.filter(x => !room.results.has(x.id)).concat(keep)
    .sort((a,b) => b.at - a.at).slice(0,60) : strategyPosts(view);
  drawPosts(room,rows,log);
  const recent = entries.map(d => d.liveRow).filter(r => r.ended).slice(0,3);
  room.replays.hidden = !recent.length;
  const ids = recent.map(trialKey).join("|");
  if (room.ids !== ids) {
    room.ids = ids;
    room.links.replaceChildren();
    for (const r of recent) {
      const id = trialKey(r);
      const replay = btn(room.links,"roomReplay","",() => chatReplay(id));
      el(replay,"span","","↻ " + r.name);
      el(replay,"time","",inGame(r.tick));
      replay.title = "Replay recorded actions for " + r.name;
    }
  }
}
