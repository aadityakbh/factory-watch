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

function drawGameChat() {
  const arena = $("arena");
  if (!arena) return;
  let room = $("watchRoom");
  if (!room) {
    room = el(arena, "aside", "watchRoom");
    room.id = "watchRoom";
    room.setAttribute("aria-label", "Live chat");
    const head = el(room, "div", "roomHead");
    mountTeam(room, head);
    room.lamp = el(head, "span");
    room.status = el(room, "section", "roomStatus");
    room.current = el(room.status, "b");
    room.queue = el(room.status, "span");
    room.detail = el(room.status, "span");
    room.roster = el(room.status, "div", "teamQuick");
    room.report = el(room, "section", "teamReport");
    room.report.id = "teamReport";
    room.report.tabIndex = 0;
    room.report.setAttribute("aria-label", "Team results and games");
    room.feed = el(room, "div", "roomFeed");
    room.feed.tabIndex = 0;
    room.feed.setAttribute("role", "log");
    room.feed.setAttribute("aria-label", "Published game updates");
    room.back = btn(room, "roomLatest", "Latest ↓", () => {
      room.feed.scrollTop = room.feed.scrollHeight;
      room.back.hidden = true;
    });
    room.back.hidden = true;
    room.feed.onscroll = () => {
      if (room.feed.scrollHeight - room.feed.clientHeight - room.feed.scrollTop < 30)
        room.back.hidden = true;
    };
    room.replays = el(room, "div", "roomReplays");
    if (location.hash === "#live-chat")
      requestAnimationFrame(() => room.scrollIntoView({block: "nearest"}));
  }
  const status = roomStatus(snapshot, stale);
  room.dataset.live = String(!stale && snapshot.active.length > 0);
  label(room.lamp, status.lamp);
  label(room.current, status.current);
  room.queue.hidden = !status.queue;
  label(room.queue, status.queue);
  room.queue.title = stale ? "" : (snapshot.pendingNames || []).join(" · ");
  label(room.detail, status.detail);
  drawTeam(room, snapshot, stale);
  const current = gamePosts(snapshot);
  if (!room.results) room.results = new Map();
  for (const post of current) {
    if (post.kind === "Game log" && post.id?.startsWith("engine-")) room.results.set(post.id, post);
  }
  const keep = [...room.results.values()].sort((a, b) => b.at - a.at).slice(0, 60);
  room.results = new Map(keep.map(x => [x.id, x]));
  const rows = current.filter(x => !room.results.has(x.id)).concat(keep)
    .sort((a,b) => a.at - b.at).slice(-60);
  const key = JSON.stringify(rows);
  if (room.posts !== key) {
    const feed = room.feed;
    const stick = !room.posts || feed.scrollHeight - feed.clientHeight - feed.scrollTop < 35;
    const anchor = !stick && [...feed.children].find(x => x.offsetTop + x.offsetHeight > feed.scrollTop + feed.offsetTop);
    const before = anchor && anchor.getBoundingClientRect().top;
    const top = feed.scrollTop;
    room.posts = key;
    const previous = new Map([...feed.children].map(x => [x.postId, x]));
    const items = [];
    if (!rows.length) items.push(el(feed, "p", "emptyRoom", "Waiting for published game updates."));
    for (const post of rows) {
      const postId = [post.author,post.kind,post.id].join("/");
      const old = previous.get(postId);
      const value = JSON.stringify(post);
      if (old && old.postValue === value) {
        items.push(old);
        continue;
      }
      const row = el(feed, "div", "roomPost");
      items.push(row);
      row.postId = postId;
      row.postValue = value;
      const meta = el(row, "div", "postMeta");
      const by = el(meta, "b", "", post.author);
      by.dataset.role = post.author;
      if (post.kind) el(meta, "span", "", post.kind);
      const stamp = el(meta, "time", "", time(post.at));
      stamp.title = new Date(post.at * 1000).toLocaleString();
      if (post.title) el(row, "strong", "", post.title);
      el(row, "p", "", post.text);
      if (post.case) {
        const ref = el(row, "small", "", post.case + (post.step == null ? "" : " · Step " + post.step));
        ref.title = post.source || post.case;
      }
    }
    const visible = new Set(items);
    for (const node of [...feed.children]) if (!visible.has(node)) node.remove();
    items.forEach((node,i) => {
      if (feed.children[i] !== node) feed.insertBefore(node, feed.children[i] || null);
    });
    if (stick) feed.scrollTop = feed.scrollHeight;
    else if (anchor && visible.has(anchor)) feed.scrollTop += anchor.getBoundingClientRect().top - before;
    else feed.scrollTop = top;
    room.back.hidden = stick;
    if (stick) requestAnimationFrame(() => { feed.scrollTop = feed.scrollHeight; });
  }
  const recent = entries.map(d => d.liveRow).filter(r => r.ended).slice(0, 3);
  const ids = recent.map(trialKey).join("|");
  if (room.ids !== ids) {
    room.ids = ids;
    room.replays.replaceChildren();
    if (recent.length) el(room.replays, "small", "", "Recent replays");
    for (const r of recent) {
      const id = trialKey(r);
      const replay = btn(room.replays, "roomReplay", "", () => chatReplay(id));
      el(replay, "span", "", "↻ " + r.name);
      el(replay, "time", "", inGame(r.tick));
      replay.title = "Replay recorded actions for " + r.name;
    }
  }
}
