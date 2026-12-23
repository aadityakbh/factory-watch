(() => {
  "use strict";
  const id = (x) => document.getElementById(x);
  const num = (n) => Number(n).toLocaleString("en-US");
  const clock = (s) =>
    [Math.floor(s / 3600), Math.floor(s / 60) % 60, Math.floor(s) % 60]
      .map((q) => String(q).padStart(2, "0"))
      .join(":");
  const el = (tag, cn, text) => {
    const node = document.createElement(tag);
    node.className = cn || "";
    if (text != null) node.textContent = text;
    return node;
  };
  const put = (p, ...nodes) => {
    p.append(...nodes);
    return p;
  };

  const title = id("title"),
    totals = id("total"),
    slots = id("slots"),
    foot = id("foot");
  const status = id("status"),
    batch = id("batch"),
    tick = id("tick"),
    play = id("play");
  let focus = null,
    data = null,
    timer = null;

  // Only show facts observed by the selected map tick. A cut's earlier supply
  // reading is unavailable as an endpoint and must never become its score.
  function at(run, t) {
    const history = run.events.filter((e) => e.tick <= t);
    const row = history.at(-1);
    const supply = run.measurement;
    const ended =
      run.state === "cut" ? t >= run.events.at(-1).tick : t >= data.target;
    const measured =
      ended && run.state === "passed" && supply?.tick === data.target;
    return {
      ...row,
      name: run.name,
      route: run.route,
      tick: ended && run.state === "cut" ? row.tick : t,
      last: row?.tick,
      state: ended ? (measured ? "Passed" : "Stopped") : "Replay",
      trail: history.map((e) => e.coords),
      action: row?.action || "Restored checkpoint",
      greenUsed: measured ? supply.green_used : null,
      stats: measured
        ? {
            Iron: supply.iron,
            Engines: supply.engines,
          }
        : {},
      research: measured ? supply.research : null,
      progress: measured ? supply.research_progress : null,
      sample: measured ? supply.tick : null,
    };
  }

  // Cumulative green science consumption in the reference replay, at minute 68.
  const zaspar = { tick: 68 * 3600, greenUsed: 2570 };
  function greenComparison(r) {
    const count = r.greenUsed;
    const paired =
      r.sample === zaspar.tick && Number.isFinite(count) && count >= 0;
    const pace = el("div", "fwPace");
    const track = el("div", "fwTrack");
    if (!paired)
      return put(
        pace,
        el("span", "", "Green packs · No minute 68 comparison"),
        track,
      );

    const ratio = count / zaspar.greenUsed;
    pace.dataset.band =
      ratio >= 1
        ? "aqua"
        : ratio >= 0.85
          ? "amber"
          : ratio >= 0.5
            ? "orange"
            : "coral";
    const bar = el("div");
    bar.style.width = Math.min(100, 100 * ratio) + "%";
    const diff = count - zaspar.greenUsed;
    const gap = el(
      "b",
      "",
      diff === 0
        ? "Even"
        : num(Math.abs(diff)) + (diff > 0 ? " more" : " fewer"),
    );
    const label = el("span", "", "Green used vs Zaspar · 68 min");
    const totals = el(
      "span",
      "",
      num(count) + " / " + num(zaspar.greenUsed) + " ",
    );
    return put(
      pace,
      put(el("div", "fwPaceLine"), label, put(totals, gap)),
      put(track, bar),
    );
  }

  function card(r) {
    const node = el("article", "fwCard"),
      name = el("h2", "", r.name);
    const meta = el(
      "small",
      "fwMeta",
      r.route
        ? r.route[0] + " inputs per assembler · " + r.route[1] + " furnaces"
        : "One-engineer output",
    );
    const select = el("button", "fwFocus", focus ? "All games" : "Focus");
    select.onclick = () => {
      focus = focus ? null : r.name;
      paint();
    };
    node.append(
      put(el("section", "fwCardHead"), put(el("div"), meta, name), select),
    );
    const t = el("b", "fwTime", r.tick ? clock(r.tick / 60) : "Waiting…");
    const state = r.state || (r.tick ? "Observed" : "No logs");
    const style =
      state === "Passed" ? "fwPass" : state === "Stopped" ? "fwStop" : "";
    const rt = put(
      el("div", "fwReal"),
      el("span", "", "Status"),
      el("b", style, state),
    );
    node.append(
      put(
        el("section", "fwLine"),
        put(el("div"), el("span", "", "Game time"), t),
        rt,
      ),
    );
    if (data.target) {
      const meter = el("progress");
      meter.max = data.target - data.start;
      meter.value = r.tick - data.start;
      meter.setAttribute("aria-label", "Time since checkpoint");
      node.append(meter);
    }
    const msg =
      r.step != null
        ? "Step " + num(r.step) + "  ·  " + r.action + "  /  " + r.phase
        : r.action;
    node.append(el("p", "fwMove", msg));
    if (r.reason) node.append(el("p", "fwReason", r.reason));
    if (r.coords?.length === 2) {
      const map = el("canvas", "fwRoute");
      map.width = 1000;
      map.height = 220;
      map.setAttribute("aria-label", "Recent engineer positions");
      const ctx = map.getContext("2d"),
        [x, y] = r.coords;
      const scale = Math.min(
        100,
        ...r.trail.map(([a, b]) =>
          Math.min(
            470 / (Math.abs(a - x) || 0.1),
            90 / (Math.abs(b - y) || 0.1),
          ),
        ),
      );
      ctx.strokeStyle = "#233341";
      ctx.lineWidth = 1;
      for (let i = 0; i < 1000; i += 40) {
        ctx.beginPath();
        ctx.moveTo(i, 0);
        ctx.lineTo(i, 220);
        ctx.stroke();
      }
      for (let i = 0; i < 220; i += 40) {
        ctx.beginPath();
        ctx.moveTo(0, i);
        ctx.lineTo(1000, i);
        ctx.stroke();
      }
      ctx.beginPath();
      ctx.strokeStyle = "#6bcbef";
      ctx.lineWidth = 5;
      for (const [a, b] of r.trail)
        ctx.lineTo(500 + (a - x) * scale, 111 + (b - y) * scale);
      ctx.stroke();
      ctx.beginPath();
      ctx.fillStyle = "#62efb4";
      ctx.arc(500, 111, 9, 0, 2 * Math.PI);
      ctx.fill();
      ctx.fillStyle = "#c4d6e4";
      ctx.font = "28px ui-monospace, monospace";
      ctx.fillText("x " + x.toFixed(1) + "   y " + y.toFixed(1), 20, 200);
      node.append(map);
    }
    const stats = el("section", "fwStats");
    for (const [k, v] of Object.entries(r.stats || {})) {
      stats.append(put(el("div"), el("span", "", k), el("b", "", num(v))));
    }
    if (stats.childElementCount) node.append(stats);
    if (data.mode === "recorded") node.append(greenComparison(r));

    const parts = [];
    if (r.research && r.research !== "-" && r.progress != null)
      parts.push(
        r.research.replaceAll("-", " ") +
          " " +
          (100 * r.progress).toFixed(2) +
          "%",
      );
    if (r.sample) parts.push("Sample " + clock(r.sample / 60));
    if (r.last) parts.push("Last action " + clock(r.last / 60));
    if (r.frame) parts.push("Frame " + clock(r.frame / 60));
    node.append(
      el("small", "fwMeta", parts.join("  ·  ") || "Waiting for first sample"),
    );
    if (focus && r.route)
      node.append(el("p", "fwMove", "Plan · " + r.route.slice(2).join(" → ")));
    return node;
  }

  function paint() {
    if (!data) return;
    const rows =
      data.mode === "recorded"
        ? data.batches[batch.value].map((run) => at(run, +tick.value))
        : data.lanes;
    const shown = focus ? rows.filter((r) => r.name === focus) : rows;
    slots.className = "fwGrid fwN" + shown.length;
    slots.replaceChildren(...shown.map(card));
    totals.textContent = shown.length + " of " + rows.length + " shown";
    id("clock").textContent = clock(tick.value / 60);
  }

  function pause() {
    clearInterval(timer);
    timer = null;
    play.textContent = "Play";
  }
  play.onclick = () => {
    if (timer) {
      pause();
      return;
    }
    if (+tick.value >= data.target) tick.value = data.start;
    play.textContent = "Pause";
    timer = setInterval(() => {
      tick.value = Math.min(data.target, +tick.value + 120);
      paint();
      if (+tick.value === data.target) pause();
    }, 100);
  };
  batch.onchange = () => {
    focus = null;
    paint();
  };
  tick.oninput = () => {
    pause();
    paint();
  };
  id("end").onclick = () => {
    pause();
    tick.value = data.target;
    paint();
  };
  id("home").onclick = () => {
    focus = null;
    paint();
  };

  async function refresh() {
    try {
      const res = await fetch("/api/live-only", {
        cache: "no-store",
        signal: AbortSignal.timeout(5000),
      });
      if (!res.ok) throw Error("Unavailable");
      data = await res.json();
      if (data.mode === "recorded") {
        title.textContent = "Checkpoint replays";
        status.textContent = "Recorded · " + data.version;
        id("detail").textContent =
          "Follow the same checkpoint to minute 68. Passing means the planned actions finished. A stopped run freezes at its last action.";
        for (const group of Object.keys(data.batches))
          batch.append(el("option", "", group));
        tick.min = data.start;
        tick.max = data.target;
        tick.value = data.target;
        id("controls").hidden = false;
        foot.textContent =
          "Playback at 20× game speed. Each line connects recorded positions between actions. Scales vary by card. Totals appear only at the minute 68 sample.";
        paint();
        return;
      }
      title.textContent = "Observed folders";
      status.textContent = "Read only";
      id("detail").textContent = data.lanes.length
        ? "Each card shows the latest logs in a configured folder. Finished or inactive folders remain visible."
        : "Open Swarm analytics to inspect the scheduler. Add --run-dir to watch an experiment here.";
      foot.textContent =
        "Checked " +
        new Date().toLocaleTimeString() +
        " · Trails connect sampled decision frames. Scales vary by card.";
      paint();
    } catch (e) {
      slots.replaceChildren();
      totals.textContent = "Reconnecting";
      status.textContent = "Unavailable";
      foot.textContent = "Unable to read game status. Retrying automatically.";
    }
    setTimeout(refresh, 1000);
  }
  refresh();
})();
