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
  const finished = data.recent?.[0];
  if (finished?.ended) {
    const outcome = finished.infrastructure ? "The engine stopped. This trial is unscored." :
      finished.state === "cut" ? "Stopped · " + (finished.reason || "unfinished action") :
      finished.verifiedFromStart ? "Replay verified from the opening." :
      finished.startTick > 751 ? "Completed the orders from a saved game." : "Completed the assigned orders.";
    const s = finished.stats || {};
    const report = [inGame(finished.tick), outcome];
    if (!finished.infrastructure && (s.PurpleMade || s.Yellow || s.Parts)) {
      if (Number.isInteger(s.Purple)) report.push(s.Purple + " purple used");
      if (Number.isInteger(s.Yellow)) report.push(s.Yellow + " yellow used");
      if (Number.isInteger(s.Parts)) report.push(s.Parts + (s.Parts === 1 ? " rocket part" : " rocket parts"));
    }
    posts.set("last-result", {author: "Watch", at: finished.ended, kind: "Game log",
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

function drawGameChat() {
  const arena = $("arena");
  if (!arena) return;
  let room = $("watchRoom");
  if (!room) {
    room = el(arena, "aside", "watchRoom");
    room.id = "watchRoom";
    room.setAttribute("aria-label", "Live chat");
    const head = el(room, "div", "roomHead");
    el(head, "strong", "", "Live chat");
    room.lamp = el(head, "span");
    room.status = el(room, "section", "roomStatus");
    room.current = el(room.status, "b");
    room.queue = el(room.status, "span");
    room.detail = el(room.status, "span");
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
  const first = snapshot.active[0], last = snapshot.recent[0];
  const waiting = snapshot.queued || 0;
  const held = snapshot.seats?.cap === 0;
  room.dataset.live = String(Boolean(first && !stale));
  label(room.lamp, stale ? "Offline" : first ? snapshot.active.length + " live" : waiting ? "Waiting" : "Idle");
  label(room.current, stale ? "Last reading" :
    first ? first.name + " · " + (first.tick ? inGame(first.tick) : "Starting") :
    waiting ? waiting + " queued · " + (held ? "starts held" : "awaiting a slot") : "No game running");
  const pending = snapshot.pendingNames || [];
  room.queue.hidden = stale || !waiting || (!first && !pending.length);
  label(room.queue, (first ? waiting + " queued" + (held ? " · starts held" : "") : "Queued") +
    (pending.length ? " · " + pending[0] : ""));
  room.queue.title = pending.join(" · ");
  const result = last ? last.infrastructure ? "interrupted" :
    last.state === "cut" ? stopLabel(last) : last.verifiedFromStart ? "verified" : "orders completed" : "";
  label(room.detail, last ? "Last · " + last.name + " · " + result : "Waiting for a result");
  const rows = gamePosts(snapshot);
  const key = JSON.stringify(rows);
  if (room.posts !== key) {
    const feed = room.feed;
    const stick = !room.posts || feed.scrollHeight - feed.clientHeight - feed.scrollTop < 35;
    const top = feed.scrollTop;
    room.posts = key;
    const group = document.createDocumentFragment();
    if (!rows.length) el(group, "p", "emptyRoom", "Waiting for published game updates.");
    for (const post of rows) {
      const row = el(group, "div", "roomPost");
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
    feed.replaceChildren(group);
    feed.scrollTop = stick ? feed.scrollHeight : top;
    room.back.hidden = stick;
    if (stick) requestAnimationFrame(() => { feed.scrollTop = feed.scrollHeight; });
  }
  const recent = snapshot.recent.slice(0, 3);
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
