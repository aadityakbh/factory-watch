(() => {
  "use strict";
  const nav = document.querySelector("header nav");
  if (!nav || document.getElementById("swarmTab")) return;
  const tab = document.createElement("button"),
    view = document.createElement("section");
  tab.id = "swarmTab";
  tab.textContent = "Swarm analytics";
  tab.setAttribute("aria-controls", "swarmPanel");
  nav.insertBefore(
    tab,
    nav.querySelector(".fwBack") || nav.firstChild?.nextSibling || null,
  );
  view.id = "swarmPanel";
  view.hidden = true;
  view.setAttribute("aria-label", "Swarm analytics");
  document.body.appendChild(view);
  const status = {
    passed: "Passed",
    cut: "Stopped",
    started: "Running",
    pruned: "Filtered",
    fault: "System stop",
  };
  const states = Object.keys(status);
  const dot = (k) => '<i class="sw-dot ' + k + '"></i>';
  const scope = [
    [900, "15 min"],
    [3600, "1 hour"],
    [0, "All trials"],
  ];
  const arrow =
    '<svg viewBox="0 0 16 16" width="15" height="15" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M6 3l5 5-5 5"/></svg>';
  view.innerHTML = `<div class="sw-in">
 <div class="sw-head"><div><h1>Trial log</h1><span id="swStamp">Reading game logs…</span></div>
 <div class="sw-switch" role="group" aria-label="Trial start time">${scope.map(([sec, label]) => '<button data-range="' + sec + '" aria-pressed="' + (sec === 3600) + '">' + label + "</button>").join("")}</div></div>
 <div id="swError" role="status" hidden></div>
 <div id="swContent" hidden>
 <div class="sw-counts" id="swCounts"></div>
 <div class="sw-panes">
 <div class="sw-box sw-main">
  <div class="sw-row"><h2>Trial outcomes</h2><div class="sw-legend">${states.map((k) => '<button data-filter="' + k + '" aria-pressed="false">' + dot(k) + status[k] + "</button>").join("")}</div></div>
  <div class="sw-note" id="swCaption">One square per trial, oldest first</div>
  <div id="swGrid" role="group" aria-label="Select a trial with the arrow keys"></div>
  <div id="swPath" hidden></div><div id="swReadout"></div>
 </div>
 <div class="sw-box sw-branches">
  <div class="sw-row"><h2>Trials by checkpoint</h2><div class="sw-keys"><button id="swPrev" aria-label="Older checkpoint">${arrow}</button><button id="swNext" aria-label="Newer checkpoint">${arrow}</button></div></div>
  <div id="swTree"></div>
 </div>
 <div class="sw-box sw-align"><div class="sw-row"><h2>Milestones vs Zaspar</h2><span class="sw-note">First placements · game clock</span></div>
  <div id="swAlign"></div>
 </div>
 <div class="sw-box sw-scale"><div class="sw-row"><h2>Worker throughput</h2><span class="sw-note">Same six plans</span></div><div id="swScale"></div></div>
 </div>
 <div class="sw-foot">A trial passes when it finishes the assigned moves by the target game minute. The pass rate excludes system failures, timeouts and plans filtered out before launch.</div>
 </div></div>`;
  const el = (id) => view.querySelector("#sw" + id);
  const text = (x) =>
    String(x ?? "").replace(
      /[&<>"']/g,
      (m) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[m],
    );
  const num = (x) => Number(x).toLocaleString("en-US"),
    pct = (x, y) => (y ? ((100 * x) / y).toFixed(1) + "%" : "—");
  const time = (t) =>
    new Date(t * 1000).toLocaleTimeString("en-GB", { hour12: false });
  const clock = (t) => {
    const v = Math.round(Math.abs(t) / 60);
    return (
      (v >= 3600 ? Math.floor(v / 3600) + ":" : "") +
      String(Math.floor(v / 60) % 60).padStart(2, "0") +
      ":" +
      String(v % 60).padStart(2, "0")
    );
  };

  const named = (s) => {
    const labs = /^lab-boost-(\d+)-(\d+)$/.exec(s);
    if (labs)
      return labs[1] + " packs per line · " + labs[2] + " extra per lab";
    let m = /^(engine|fuel|service)64-(\d+)-(\d+)(?:-w(\d+))?$/.exec(s);
    if (m)
      return (
        ([
          "Engines, then parts",
          "Parts before engines",
          "Coal before labs",
          "Refuel first",
          "Early pickup",
          "Refuel before labs",
        ][+m[2]] || "Engine line") +
        " · " +
        m[3] +
        " engines" +
        (m[4] ? " · " + m[4] + " workers" : "")
      );
    m = /^(\D+)(\d+)-(\d+)-(\d+)$/.exec(s);
    if (m) {
      if (m[1] === "uct")
        return "Tree search · Round " + m[3] + " · Play " + (+m[4] + 1);
      const task = {
        science: "Science",
        power: "Power",
        flow: "Oil flow",
        plastic: "Plastic",
        water: "Water",
        pipe: "Pipes",
        stock: "Stock",
        smart: "Science",
      }[m[1]];
      if (task)
        return (
          task +
          " · Plan " +
          String.fromCharCode(65 + Number(m[3])) +
          " · " +
          m[4] +
          (task === "Pipes"
            ? " crafts"
            : task === "Stock"
              ? " gears"
              : " packs")
        );
    }
    return text(
      (s || "")
        .replace(/([a-z])(\d+)/gi, "$1 $2")
        .replace(/[_-]+/g, " ")
        .replace(/^./, (a) => a.toUpperCase()),
    );
  };
  const desc = (r) => {
    if (r[2] === "started") return "Running to " + r[5] + " min";
    if (r[2] === "passed") return "Reached " + r[5] + " min";
    if (r[2] === "fault")
      return (
        {
          "command time limit": "Runner reached its 100-minute limit",
          "no new decision log": "Game stopped responding",
          "wall limit": "Simulation timed out",
          "engine failed": "Game process failed",
        }[r[9]] || "Simulation error"
      );
    if (!r[9]) return "Stopped before the target";
    const [what, item, qty] = r[9].split(":");
    const why = {
      short: "Short on",
      missing_item: "Missing",
      cannot_build: "Cannot build",
      source_empty: "Empty supply of",
      full: "No room for",
      cannot_craft: "Cannot craft",
      missing_mine_target: "Mining target gone",
      no_entity: "Missing machine",
      out_of_reach: "Out of reach",
    };
    return why[what]
      ? why[what] +
          " " +
          text((item || "").replaceAll("-", " ")) +
          (qty ? " · " + text(qty) : "")
      : text(r[9].replaceAll("_", " "));
  };
  let duration = 3600,
    filter = "",
    model = null,
    rows = [],
    index = {},
    selected = "",
    group = "",
    groups = [],
    groupRows = new Map(),
    focus = false,
    hover = "",
    timer,
    loading = false,
    gridKey = "",
    cols = 1,
    originalHash,
    former,
    visible = false,
    docWrap;
  function trace(r) {
    const wrap = el("Path");
    wrap.hidden = !focus || !r;
    if (wrap.hidden) return;
    let steps = [],
      c = r[4],
      limit = 0;
    while (c && model.sources[c] && limit++ < 50) {
      const info = model.sources[c];
      steps.unshift({ tick: info.at, id: c });
      c = index[info.parent]?.[4];
    }
    const route = model.search?.routes?.[r[0]],
      candidates = Object.keys(model.search?.routes || {});
    const children = Object.entries(model.sources).filter(
      ([id, x]) => x.parent === r[0],
    );
    const hops = steps
      .slice(-4)
      .map(
        (x) =>
          '<button data-hop="' +
          text(x.id) +
          '" ' +
          (x.id === group ? "disabled" : "") +
          ">" +
          clock(x.tick) +
          "</button>",
      );
    const label = steps.length
      ? (steps.length > 4 ? "…" : "Start") + " → " + hops.join(" → ")
      : "Start";
    const next = children.length
      ? ' <button data-hop="' +
        text(children[0][0]) +
        '">Follow branch →</button>'
      : "";
    const what = route
      ? '<div class="sw-route-line"><b>Tree search</b> · ' +
        num(model.search.modeled) +
        " routes modeled → " +
        candidates.length +
        " tested → " +
        candidates.filter((x) => index[x]?.[2] === "passed").length +
        ' passed</div><div class="sw-route-line">' +
        text(route.slice(2).join(" → ")) +
        "</div>"
      : "";
    wrap.innerHTML =
      '<div class="sw-route-line"><b>Checkpoints</b> &nbsp; ' +
      label +
      " → " +
      r[5] +
      " min target" +
      next +
      "</div>" +
      what;
  }
  function readout(r) {
    trace(r);
    if (!r) {
      el("Readout").textContent = "No trials in this time window.";
      return;
    }
    const move =
      r[6] != null ? "Move " + num(r[6] + 1) : "Target " + r[5] + " min";
    el("Readout").innerHTML =
      `<div>${dot(r[2])}<b>Trial ${num(rows.indexOf(r) + 1)}</b><span>${named(r[1])}</span><span>${status[r[2]]}</span><span class="sw-dim">${time(r[3])}</span></div><div class="sw-sub">${move}${r[7] ? " · " + clock(r[7]) + " game time" : ""}${r[8] != null ? " · " + r[8].toFixed(1) + "s real" : ""} &nbsp; / &nbsp; ${desc(r)}</div>`;
  }
  const count = (rs, k) => rs.reduce((n, r) => n + (r[2] === k ? 1 : 0), 0);
  const keyOf = (r) => r[4] || "start";
  function card(k, v, s, cl = "") {
    return (
      "<div><span>" +
      k +
      '</span><strong class="' +
      cl +
      '">' +
      v +
      "</strong><small>" +
      s +
      "</small></div>"
    );
  }
  function bars(where) {
    el(where)
      .querySelectorAll("[data-width]")
      .forEach((x) => {
        x.style.width = x.dataset.width;
      });
  }
  function details() {
    const rs = groupRows.get(group) || [],
      meta = model.sources[group];
    if (!rs.length) {
      el("Tree").innerHTML = '<p class="sw-note">No trials in this window.</p>';
      return;
    }
    const p = meta && index[meta.parent],
      passes = count(rs, "passed"),
      cuts = count(rs, "cut"),
      up = count(rs, "started"),
      skip = count(rs, "pruned");
    const reasons = {};
    for (const r of rs)
      if (r[2] === "cut") {
        const msg = desc(r).split(" · ")[0];
        reasons[msg] = (reasons[msg] || 0) + 1;
      }
    const why = Object.entries(reasons).sort((a, b) => b[1] - a[1])[0];
    const origin =
      group === "start"
        ? "Original map"
        : p
          ? "Trial at " + time(p[3])
          : "Saved trial";
    const label = meta
      ? clock(meta.at) + " · Move " + num(meta.move)
      : "From the beginning";
    const paths = states.filter(
      (k) => count(rs, k) > 0 || k === "passed" || k === "cut",
    );
    el("Tree").innerHTML =
      `<div class="sw-note">${group === "start" ? "From the start" : "Checkpoint"} · Group ${groups.indexOf(group) + 1} of ${groups.length}</div>
   <div class="sw-root"><i></i><div><b>${origin}</b><span>${label}</span></div></div>
   <div class="sw-forks">${paths
     .map((k) => {
       const n = count(rs, k);
       return (
         "<div>" +
         dot(k) +
         "<span>" +
         status[k] +
         "</span><b>" +
         num(n) +
         '</b><div class="sw-bar"><div class="' +
         k +
         '" data-width="' +
         (n / rs.length) * 100 +
         '%"></div></div></div>'
       );
     })
     .join("")}</div>
   ${why ? '<div class="sw-bottleneck"><b>Most frequent stop</b> &nbsp;' + why[0] + " · " + why[1] + " of " + cuts + "</div>" : ""}
   <div class="sw-tree-end"><span><b>${num(rs.length)}</b> ${rs.length === 1 ? "trial" : "trials"} · ${pct(passes, passes + cuts)} passed</span><button id="swIsolate">${focus ? "Show all trials" : "View branch"} ${arrow}</button></div>`;
    bars("Tree");
    el("Prev").disabled = groups.indexOf(group) === 0;
    el("Next").disabled = groups.indexOf(group) === groups.length - 1;
  }
  function layout() {
    const n = rows.length,
      w = el("Grid").clientWidth;
    if (!w || !n) return;
    const space =
      w < 600 ? 146 : Math.min(211, Math.max(123, innerHeight * 0.195));
    const step = Math.max(
      8,
      Math.min(24, Math.floor(Math.sqrt((w * space) / n))),
    );
    cols = Math.max(1, Math.floor(w / step));
    const gap = step < 13 ? 2 : step < 18 ? 3 : 4;
    el("Grid").style.cssText =
      "--cols:" + cols + ";--g:" + gap + "px;--sz:" + (w / cols - gap) + "px";
  }
  function renderGrid() {
    rows = focus ? groupRows.get(group) || [] : model.range;
    const key = rows.map((r) => r[0] + r[2]).join(",");
    if (key !== gridKey || !rows.length) {
      const oldFocus = el("Grid").contains(document.activeElement);
      el("Grid").innerHTML = rows.length
        ? rows
            .map(
              (r, i) =>
                '<button data-cell="' +
                i +
                '" class="sw-cell ' +
                r[2] +
                '" tabindex="-1" aria-label="' +
                text(r[1]) +
                " · " +
                status[r[2]] +
                " · " +
                time(r[3]) +
                '"></button>',
            )
            .join("")
        : '<p class="sw-note">No trials started here. Try a longer window.</p>';
      gridKey = key;
      layout();
      if (oldFocus)
        el("Grid").querySelector("button")?.focus({ preventScroll: true });
    }
    let pick = rows.find((r) => r[0] === selected) || rows.at(-1);
    if (pick && filter && pick[2] !== filter)
      pick = rows.findLast((r) => r[2] === filter) || pick;
    selected = pick?.[0] || "";
    const nodes = el("Grid").children;
    rows.forEach((r, i) => {
      const b = nodes[i];
      b.classList.toggle("sw-chosen", r === pick);
      b.classList.toggle("sw-fade", !!filter && r[2] !== filter);
      b.tabIndex = r === pick ? 0 : -1;
    });
    for (const b of view.querySelectorAll("[data-filter]"))
      b.setAttribute("aria-pressed", b.dataset.filter === filter);
    el("Caption").textContent =
      (focus ? "This branch · " : "") +
      (filter
        ? num(count(rows, filter)) +
          " " +
          status[filter].toLowerCase() +
          " of " +
          num(rows.length) +
          " trials"
        : "One square per trial") +
      " · Oldest first · Select a square to inspect";
    readout((hover && rows.find((r) => r[0] === hover)) || pick);
  }
  function paintFixed() {
    const a = model.alignment,
      s = model.scaling;
    if (!a?.splits?.length)
      el("Align").textContent = "Waiting for a verified run from the start.";
    else {
      const limit = Math.max(...a.splits.map((x) => Math.abs(x[1] - x[2])), 1);
      const iron =
        a.us && a.ref
          ? " · Iron output at " +
            a.minute +
            " min was " +
            pct(a.us, a.ref) +
            " of Zaspar’s"
          : "";
      el("Align").innerHTML =
        `<div class="sw-note">Longest verified test from start${iron}</div>
   <table><thead><tr><th>Milestone</th><th>Us</th><th>Zaspar</th><th>Earlier</th><th>Later</th><th>Gap</th></tr></thead><tbody>
   ${a.splits
     .map(([name, u, v]) => {
       const gap = u - v;
       return (
         "<tr><td>" +
         text(name) +
         "</td><td>" +
         clock(u) +
         "</td><td>" +
         clock(v) +
         '</td><td colspan="2"><div class="sw-mid"><i class="' +
         (gap < 0 ? "passed" : "cut") +
         '" data-width="' +
         (Math.abs(gap) / limit) * 49 +
         '%"></i></div></td><td class="' +
         (gap < 0 ? "sw-green" : "sw-orange") +
         '">' +
         clock(gap) +
         (gap < 0 ? " earlier" : gap > 0 ? " later" : " tie") +
         "</td></tr>"
       );
     })
     .join("")}</tbody></table>`;
    }
    bars("Align");
    if (!s?.valid) {
      el("Scale").textContent =
        "Waiting for matching three- and six-worker runs.";
      return;
    }
    const [p, q] = s.rows,
      top = Math.max(p.rate, q.rate);
    el("Scale").innerHTML =
      `<div class="sw-note">Completed trials per real minute, excluding queue time</div>
  <div class="sw-rate"><strong>${(q.rate / p.rate).toFixed(2)}×</strong> throughput with six workers</div>
  ${s.rows.map((r) => '<div class="sw-rate-row"><span>' + r.width + ' workers</span><div><i data-width="' + (r.rate / top) * 100 + '%"></i></div><b>' + r.rate.toFixed(2) + "</b></div>").join("")}
  <p class="sw-method">All six passed at both settings. Active time fell from ${p.seconds.toFixed(1)}s to ${q.seconds.toFixed(1)}s. ${p.total && q.total ? "With queue waits, " + p.total.toFixed(1) + "s vs " + q.total.toFixed(1) + "s." : "Queue waits are excluded."}</p>`;
  }
  function paint(reset = false) {
    if (!model) return;
    el("Content").hidden = false;
    index = Object.fromEntries(model.trials.map((r) => [r[0], r]));
    const a = (model.range = model.trials.filter(
      (r) => !duration || r[3] >= model.now - duration || r[2] === "started",
    ));
    const good = count(a, "passed"),
      dead = count(a, "cut"),
      running = count(a, "started"),
      skip = count(a, "pruned"),
      total = good + dead;
    groupRows = new Map();
    for (const r of a) {
      const k = keyOf(r);
      if (!groupRows.has(k)) groupRows.set(k, []);
      groupRows.get(k).push(r);
    }
    groups = Array.from(groupRows.keys()).sort(
      (x, y) => groupRows.get(x).at(-1)[3] - groupRows.get(y).at(-1)[3],
    );
    if (reset || !groupRows.has(group) || (!focus && !selected))
      group = groups.at(-1);
    const checkpoints = groups.filter((k) => model.sources[k]);
    const sourceCount = new Set(checkpoints.map((k) => model.sources[k].parent))
      .size;
    el("Counts").innerHTML =
      card(
        "Trials started",
        num(total + running + count(a, "fault")),
        num(total) + " scored · " + num(count(a, "fault")) + " system stops",
      ) +
      card("Passed", num(good), pct(good, total) + " of scored", "sw-green") +
      card(
        "Stopped early",
        num(dead),
        num(skip) + " filtered before launch",
        "sw-orange",
      ) +
      card(
        "Parent trials",
        num(sourceCount),
        num(checkpoints.length) + " saved checkpoints",
      ) +
      card(
        "Running now",
        running +
          (Number.isInteger(model.queued)
            ? "<em> · " + num(model.queued) + " queued</em>"
            : ""),
        '<span class="sw-workers">' +
          Array.from(
            { length: 6 },
            (_, i) => '<i class="' + (i < running ? "started" : "") + '"></i>',
          ).join("") +
          "</span>",
      );
    el("Stamp").textContent =
      "Updated " +
      time(model.now) +
      (model.unconfirmed
        ? " · " + model.unconfirmed + " unconfirmed"
        : model.unreadable
          ? " · Some logs unavailable"
          : "");
    details();
    renderGrid();
    paintFixed();
    bars("Scale");
  }
  function select(i, keyboard = false) {
    const r = rows[i];
    if (!r) return;
    hover = "";
    selected = r[0];
    group = keyOf(r);
    if (filter !== r[2]) filter = "";
    details();
    renderGrid();
    if (keyboard) el("Grid").children[i].focus({ preventScroll: true });
  }
  el("Grid").addEventListener("pointerover", (e) => {
    const r = rows[e.target.dataset.cell];
    if (r && !focus && (!filter || r[2] === filter)) {
      hover = r[0];
      readout(r);
    }
  });
  el("Grid").addEventListener("pointerleave", () => {
    hover = "";
    readout(index[selected]);
  });
  el("Grid").addEventListener("keydown", (e) => {
    const i = +e.target.dataset.cell;
    const delta = {
      ArrowLeft: -1,
      ArrowRight: 1,
      ArrowUp: -cols,
      ArrowDown: cols,
      Home: -i,
      End: rows.length - i - 1,
    }[e.key];
    if (delta != null) {
      e.preventDefault();
      e.stopPropagation();
      select(i + delta, true);
    }
  });
  view.addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b) return;
    if (b.dataset.hop) {
      const id = b.dataset.hop;
      if (!groupRows.has(id)) {
        duration = 0;
        for (const x of view.querySelectorAll("[data-range]"))
          x.setAttribute("aria-pressed", +x.dataset.range === duration);
        paint();
      }
      if (groupRows.has(id)) {
        group = id;
        focus = true;
        filter = hover = "";
        selected = groupRows.get(id).at(-1)[0];
        details();
        renderGrid();
      }
    } else if (b.dataset.range != null) {
      duration = +b.dataset.range;
      focus = false;
      filter = selected = hover = "";
      for (const x of view.querySelectorAll("[data-range]"))
        x.setAttribute("aria-pressed", x === b);
      paint(true);
    } else if (b.dataset.cell != null) select(+b.dataset.cell);
    else if (b.dataset.filter) {
      filter = filter === b.dataset.filter ? "" : b.dataset.filter;
      renderGrid();
      if (index[selected]) group = keyOf(index[selected]);
      details();
    } else if (b.id === "swPrev" || b.id === "swNext" || b.id === "swIsolate") {
      if (b.id === "swIsolate") focus = !focus;
      else
        group =
          groups[groups.indexOf(group) + (b.id === "swPrev" ? -1 : 1)] || group;
      if (b.id !== "swIsolate")
        selected = groupRows.get(group)?.at(-1)?.[0] || "";
      hover = filter = "";
      details();
      renderGrid();
    }
  });
  async function update() {
    clearTimeout(timer);
    if (!visible || loading) return;
    loading = true;
    try {
      const res = await fetch("/api/swarm", {
        cache: "no-store",
        signal: AbortSignal.timeout(model ? 12000 : 35000),
      });
      if (!res.ok) throw Error("no feed");
      const next = await res.json();
      if (!Array.isArray(next.trials)) throw Error("missing history");
      if (!visible) return;
      const follow =
        !focus &&
        !filter &&
        (!model || !selected || selected === model.range?.at(-1)?.[0]);
      for (const r of next.trials)
        if (
          r[2] === "cut" &&
          (r[10] ||
            ["no new decision log", "wall limit", "engine failed"].includes(
              r[9],
            ))
        )
          r[2] = "fault";
      model = next;
      if (follow) selected = "";
      // An explicit local queue has trial logs only. Never show the historic
      // study or reference benchmarks as if they came from this queue.
      if (model.mode === "scheduler" && page !== "log") {
        page = "log";
        lab.hidden = true;
        journal.hidden = false;
        back.textContent = "← Back to Watch";
        back.onclick = close;
        for (const node of view.querySelectorAll(".sw-align,.sw-scale"))
          node.hidden = true;
        duration = 0;
        for (const item of view.querySelectorAll("[data-range]"))
          item.setAttribute("aria-pressed", +item.dataset.range === duration);
      }
      if (page === "story") {
        journal.hidden = true;
        lab.hidden = false;
        model.range = [];
        index = Object.fromEntries(model.trials.map((r) => [r[0], r]));
        study();
      } else paint();
      el("Error").hidden = true;
    } catch (e) {
      if (page === "story")
        rs("Live").textContent = "Feed paused · Retrying the game logs…";
      el("Error").hidden = false;
      el("Error").textContent = model
        ? "Feed paused. Showing the last verified reading. Retrying…"
        : "Waiting for the game logs. Retrying…";
      console.warn("Swarm tab", e.message);
    } finally {
      loading = false;
      if (visible) timer = setTimeout(update, document.hidden ? 15000 : 3500);
    }
  }

  const lab = document.createElement("div");
  lab.id = "swStudy";
  view.prepend(lab);
  const journal = view.querySelector(".sw-in");
  journal.hidden = true;
  let page = "story",
    period = "auto",
    storyKey = "",
    picked = null,
    metric = 1,
    inspectId = "",
    lastPulse = -1e6,
    latestQueue = null,
    chartRows = [],
    chartIdx = -1;
  lab.innerHTML = `<div class="rs-shell">
 <div class="rs-meta"><strong>Live activity</strong><span id="rsLive">Connecting to the scheduler…</span><button id="rsLog">Open trial log →</button></div>
 <div id="rsClocks"></div>
 <nav class="rs-links" aria-label="Swarm sections">
   <button type="button" aria-controls="swFindings">Findings</button>
   <button type="button" aria-controls="rsPace">Production</button>
   <button type="button" aria-controls="rsTest">Route search</button>
   <button type="button" aria-controls="rsMore">Operations</button>
 </nav>
 <div id="swFindings"></div>
 <div id="rsPace"><div class="rs-load">Reading verified replays and checkpoint trials…</div></div>
 <div id="rsTest"></div><div id="rsMore"></div>
 </div>`;
  const back = document.createElement("button");
  back.id = "swReturn";
  back.textContent = "← Back to Swarm";
  journal.prepend(back);
  const rs = (k) => lab.querySelector("#rs" + k);

  // Recorded comparisons are frozen at the labelled time. Live readings below
  // continue to use the scheduler feed. Never mix totals from the two sources.
  function showFindings(host, evidence) {
    const examples = {
      "robot86-active": {
        tab: "Refill six labs",
        title: "Restocking six labs helped finish Robotics by minute 98",
        change:
          "The factory already had enough blue science. Six labs needed red and green packs to use it. The revised route added 16 actions to give each of those labs five red and five green packs.",
        result:
          "The original route was 81% through Robotics. The revised route finished it and started Modules. By then both factories were back down to two active labs.",
        left: ["Labs working", "labs_working", 11, true],
        right: ["Blue packs used", "blue_used", 262],
      },
      "lab21-reserve": {
        tab: "Make 20 more packs",
        title: "The extra 20 blue packs stayed in the machines",
        change:
          "The engineer used spare engines to make more blue science. Both routes delivered 80 packs to the labs, even though the revised factory produced 100.",
        result:
          "At minute 68 both routes had used 76 packs. By minute 72 the revised labs had used two more. Neither of those came from the 20 packs left in the machines.",
        left: ["Blue packs made", "blue_made", 100],
        right: ["Blue packs used", "blue_used", 100],
      },
      "lab21-deliver": {
        tab: "Deliver the extra packs",
        title: "The labs used eight more blue packs by minute 72",
        change:
          "Both factories made 100 blue packs. The revised engineer collected the remaining 20 from seven machines, delivered them to the labs and restocked the green science line.",
        result:
          "Five labs were running instead of two. Research into Lubricant reached 10.67% compared with 2.06%. Two things changed, so the logs cannot isolate the effect of the delivery trip alone.",
        left: ["Blue packs delivered", "blue_delivered", 100],
        right: ["Blue packs used", "blue_used", 100],
      },
      "lab106-fulltime": {
        tab: "Extend the run",
        title: "A second supply trip kept research moving",
        change:
          "The revised route restocked seven labs, fed two green science machines and queued another technology. Both factories had used the same 254 blue packs by minute 106.",
        result:
          "The revised factory finished Speed Module and started Productivity Module. The other factory was 61% through Speed Module. The revision also needed a higher command limit to run the extra steps.",
        left: ["Speed Module research", "technology_pct", 100, true],
        right: ["Green packs used", "green_used", 1600],
      },
    };
    const format = (value, key) =>
      key === "technology_pct"
        ? value.toFixed(2) + "%"
        : value.toLocaleString("en-US");
    const element = (tag, text, cls) => {
      const el = document.createElement(tag);
      if (cls) el.className = cls;
      if (text !== undefined) el.textContent = text;
      return el;
    };

    const scope = element("div", undefined, "fw-study");
    const tabs = element("div", undefined, "fw-options");
    tabs.setAttribute("aria-label", "Compare two routes from the same save");
    tabs.setAttribute("role", "group");
    const body = element("div");
    body.setAttribute("aria-live", "polite");
    scope.append(tabs, body);
    host.replaceChildren(scope);

    function chart(pair, [name, key, ceiling, earlier]) {
      const sample = earlier ? pair.earlier_sample : pair;
      const group = element("div", undefined, "fw-pair");
      const heading = element("div", undefined, "fw-measure");
      heading.append(
        element("b", name),
        element("span", "Minute " + sample.minute),
      );
      group.append(heading);
      for (const [id, label] of [
        ["before", "Original"],
        ["after", "Revised"],
      ]) {
        const value = sample[id][key];
        const row = element("div", undefined, "fw-reading fw-" + id);
        const track = element("div", undefined, "fw-track");
        track.setAttribute("aria-hidden", "true");
        if (key === "labs_working") {
          track.classList.add("fw-labs");
          for (let i = 0; i < ceiling; i++) {
            track.append(element("i", undefined, i < value ? "fw-filled" : ""));
          }
        } else {
          const fill = element("i", undefined, "fw-filled");
          fill.style.width = (100 * value) / ceiling + "%";
          track.append(fill);
        }
        const total =
          key === "labs_working"
            ? " of 11"
            : key === "blue_used"
              ? " of " + sample[id].blue_made
              : "";
        row.append(
          element("span", label),
          track,
          element("b", format(value, key) + total),
        );
        group.append(row);
      }
      return group;
    }

    function select(route) {
      const pair = evidence.comparisons.find((c) => c.after.route === route);
      const ex = examples[route];
      for (const b of tabs.children)
        b.setAttribute("aria-pressed", b.dataset.case === route);
      const charts = element("div", undefined, "fw-charts");
      charts.append(chart(pair, ex.left), chart(pair, ex.right));
      const details = element("details");
      const shared = format(pair.shared_actions_from_start);
      details.append(
        element("summary", "Check the two runs"),
        element(
          "p",
          "Both runs loaded the same save and followed the same first " +
            shared +
            " actions from the start. Each route was tested once. The bars compare the two games at the minute shown.",
        ),
        element(
          "p",
          "Original route · " +
            pair.before.route +
            "  /  Revised route · " +
            pair.after.route,
          "fw-ids",
        ),
        element("p", pair.limits),
      );
      body.replaceChildren(
        element("h2", ex.title),
        element("p", ex.change, "fw-intro"),
        charts,
        element("p", ex.result, "fw-result"),
        details,
      );
    }
    for (const [route, ex] of Object.entries(examples)) {
      const button = element("button", ex.tab);
      button.type = "button";
      button.dataset.case = route;
      button.onclick = () => select(route);
      tabs.append(button);
    }
    select("robot86-active");
  }

  const findings = lab.querySelector("#swFindings");
  findings.innerHTML = `<div class="fw-caption">Same save, two routes <span>Four recorded comparisons · Dec 22, 18:39 ET</span></div>
 <div class="fw-root"></div><div class="fw-feedback">
  <div>
    <h3>What carried over between runs?</h3>
    <p>Each game had one engineer. The next attempt could load a saved factory and reuse the part of the route that worked. The scheduler also skipped eight plans that would have repeated a known failure.</p>
  </div>
  <div>
    <h3>Did the scores change what the bot tried?</h3>
    <p>Yes. With the same map and search seed, the first six scores changed two of the next six routes. One used one extra green pack. The other tied. Both sets finished all six routes with the same best research result.</p>
  </div>
</div>
`;
  showFindings(findings.querySelector(".fw-root"), {
    as_of: "2026-12-22T18:39:00-05:00",
    design:
      "Four selected comparisons on one known practice map in Factorio 2.1.28. One run per route. Seven distinct checkpoint runs because two comparisons share lab21-reserve. Five from-start replays verify the same plans and do not increase the sample size.",
    source:
      "Recorded plans and checkpoint, decision, route, supply, machine and research logs. Run IDs join outcomes.csv and full_replay_run joins replays.csv. A null replay ID means only the checkpoint result is included.",
    units:
      "Both routes in a pair are sampled at the same game minute. Pack and plate counts are cumulative. Working labs are a point sample out of 11. Percentages apply only to the named technology. There are 60 ticks per game second. Matched ticks count identical decision records from the checkpoint through the last common action.",
    initial_save_sha256:
      "e0226f6a26cfce41daeb373fc10d72c6f82eeee2a80e3c52dc226384a8e5cf19",
    comparisons: [
      {
        question:
          "Did moving existing red and green packs help the labs use blue packs?",
        minute: 98,
        checkpoint: "checkpoint-ytubhtxt",
        checkpoint_sha256:
          "0a49b9a0e421564ed5e0804ed1f4d2255363d2acaef06a7c4fc977f3f64ae251",
        checkpoint_tick: 311879,
        actions_already_in_save: 5269,
        shared_actions_from_start: 5627,
        matched_ticks_through_shared_actions: 27962,
        last_shared_action_tick: 339841,
        before: {
          route: "robot86-pairs",
          run: "checkpoint-3jxe6eye",
          full_replay_run: null,
          recorded_to_minute: 99,
          planned_actions: 5627,
          last_action_tick: 339841,
          controller_limit_ticks: 360000,
          blue_delivered: 262,
          blue_made: 262,
          blue_used: 239,
          red_used: 1569,
          green_used: 1378,
          labs_working: 2,
          labs_total: 11,
          technology: "robotics",
          technology_pct: 81.44,
          iron_plates: 45742,
          copper_plates: 12666,
          electronic_circuits: 2830,
        },
        after: {
          route: "robot86-active",
          run: "checkpoint-egi_7sis",
          full_replay_run: "checkpoint-fmszqtlk",
          recorded_to_minute: 98,
          planned_actions: 5643,
          last_action_tick: 340017,
          controller_limit_ticks: 360000,
          blue_delivered: 262,
          blue_made: 262,
          blue_used: 254,
          red_used: 1596,
          green_used: 1405,
          labs_working: 2,
          labs_total: 11,
          technology: "modules",
          technology_pct: 14.2,
          iron_plates: 45742,
          copper_plates: 12666,
          electronic_circuits: 2830,
        },
        change:
          "The original plan ended. The revision added 16 actions to collect 30 red and 30 green packs and put five of each into six labs. The technology order stayed the same.",
        limits:
          "Both trials were sampled at minute 98. The original ran to 99 and the revision to 98. Their controllers differed only in the sampling deadline apart from the planned actions. By minute 98 only two labs were running in both trials.",
        earlier_sample: {
          minute: 95,
          before: {
            blue_made: 262,
            blue_used: 227,
            red_used: 1557,
            green_used: 1366,
            labs_working: 2,
            labs_total: 11,
            technology: "robotics",
            technology_pct: 65.44,
            iron_plates: 45742,
            copper_plates: 12666,
            electronic_circuits: 2830,
          },
          after: {
            blue_made: 262,
            blue_used: 234,
            red_used: 1567,
            green_used: 1376,
            labs_working: 8,
            labs_total: 11,
            technology: "robotics",
            technology_pct: 72.04,
            iron_plates: 45742,
            copper_plates: 12666,
            electronic_circuits: 2830,
          },
        },
      },
      {
        question:
          "Did the labs use more of the 100 blue packs already produced?",
        minute: 72,
        checkpoint: "checkpoint-k7y5pjia",
        checkpoint_sha256:
          "ed90264c0a206a73a733de5eac9ba989f10d816a6e14a9843537871a2b990ee7",
        checkpoint_tick: 76305,
        actions_already_in_save: 1731,
        shared_actions_from_start: 4645,
        matched_ticks_through_shared_actions: 165245,
        last_shared_action_tick: 241550,
        before: {
          route: "lab21-reserve",
          run: "checkpoint-5a919fm5",
          full_replay_run: "checkpoint-60320h8l",
          recorded_to_minute: 72,
          planned_actions: 4818,
          last_action_tick: 251421,
          controller_limit_ticks: 360000,
          blue_delivered: 80,
          blue_made: 100,
          blue_used: 78,
          red_used: 1258,
          green_used: 1069,
          labs_working: 2,
          labs_total: 11,
          technology: "lubricant",
          technology_pct: 2.06,
          iron_plates: 46149,
          copper_plates: 12854,
          electronic_circuits: 3063,
        },
        after: {
          route: "lab21-deliver",
          run: "checkpoint-l89joktx",
          full_replay_run: "checkpoint-36rbka79",
          recorded_to_minute: 72,
          planned_actions: 4836,
          last_action_tick: 252739,
          controller_limit_ticks: 360000,
          blue_delivered: 100,
          blue_made: 100,
          blue_used: 86,
          red_used: 1262,
          green_used: 1074,
          labs_working: 5,
          labs_total: 11,
          technology: "lubricant",
          technology_pct: 10.67,
          iron_plates: 46149,
          copper_plates: 12854,
          electronic_circuits: 3050,
        },
        change:
          "Collect the remaining 20 blue packs from seven machines and distribute them across 11 labs. Increase the final supply of belts and inserters from six to eight of each per green science assembler across seven machines. Adjust the crafting orders to supply them.",
        limits:
          "The routes used the same research queue. Both the delivery trip and green supply changed, so their separate effects are unknown. The revision produced 13 fewer electronic circuits.",
        earlier_sample: {
          minute: 68,
          before: {
            blue_made: 100,
            blue_used: 76,
            red_used: 1194,
            green_used: 1006,
            labs_working: 9,
            labs_total: 11,
            technology: "advanced-material-processing",
            technology_pct: 14.78,
            iron_plates: 42212,
            copper_plates: 11429,
            electronic_circuits: 2930,
          },
          after: {
            blue_made: 100,
            blue_used: 79,
            red_used: 1194,
            green_used: 1006,
            labs_working: 9,
            labs_total: 11,
            technology: "advanced-material-processing",
            technology_pct: 15.15,
            iron_plates: 42212,
            copper_plates: 11429,
            electronic_circuits: 2930,
          },
        },
      },
      {
        question:
          "Did another supply trip keep research moving after the 80-pack opening?",
        minute: 106,
        checkpoint: "checkpoint-l6sp3j36",
        checkpoint_sha256:
          "82d42d03272448df18cdd4fac4f3b4e7cc817d4137982fc53a3583c38f38f75b",
        checkpoint_tick: 239563,
        actions_already_in_save: 4562,
        shared_actions_from_start: 5965,
        matched_ticks_through_shared_actions: 115229,
        last_shared_action_tick: 354792,
        before: {
          route: "lab106-steam",
          run: "checkpoint-99qy9j8y",
          full_replay_run: null,
          recorded_to_minute: 106,
          planned_actions: 5965,
          last_action_tick: 354792,
          controller_limit_ticks: 360000,
          blue_delivered: 262,
          blue_made: 262,
          blue_used: 254,
          red_used: 1712,
          green_used: 1521,
          labs_working: 2,
          labs_total: 11,
          technology: "speed-module",
          technology_pct: 61.1,
          iron_plates: 58891,
          copper_plates: 15204,
          electronic_circuits: 2984,
        },
        after: {
          route: "lab106-fulltime",
          run: "checkpoint-y_d991t7",
          full_replay_run: "checkpoint-7h_jx1_p",
          recorded_to_minute: 106,
          planned_actions: 5995,
          last_action_tick: 362853,
          controller_limit_ticks: 381600,
          blue_delivered: 262,
          blue_made: 262,
          blue_used: 254,
          red_used: 1751,
          green_used: 1560,
          labs_working: 4,
          labs_total: 11,
          technology: "productivity-module",
          technology_pct: 37.83,
          iron_plates: 58891,
          copper_plates: 15204,
          electronic_circuits: 3032,
        },
        change:
          "Add 30 actions. Move 33 red and 33 green packs to seven labs in two trips, craft 48 circuits, 48 inserters and 24 batches of belts, feed two green science assemblers, and queue Productivity Module after Speed Module.",
        limits:
          "The controller limit also rose from 360,000 to 381,600 ticks. The original plan finished before the old limit. The extension needed the higher limit. Compare Speed Module at minute 102 while both routes were researching it. By 106 they were on different technologies.",
        earlier_sample: {
          minute: 102,
          before: {
            blue_made: 262,
            blue_used: 254,
            red_used: 1689,
            green_used: 1498,
            labs_working: 5,
            labs_total: 11,
            technology: "speed-module",
            technology_pct: 13.37,
            iron_plates: 57282,
            copper_plates: 14864,
            electronic_circuits: 2984,
          },
          after: {
            blue_made: 262,
            blue_used: 254,
            red_used: 1714,
            green_used: 1525,
            labs_working: 9,
            labs_total: 11,
            technology: "speed-module",
            technology_pct: 62.53,
            iron_plates: 57282,
            copper_plates: 14864,
            electronic_circuits: 3032,
          },
        },
      },
      {
        question: "Did making 20 extra blue packs immediately help research?",
        minute: 72,
        checkpoint: "checkpoint-k7y5pjia",
        checkpoint_sha256:
          "ed90264c0a206a73a733de5eac9ba989f10d816a6e14a9843537871a2b990ee7",
        checkpoint_tick: 76305,
        actions_already_in_save: 1731,
        shared_actions_from_start: 4101,
        matched_ticks_through_shared_actions: 135487,
        last_shared_action_tick: 211792,
        before: {
          route: "lab21-flow",
          run: "checkpoint-y4kqn6xu",
          full_replay_run: "checkpoint-u5vu9mod",
          recorded_to_minute: 72,
          planned_actions: 4774,
          last_action_tick: 250991,
          controller_limit_ticks: 360000,
          blue_delivered: 80,
          blue_made: 80,
          blue_used: 76,
          red_used: 1258,
          green_used: 1070,
          labs_working: 3,
          labs_total: 11,
          technology: "lubricant",
          technology_pct: 1.53,
          iron_plates: 46234,
          copper_plates: 12892,
          electronic_circuits: 3066,
        },
        after: {
          route: "lab21-reserve",
          run: "checkpoint-5a919fm5",
          full_replay_run: "checkpoint-60320h8l",
          recorded_to_minute: 72,
          planned_actions: 4818,
          last_action_tick: 251421,
          controller_limit_ticks: 360000,
          blue_delivered: 80,
          blue_made: 100,
          blue_used: 78,
          red_used: 1258,
          green_used: 1069,
          labs_working: 2,
          labs_total: 11,
          technology: "lubricant",
          technology_pct: 2.06,
          iron_plates: 46149,
          copper_plates: 12854,
          electronic_circuits: 3063,
        },
        change:
          "Use 20 spare engines, 10 sulfur and 30 more advanced circuits for another 20 blue packs. Supply the extra circuit production and keep the original blue deliveries.",
        limits:
          "Both delivered 80 packs. The extra 20 stayed in the machines, so the two additional packs used cannot be credited to delivery of those 20. The revised run made 85 fewer iron plates and 38 fewer copper plates.",
        earlier_sample: {
          minute: 68,
          before: {
            blue_made: 80,
            blue_used: 76,
            red_used: 1194,
            green_used: 1006,
            labs_working: 9,
            labs_total: 11,
            technology: "advanced-material-processing",
            technology_pct: 14.87,
            iron_plates: 42297,
            copper_plates: 11467,
            electronic_circuits: 2930,
          },
          after: {
            blue_made: 100,
            blue_used: 76,
            red_used: 1194,
            green_used: 1006,
            labs_working: 9,
            labs_total: 11,
            technology: "advanced-material-processing",
            technology_pct: 14.78,
            iron_plates: 42212,
            copper_plates: 11429,
            electronic_circuits: 2930,
          },
        },
      },
    ],
  });
  const sectionLinks = lab.querySelector(".rs-links");
  const sections = Array.from(
    sectionLinks.querySelectorAll("button"),
    (button) => [
      button,
      lab.querySelector("#" + button.getAttribute("aria-controls")),
    ],
  );
  let marked = null;
  function markSection() {
    if (!visible || page !== "story") return;
    const top =
      view.getBoundingClientRect().top + sectionLinks.offsetHeight + 14;
    const atEnd = view.scrollHeight - view.scrollTop - view.clientHeight < 3;
    const selectedLink = (
      atEnd
        ? sections.at(-1)
        : sections
            .filter(([, el]) => el.getBoundingClientRect().top <= top)
            .at(-1) || sections[0]
    )[0];
    if (marked === selectedLink) return;
    marked?.removeAttribute("aria-current");
    marked = selectedLink;
    marked.setAttribute("aria-current", "location");
  }
  view.addEventListener("scroll", markSection, { passive: true });
  sectionLinks.addEventListener("click", (event) => {
    const id = event.target.closest("button")?.getAttribute("aria-controls");
    if (!id) return;
    const target = lab.querySelector("#" + id);
    target.tabIndex = -1;
    target.focus({ preventScroll: true });
    target.scrollIntoView({ block: "start", inline: "nearest" });
  });
  function setPage(p) {
    page = p;
    lab.hidden = p !== "story";
    journal.hidden = p !== "log";
    view.scrollTop = 0;
    if (p === "log") {
      paint(true);
      requestAnimationFrame(layout);
    } else study();
  }
  back.onclick = () => setPage("story");
  rs("Log").onclick = () => setPage("log");
  const fillBars = (root) =>
    root.querySelectorAll("[data-width]").forEach((el) => {
      el.style.width = el.dataset.width;
    });
  const nf = (v) => (Number.isFinite(v) ? num(v) : "—");
  const pctl = (a, q) => {
    if (!a.length) return null;
    const s = a.slice().sort((a, b) => a - b),
      v = q * (s.length - 1),
      i = Math.floor(v);
    return +(s[i] + (s[Math.ceil(v)] - s[i]) * (v - i)).toFixed(1);
  };
  const vsTime = (t) =>
    Math.floor(t / 60) + "m " + String(t % 60).padStart(2, "0") + "s";
  const words = (s) =>
    text(
      String(s || "")
        .replace(/[-_]start$/, " · replay")
        .replace(/([a-z])(?=\d)/gi, "$1 ")
        .replace(/[-_]/g, " ")
        .replace(/^./, (a) => a.toUpperCase()),
    );
  const label = (s) =>
    ({
      "bonus41-early": "Early lab supply",
      "lab21-deliver": "Extra lab deliveries",
      "paths96-19-17": "Earlier 96-minute run",
      "uct68-1-0": "Tree search winner",
      "give70-2-1": "First blue packs",
      "lab106-fulltime": "Five boilers and two lab refills",
      "lab21-reserve": "Extra engines for the first 100 packs",
      "lab39-mid": "Earlier lab expansion",
      "lab21-flow": "Early labs and automated circuits",
      "lab106-steam": "Five boilers and continuous lab supply",
      "lab106-cycle": "Five boilers and a second furnace tour",
      "robot86-active": "Redistribute science to six idle labs",
      "scale12-clear72": "Early industry and furnace restart",
      "bridge41-pairs": "Automated iron and copper",
      "finish40-extra": "Extra lab supplies",
      "finish40-even": "Even lab supplies",
      "labs52-fast": "Faster lab deliveries",
      "paired5-late": "Five assemblers",
      blue70: "First blue science",
      "rapid-30d": "Resupply idle labs",
      tree68: "Tree search",
      "prior64-hundred-fuel70": "Earlier engines and boiler refills",
      "prior64-surge-fuel70": "Extra engines and boiler refills",
      "iron-shift-54-wave3": "Shifted deliveries and iron pickup",
      "cycle80-east": "East supply cycle",
      "cable-loop-52": "Extra copper cable",
      balanced96: "Older factory",
      "mining72-clear59": "Plastic refill and furnace restart",
      "plastic59-through": "Second plastic pickup",
      "walk41-refill60": "Supplies crafted while walking",
      "split80-staged": "Staged resupply",
    })[s] || "Verified replay";
  const icons = {
    flask:
      '<path fill="#e9f1ff" d="M12 3h8v10l8 13q1 3-2 3H6q-3 0-2-3l8-13Z"/><path fill="#3979ed" stroke="none" d="M5 26l5-8q4-2 7 0t5 0l5 8q.8 2-1.5 2h-19Q4 28 5 26Z"/><path d="M10 3h12M9 18q3-2 7 0t7 0"/><path stroke="white" stroke-width="2" d="M11 22l-2 3"/>',
    engine:
      '<path fill="#e6ebf2" d="M3 10h21v15H3zM24 14l5-3v12l-5-3zM7 6h12v4H7z"/><path d="M7 15h8M7 19h8M6 25v2m15-2v2"/><circle cx="20" cy="17" r="1.5" fill="#feae48"/>',
    chip: '<path d="M8 3v26M16 3v26M24 3v26M3 8h26M3 16h26M3 24h26"/><rect x="5" y="5" width="22" height="22" rx="4" fill="#fa806d"/><path stroke="#fff" d="M10 11h5v5h7m-12 5h6M20 9v3"/>',
    sulfur:
      '<path fill="#ffe296" d="M2 23l6-12 10-7 11 11-3 12-16 1Z"/><path d="M8 11l7 5 3-12m-3 12 11 11M15 16l-5 12m5-12 14-1" opacity=".6"/>',
    lab: '<path fill="#dbf1e7" d="M3 23a13 13 0 1 1 26 0Z"/><path d="M3 23h26v4H3zM5 15h22M16 9l-6 6 6 8 6-8Z"/><path stroke="#139577" d="M13 28h6"/>',
  };
  const icon = (k) =>
    `<svg class="rs-icon ${k}" viewBox="0 0 32 32" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round" stroke-linecap="round">${icons[k]}</svg>`;
  const txt = (x, y, t, cls = "", anchor = "start") =>
    `<text x="${x}" y="${y}" class="${cls}" text-anchor="${anchor}">${text(t)}</text>`;
  const ln = (x, y, x2, y2, cls = "grid") =>
    `<line x1="${x}" y1="${y}" x2="${x2}" y2="${y2}" class="${cls}"/>`;
  function feed(active, recent) {
    const cards = [...active, ...recent]
      .slice(0, 6)
      .map((r, i) => {
        const moving = i < active.length,
          failed =
            r.state === "fault" ||
            r.infrastructure ||
            ["no new decision log", "wall limit", "engine failed"].includes(
              r.reason,
            );
        const stage = moving
          ? r.tick
            ? clock(r.tick)
            : "Starting"
          : r.state === "passed"
            ? "Finished"
            : failed
              ? "System stop"
              : "Stopped";
        const stop = moving && r.target ? clock(r.target * 3600) : "";
        const summary =
          stage +
          (stop
            ? " / " + stop
            : moving
              ? ""
              : r.target
                ? " · " + r.target + "m"
                : "");
        const group = moving ? "Game" : "Recent";
        const slot = group + " " + (moving ? i + 1 : i - active.length + 1);
        const progress = Math.min(
          100,
          Math.max(0, ((r.tick || 0) / ((r.target || 1) * 3600)) * 100),
        );
        return `<div class="rs-slot ${moving ? "running" : r.state === "passed" ? "passed" : failed ? "fault" : "cut"}" title="${slot} · ${words(r.name)} · ${summary}"><span>${r.name ? words(r.name) : slot}</span><b>${stage}</b><small>${summary.slice(stage.length)}</small>${moving ? `<div class="meter"><i data-width="${progress}%"></i></div>` : ""}</div>`;
      })
      .join("");
    rs("Clocks").innerHTML =
      `<button id="rsWatch"><b>${active.length ? active.length + " running" : "No live games"}</b><small>Open Watch →</small></button>${cards}`;
    fillBars(rs("Clocks"));
  }
  window.addEventListener("factory-sample", (e) => {
    const s = e.detail;
    if (!visible || page !== "story" || !Array.isArray(s?.active)) return;
    lastPulse = performance.now();
    latestQueue = Number.isInteger(s.queued) ? s.queued : null;
    if (latestQueue !== null && rs("Queued"))
      rs("Queued").textContent = num(latestQueue);
    feed(s.active, s.recent || []);
  });
  function plot(points, unit) {
    const m = points.at(-1)[0],
      x = (t) => 42 + ((t - 50) * 457) / (m - 50),
      largest = Math.max(
        1,
        ...points.flatMap((q) => q.slice(1).filter(Number.isFinite)),
      ),
      cap =
        Math.ceil(largest / (largest > 800 ? 1000 : 200)) *
        (largest > 800 ? 1000 : 200),
      y = (n) => 170 - (n * 145) / cap;
    const grid = [0, 0.25, 0.5, 0.75, 1]
      .map(
        (i) =>
          ln(42, y(i * cap), 499, y(i * cap)) +
          txt(33, y(i * cap) + 4, num(i * cap), "", "end"),
      )
      .join("");
    const times = (
      m === 68
        ? [50, 54, 58, 62, 66, 68]
        : m === 70
          ? [50, 54, 58, 62, 66, 70]
          : [50, 60, 70, 80, 90].filter((q) => m - q >= 5).concat(m)
    )
      .map((i) => txt(x(i), 193, i + "m", "", "middle"))
      .join("");
    const curves = [2, 1]
      .map((i) => {
        const set = points.filter((r) => Number.isFinite(r[i])),
          value = set.at(-1)?.[i];
        if (!set.length) return "";
        const line = set
          .map((r, j) => (j ? "L" : "M") + x(r[0]) + " " + y(r[i]))
          .join(" ");
        const dots = set
          .map(
            (q) =>
              `<circle cx="${x(q[0])}" cy="${y(q[i])}" r="3.2"><title>${q[0]} min · ${i === 1 ? "Replay" : "Zaspar"} · ${nf(q[i])} ${unit}</title></circle>`,
          )
          .join("");
        return `<g class="rs-trace t${i}"><path d="${line}"/>${dots}${txt(512, y(value) + 4, nf(value) + " " + (i === 1 ? "ours" : set.at(-1)[0] === m ? "Zaspar" : "at " + set.at(-1)[0] + "m"), "trace-label")}</g>`;
      })
      .join("");
    return `<svg class="rs-svg" viewBox="0 0 626 204" role="img" aria-label="${unit} at minute ${m}. Verified replay ${nf(points.at(-1)[1])}, Zaspar ${nf(points.at(-1)[2])}.">${grid}${times}${curves}</svg>`;
  }
  function recipe(d, made) {
    const input = [
      ["engine", "Engines", d.engines, 2],
      ["chip", "Red circuits", d.red, 3],
      ["sulfur", "Sulfur", d.sulfur, 1],
    ];
    const limits = input.map((q) =>
      Number.isFinite(q[2]) ? Math.floor(q[2] / q[3]) * 2 : Infinity,
    );
    const limit = Math.min(...limits),
      items = input
        .filter((v, i) => limits[i] === limit)
        .map((q) => q[1].toLowerCase())
        .join(" and ");
    let tip = Number.isFinite(limit)
      ? `<b>${nf(limit)} packs</b> is the limit for these ingredients. The limiting inputs are ${items}.`
      : "Input totals are incomplete.";
    if (!d.blueTech)
      tip =
        "Research must unlock blue science before these ingredients can be assembled.";
    else if (limit === made && Number.isFinite(limit))
      tip = `All ${nf(made)} possible packs were made. More ${items} would be needed for another batch.`;
    else if (limit > made && Number.isFinite(limit))
      tip = `Ingredients could cover up to ${num(limit)} packs if all went to blue science. ${nf(made)} were made.`;
    const rows = input
      .map(
        ([k, n, v, q], i) =>
          `<div class="rs-item">${icon(k)}<div>${n}<small>${q} per batch</small></div><b>${nf(v)}</b></div>`,
      )
      .join("");
    const stock = Number.isFinite(d.used) ? made - d.used : null;
    return `<section class="rs-recipe"><div class="rs-kicker">Totals by game minute ${d.minute}</div><h2>Blue science ingredients and use</h2>
   <div class="rs-flow"><div>${rows}</div>
   <svg class="rs-join" viewBox="0 0 40 120" preserveAspectRatio="none" aria-hidden="true"><path d="M1 17H7Q17 17 17 27V93Q17 103 7 103H1 M1 60H37 M32 55l5 5-5 5"/></svg>
   <div class="rs-product">${icon("flask")}<b>${nf(made)}</b>packs made<small>2 per batch</small></div>
   <span class="rs-arr">→</span><div class="rs-product">${icon("lab")}<b>${nf(d.used)}</b>used by labs<small>${stock == null ? "Use unknown" : num(stock) + " unused"}</small></div></div>
   <p>${tip}</p><div class="rs-tech"><span>${d.tech && d.tech !== "-" ? words(d.tech) : d.oilBy ? "Advanced Oil complete" : "No active research"}</span><div class="meter"><i data-width="${d.oilBy && d.tech === "-" ? 100 : d.techPct}%"></i></div><b>${d.tech && d.tech !== "-" ? d.techPct + "%" : d.oilBy ? "100%" : "—"}</b></div></section>`;
  }

  const targetLabels = {
    best70: "70 min",
    best68: "68 min",
    70: "First blue · 70m",
    lab: "Idle labs · 68m",
    68: "Tree search · 68m",
    96: "Earlier · 96m",
  };
  const bestKey = () =>
    ["best70", "best68", "70", "lab", "68", "96"].find(
      (k) => model.report?.[k],
    );
  function evolution(d, unit) {
    const a = model.bench?.[d.minute];
    chartRows = (a?.rows || []).filter((q) => Number.isFinite(q[metric + 1]));
    const rows = chartRows,
      n = rows.length;
    if (!n && d.steps?.length) {
      const tech = (s) =>
        ({
          "advanced-material-processing": "Advanced materials",
          "electric-engine": "Electric engine",
        })[s] || words(s);
      const rows = d.steps
        .map(
          (q) =>
            `<tr><th scope="row"><i></i>${q.minute}m</th><td>${tech(q.tech)}</td><td>${nf(q.used)}</td><td>${nf(q.mining)}</td></tr>`,
        )
        .join("");
      return `<section class="rs-history"><div class="rs-kicker">Replay summary · ${d.minute} min</div><h2>Research after Advanced Oil</h2>
   <small>Each row shows the first minute we saw that research in progress.</small><table><thead><tr><th>Minute</th><th>Research</th><th>Blue used</th><th>Active drills</th></tr></thead><tbody>${rows}</tbody></table>
   <small>Blue packs used so far and drills mining at that minute. At ${d.minute}m, ${nf(d.mining)} drills were mining and ${nf(d.iron)} iron plates had been made.</small></section>`;
    }
    if (!n)
      return `<section><div class="rs-kicker">Replay summary · ${d.minute} min</div><h2>${label(d.route || d.name)}</h2><p>The factory produced <b>${nf(d.iron)} iron plates</b>. At minute ${d.minute}, ${nf(d.mining)} drills were mining. ${d.advancedOil ? "Advanced Oil was complete by minute " + d.oilBy + "." : ""}</p><p>Choose 68 or 70 minutes above to see the individual checkpoint trials.</p></section>`;
    const vals = rows.map((r) => r[metric + 1]);
    const top = Math.max(...vals),
      high = Math.max(10, Math.ceil(top / 10) * 10),
      x = (i) => 40 + (i * 501) / Math.max(n - 1, 1),
      y = (v) => 130 - (v * 104) / high;
    let record = -1,
      step = "",
      marks = "",
      best = 0;
    const val = (q) => q[metric + 1];
    rows.forEach((q, i) => {
      const v = val(q),
        rise = v > record;
      if (rise) {
        record = v;
        best = i;
        step += (i ? "H" + x(i) + "V" : "M" + x(i) + " ") + y(v);
      }
      marks += `<circle cx="${x(i)}" cy="${y(v)}" r="${rise ? 4.6 : n < 85 ? 3.6 : 2.8}" class="${rise ? "rs-rise" : "rs-point"}"><title>Trial ${i + 1} · ${v} ${unit}</title></circle>`;
    });
    step += "H541";
    const grid = [0, 0.5, 1]
      .map(
        (f) =>
          ln(40, y(high * f), 541, y(high * f)) +
          txt(29, y(high * f) + 4, high * f, "", "end"),
      )
      .join("");
    const axis =
      txt(40, 153, "First") +
      txt(291, 153, "Trials in order of completion", "", "middle") +
      txt(541, 153, "Latest", "", "end");
    const i = rows.findIndex((r) => r[0] === inspectId);
    const champ = rows.reduce((bestId, row, j) => {
      if (val(row) !== top) return bestId;
      const a = rows[bestId],
        aux = metric === 1 ? 3 : 2;
      return !a || row[aux] > a[aux] || (row[aux] === a[aux] && row[4] > a[4])
        ? j
        : bestId;
    }, -1);
    chartIdx = i < 0 ? (champ < 0 ? best : champ) : i;
    return `<section class="rs-evo"><div class="rs-kicker">${unit} by game minute ${d.minute}</div>
   <h2>Blue science across trials</h2>
   <div class="rs-caption"><span><i class="rs-dot"></i>${n} completed trials</span><span><i class="rs-key"></i>Best so far</span><span>Median <b>${nf(pctl(vals, 0.5))}</b></span></div>
   <svg id="rsTrend" class="rs-svg" viewBox="0 0 585 162" tabindex="0" role="slider" aria-valuemin="1" aria-valuemax="${n}" aria-valuenow="${chartIdx + 1}" aria-label="Inspect checkpoint trials using the left and right arrow keys">${grid}${axis}<path d="${step}" class="rs-progress"/>${marks}${txt(551, y(top) + 4, top, "rs-max")}<circle id="rsCursor" cx="${x(chartIdx)}" cy="${y(vals[chartIdx])}" r="7" class="rs-cursor"/></svg>
   <div class="rs-inspect"><button data-jump="-1" aria-label="Previous trial">‹</button><div id="rsFocus"></div><button data-jump="1" aria-label="Next trial">›</button></div>
   </section>`;
  }
  function inspect(i, keep = false) {
    const svg = rs("Trend"),
      n = chartRows.length;
    if (!svg || !n) return;
    chartIdx = Math.max(0, Math.min(i, n - 1));
    const a = chartRows[chartIdx],
      mark = svg.querySelectorAll("circle")[chartIdx],
      cursor = rs("Cursor");
    if (keep) inspectId = a[0];
    for (const k of ["cx", "cy"]) cursor.setAttribute(k, mark.getAttribute(k));
    const t = `${nf(a[2])} made · ${nf(a[3])} used · ${nf(a[4])} iron plates`;
    svg.setAttribute("aria-valuenow", chartIdx + 1);
    svg.setAttribute(
      "aria-valuetext",
      "Trial " + (chartIdx + 1) + " of " + n + " · " + t,
    );
    rs("Focus").innerHTML =
      `<div><b title="Trial ${chartIdx + 1} · ${t}">Trial ${chartIdx + 1} of ${n}</b><small>${a[6] ? "From " + clock(a[6]) : "Restored game"} · ${nf(a[5])} drills mining</small></div><span>${t}</span>`;
    for (const b of lab.querySelectorAll("[data-jump]"))
      b.disabled =
        chartIdx + Number(b.dataset.jump) < 0 ||
        chartIdx + Number(b.dataset.jump) >= n;
  }
  function renderPace(d, k) {
    const m = d.minute,
      used = metric === 2,
      unit = used ? "packs used" : "packs made",
      bench = model.bench?.[m] || model.bench?.["70"];
    const recorded = new Map((bench?.ref || []).map((q) => [q[0], q[2]])),
      us = new Map(d.usedSeries || []);
    const series = used
      ? d.series.map((q) => [q[0], us.get(q[0]), recorded.get(q[0])])
      : d.series;
    const [, v, ref] = series.at(-1),
      prev = series.at(-2),
      span = prev ? m - prev[0] : 0;
    const paired = Number.isFinite(ref) && Number.isFinite(v),
      gap = paired ? ref - v : null;
    const rate = (i) =>
      span && [series.at(-1)[i], prev[i]].every(Number.isFinite)
        ? +((series.at(-1)[i] - prev[i]) / span).toFixed(1)
        : null;
    const pace = rate(1),
      refRate = rate(2);
    const summary = paired
      ? (gap > 0
          ? num(gap) + " packs behind Zaspar"
          : gap < 0
            ? num(-gap) + " packs ahead of Zaspar"
            : "Tied with Zaspar") +
        (ref > 0 ? " <i>·</i> " + pct(v, ref) + " of Zaspar’s total" : "")
      : Number.isFinite(v)
        ? "No Zaspar sample at minute " + m
        : "No verified sample for this metric";
    const made = d.series.at(-1)[1],
      rt = d.route || d.name || "",
      late = (d.first ? d.first - 1 : m) * 60 - d.referenceBy;
    const options = ["best68", "best70", "long"]
      .filter((k) => model.report[k])
      .map(
        (q) =>
          `<button data-period="${q}" aria-pressed="${q === k}">${q === "long" ? "Long run · " + model.report.long.minute + "m" : targetLabels[q]}</button>`,
      )
      .join("");
    const older = ["68", "lab", "70", "extended", "96"]
      .filter((q) => model.report[q])
      .map(
        (q) =>
          `<option value="${q}" ${k === q ? "selected" : ""}>${q === "extended" ? (model.report[q].oilBy ? "Oil by " + model.report[q].oilBy + "m" : "Extended") + " · " + model.report[q].minute + "m replay" : targetLabels[q]}</option>`,
      )
      .join("");
    const best = k.startsWith("best") || k === "long";
    const t =
      k === "long"
        ? "Longest replay after Advanced Oil"
        : k === "extended"
          ? "Earliest Advanced Oil research"
          : best && d.logs === 5
            ? (used ? "Most packs used" : "Most packs made") +
              " · verified replay"
            : "Earlier replay from the start";
    const q = used
      ? model.report["topUsed" + m]
      : m === 70
        ? model.report.top70
        : m === 68
          ? model.report.top
          : null;
    const ceiling =
      q && (q[0] !== made || q[1] !== d.used)
        ? `<div class="rs-challenger"><b>Best checkpoint trial</b> &nbsp; ${nf(q[0])} made · ${nf(q[1])} used<small>Checkpoint totals can precede verification from the start.</small></div>`
        : "";
    const extended = model.report.extended;
    const history = (model.report.milestones || [])
      .slice(-5)
      .map((x) => `<span title="${label(x.route)}">${x.oilBy}m</span>`)
      .join("<i>→</i>");
    const progress = extended?.oilBy
      ? `<div class="rs-oil"><div><b>Advanced Oil research</b><small>Earliest recorded completion as routes improved</small></div><div class="rs-oil-path">${history}</div>
    ${k === "extended" || (d.route === extended.route && k === "long") ? `<span>Complete by <b>minute ${extended.oilBy}</b></span>` : `<button type="button" data-period="extended">View earliest oil research →</button>`}</div>`
      : "";
    const note =
      k === "long"
        ? `Advanced Oil complete by minute ${d.oilBy}. ${nf(made)} blue packs made and ${nf(d.used)} used by minute ${m}.`
        : used
          ? `${num(made)} made and ${nf(d.used)} used by labs. ${Number.isFinite(d.used) ? num(made - d.used) + " packs left." : ""}`
          : d.first && late > 0
            ? `First blue pack at least <b>${vsTime(late)} later</b> than Zaspar’s.`
            : d.first
              ? `First blue pack by minute ${d.first}.`
              : `No blue packs by minute ${m}.`;
    rs("Pace").innerHTML = `
   <div class="rs-bar"><h1>${icon("flask")}Blue science <span>at ${m} min</span></h1>
    <div class="rs-seg" role="group" aria-label="Replay time">${options}</div>
    ${older ? `<select aria-label="Compare other replays" id="rsEarlier"><option value="" ${best ? "selected" : ""} disabled>Other replays</option>${older}</select>` : ""}
    <div class="rs-seg rs-measure" role="group" aria-label="Measurement"><button data-metric="1" aria-pressed="${!used}">Made</button><button data-metric="2" aria-pressed="${used}">Used by labs</button></div>
   </div>
   <div class="rs-main"><section class="rs-score">
    <div class="rs-kicker">${t}</div>
    <div class="rs-numbers"><strong>${nf(v)}</strong><span>${unit}${paired ? `<small>Zaspar <b>${nf(ref)}</b></small>` : ""}</span></div>
    <div class="rs-gap">${summary}</div>
    <p><b>${label(rt)}</b> &nbsp;·&nbsp; ${note}</p>
    ${ceiling}
   </section>
   <figure><div class="rs-legend"><b>Total ${unit}</b><span><i class="rs-key us"></i>Verified replay</span><span><i class="rs-key ref"></i>Zaspar</span></div>
   ${plot(series, unit)}<figcaption>Last ${span === 1 ? "game minute" : span === 2 ? "two game minutes" : span + " game minutes"} &nbsp; <b>${nf(pace)} / min</b> in our replay${Number.isFinite(refRate) ? ` &nbsp; · &nbsp; <b>${nf(refRate)} / min</b> for Zaspar` : " · No matching reference interval"}</figcaption></figure>
   </div>
   ${progress}<div class="rs-halves">${evolution(d, unit)}${recipe(d, made)}</div>`;
    fillBars(rs("Pace"));
    inspect(chartIdx);
  }

  function choose(id) {
    const r = index[id];
    if (!r || !rs("Pick")) return;
    picked = id;
    for (const b of lab.querySelectorAll("[data-trial]"))
      b.setAttribute("aria-pressed", String(b.dataset.trial === id));
    const t = model.search.routes[id],
      name = t
        ? "Search · Round " +
          r[1].split("-")[1] +
          " · Trial " +
          (+r[1].split("-")[2] + 1)
        : "Preset · Plan " +
          String.fromCharCode(65 + Number(r[1].split("-")[1])) +
          " · " +
          r[1].split("-")[2] +
          " sets";
    rs("Pick").innerHTML =
      `<b>${name}</b> &nbsp; ${r[2] === "cut" ? "Stopped at " + clock(r[7]) + " · " + desc(r) : "Reached 68 min · " + nf(r[11]) + "% research"}<small>${t ? text(t.slice(2).join(" → ")) : "Fixed visit order"}</small>`;
  }
  function proofTest(b) {
    const all = model.trials,
      manual = all.filter(
        (r) =>
          /^science68-[0-5]-(14|16)$/.test(r[1]) &&
          r[4] === "checkpoint-y5mho2ai",
      ),
      guided = all.filter((r) => Object.hasOwn(model.search.routes, r[0]));
    const body = (
      list,
      s,
      title,
    ) => `<div class="rs-set"><div><b>${title}</b><small>${s.passed} of ${s.tests} finished</small></div>
   <div class="rs-dots">${list.map((r, i) => `<button class="rs-square ${r[2]}" data-trial="${text(r[0])}" aria-label="${title} ${i + 1} · ${status[r[2]]}" title="${title} ${i + 1} · ${status[r[2]]}">${r[2] === "cut" ? "×" : "✓"}</button>`).join("")}</div>
   <span>${nf(s.medianResearchPct)}%</span><b>${nf(s.researchPct)}%</b></div>`;
    rs("Test").innerHTML =
      `<div class="rs-kicker">Route search · Same save at ${clock(b.checkpointTick)} · Measured at ${clock(b.targetTick)}</div>
  <h2>Tree search finished ${b.search.passed} trials. Preset plans finished ${b.baseline.passed}.</h2>
  <div class="rs-testbody"><div>
   <div class="rs-set header"><span>Method</span><span>Select a trial</span><span>Median</span><span>Best</span></div>
   ${body(manual, b.baseline, "Preset")}${body(guided, b.search, "Tree search")}
   <div class="rs-caption">Red circuit research at minute 68 &nbsp; · &nbsp; ✓ Finished &nbsp; × Stopped early</div><div id="rsPick" role="status"></div>
   </div><div class="rs-find"><h3>${nf(b.search.researchPct)}% vs ${nf(b.baseline.researchPct)}% research</h3>
   <p>The best search route finished <b>${b.delta.researchPoints} percentage points</b> ahead of the best preset. We ranked finished trials by green packs used, breaking ties with iron output. The table shows research for those winners and the median across finishes.</p>
   <p>The winning route used <b>${num(b.delta.green)} more green packs</b> and made <b>${num(b.delta.iron)} more iron plates</b>. It came from the first six trials. Those results guided the next six, so this comparison alone cannot isolate the effect of feedback.</p>
   <details><summary>How we tested the routes</summary><p>The search scored ${num(b.modeled)} possible routes. The winning one supplied 19 sets per machine, visited 24 furnaces and collected engines last. ${b.fresh?.verified ? "A replay from the start matched that route." : ""}</p></details></div>
   </div>`;
    if (!picked || !index[picked])
      picked = guided.find((r) => r[1] === b.search.name)?.[0];
    choose(picked);
  }
  function crossover() {
    const data = model.report?.crossing;
    const names = ["finish40-extra", "labs52-fast"],
      lines = names.map((k) => data?.[k]);
    if (
      !lines.every(
        (line) =>
          line?.length === 3 &&
          line.every(([x, y], i) => x === 68 + i && Number.isFinite(y)),
      )
    )
      return "";
    const values = lines.map((line) => line.map((q) => q[1])),
      [a, b] = values;
    if (!(a[0] > b[0] && a[2] < b[2])) return "";
    const x = (i) => 100 + i * 158,
      y = (v) => 146 - v * 2.65;
    const graph = values
      .map(
        (r, j) =>
          `<g class="rs-trace t${j + 1}"><path d="${r.map((v, i) => (i ? "L" : "M") + x(i) + "," + y(v)).join(" ")}"/>${r.map((v, i) => `<circle cx="${x(i)}" cy="${y(v)}" r="4.3"/>`).join("")}${txt(x(0) - 10, y(r[0]) + (j ? 11 : 0), r[0], "trace-label", "end")}${txt(x(2) + 10, y(r[2]) + (j ? -1 : 10), r[2] + " used", "trace-label")}</g>`,
      )
      .join("");
    return `<div class="rs-halves rs-cross"><section><div class="rs-kicker">Early stopping · Two verified replays</div><h2>Faster deliveries pulled ahead by minute 70</h2><p>At minute 68, the faster delivery route had used <b>${a[0] - b[0]} fewer packs</b>. By minute 70 it had used <b>${b[2] - a[2]} more</b>. Stopping the slower run at minute 68 would have missed that recovery.</p></section>
   <figure><div class="rs-caption"><b>Blue packs used</b><span><i class="rs-key us"></i>Extra supplies</span><span><i class="rs-key ref"></i>Faster deliveries</span></div>
   <svg class="rs-svg" viewBox="0 0 540 171" role="img" aria-label="Extra supplies went from ${a[0]} to ${a[2]} packs used. Faster deliveries went from ${b[0]} to ${b[2]} packs used.">${[0, 1, 2].map((i) => ln(x(i), 15, x(i), 146) + txt(x(i), 165, 68 + i + "m", "", "middle")).join("")}${ln(100, 146, 416, 146)}${graph}</svg></figure></div>`;
  }

  function methods() {
    const rate = model.scaling,
      scales = rate?.valid ? rate.rows : [],
      cap = Math.max(1, ...scales.map((r) => r.total));
    rs("More").innerHTML =
      `<div class="rs-halves"><section><div class="rs-kicker">Operations · Same six plans per test</div><h2>Real time to finish six games</h2>
   ${
     scales.length >= 2
       ? `<div class="rs-caption"><span><i class="rs-key us"></i>Running time</span><span><i class="rs-key wait"></i>Queue wait</span></div>
    ${scales.map((r) => `<div class="rs-width"><b>${r.width} workers</b><div><i data-width="${(100 * r.seconds) / cap}%"></i><i data-width="${(100 * Math.max(0, r.total - r.seconds)) / cap}%"></i></div><span>${r.total.toFixed(1)}s total</span></div>`).join("")}
    <p>${scales.map((r) => `${r.width} workers ran for <b>${r.seconds.toFixed(1)}s</b> after ${Math.max(0, r.total - r.seconds).toFixed(1)}s in the queue.`).join(" ")} ${scales[1].seconds < scales[0].seconds && scales[1].total > scales[0].total ? "The longer queue outweighed the faster run in this test." : "The bars include queue time."}</p>`
       : "Waiting for both timing samples."
   }
   </section><section><div class="rs-kicker">Last 15 minutes · Real time</div><h2>What stopped a trial early?</h2><div id="rsStops"></div></section></div>
   ${crossover()}
   <details><summary>How we compare replays</summary>
   <div class="rs-notes"><p><b>Same clock, different versions.</b> These are assisted practice runs on one known map in Factorio 2.1.28. Zaspar played 2.0.77. We compare cumulative item counts at the same game minute. Zaspar’s first blue pack was recorded between 58:12 and 58:24. Our logs sample each minute, so the delay uses the last observed zero and the latest reference time. No score here certifies a record.</p>
   <p><b>Replay selection.</b> At 68 and 70 minutes the two views independently rank production and lab use. Ties use the other count, then iron. We require a replay from the original save with matching decisions, routes, supply, machines and research logs. The Advanced Oil comparison uses the first minute showing completion in each verified replay. The long run is the longest verified replay with research after Advanced Oil, starting at 80 minutes. For equal durations, we compare blue packs used and then iron. Its table shows the first sample of each new research project. An unsampled reference minute remains blank. A restored trial may still need verification. Each dot represents a successful plan with an exact game-time sample, across different starting saves, in completion order. At most the latest 500 appear. A trial with a later target can contribute an earlier measurement.</p>
   <p><b>Search and reliability.</b> The controlled test starts both methods from one identical save. Green packs used, then iron, determine the winners. The median uses completed trials. Replays on this map are dependent observations. Outcomes describe the tested plans and give no estimate of performance on unseen seeds. A timeout counts as a system stop. Worker timings include the separate queue and execution intervals.</p>
   <p><b>Research behind the view.</b> Production rates follow the measurement approach in <a href="https://papers.neurips.cc/paper_files/paper/2025/hash/75f3a62e55187bc3e5e5961fa2a46bcf-Abstract-Datasets_and_Benchmarks_Track.html" target="_blank" rel="noopener noreferrer">Factorio Learning Environment</a>. Checkpoint exploration draws on <a href="https://www.nature.com/articles/s41586-020-03157-9" target="_blank" rel="noopener noreferrer">Go-Explore</a>. Showing individual outcomes alongside winners draws on <a href="https://arxiv.org/abs/2108.13264" target="_blank" rel="noopener noreferrer">Agarwal et al. on reliable evaluation</a>. These are local experiments with their own metrics.</p></div>
   </details><div class="rs-foot">Assisted practice · One map · Game time in minutes · Zaspar 2.0.77 · Swarm 2.1.28</div>`;
  }
  function stops(all) {
    if (!rs("Stops")) return;
    const closed = all.filter(
      (r) =>
        ["cut", "passed", "fault"].includes(r[2]) &&
        r[3] + (r[8] || 0) >= model.now - 900,
    );
    const cuts = closed.filter((r) => r[2] === "cut"),
      faults = count(closed, "fault"),
      passed = count(closed, "passed");
    const by = new Map();
    cuts.forEach((r) => {
      const reason = desc(r).split(" · ")[0];
      by.set(reason, (by.get(reason) || 0) + 1);
    });
    const lead = [...by].sort((a, b) => b[1] - a[1]).slice(0, 2);
    rs("Stops").innerHTML =
      `<div class="rs-caption">${passed} passed &nbsp; · &nbsp; ${cuts.length} stopped early &nbsp; · &nbsp; ${faults} system stops</div>
   ${lead.map(([why, n]) => `<div class="rs-why"><span>${why}</span><div class="meter"><i data-width="${(n / cuts.length) * 100}%"></i></div><b>${n}</b></div>`).join("")}
   <p>${cuts.length ? "Bars show the most frequent reasons as a share of early stops. Most recent stop · " + desc(cuts.at(-1)) : "No early gameplay stops in this window."}</p>`;
  }
  function study() {
    if (!model || page !== "story") return;
    const all = model.trials,
      lastHour = all.filter((r) => r[3] + (r[8] || 0) >= model.now - 3600);
    const card = (x) => ({ name: x[1], state: x[2], target: x[5], tick: x[7] });
    if (performance.now() - lastPulse > 3000)
      feed(
        all.filter((x) => x[2] === "started").map(card),
        all
          .filter((x) => ["passed", "cut", "fault"].includes(x[2]))
          .slice(-6)
          .reverse()
          .map(card),
      );
    const pressure = {
      critical: "Memory critical · New starts on hold",
      warning: "Memory pressure · 1 game at a time",
      recovering: "Memory recovering · Gradual restart",
    }[model.pressure];
    rs("Live").innerHTML =
      (pressure
        ? '<b class="rs-limit">' + pressure + "</b> &nbsp; · &nbsp; "
        : "") +
      '<span id="rsQueued">' +
      num(
        performance.now() - lastPulse < 3000 && latestQueue !== null
          ? latestQueue
          : (model.queued ?? 0),
      ) +
      "</span> queued now   ·   Last hour   " +
      num(count(lastHour, "passed")) +
      " finished, " +
      num(count(lastHour, "cut")) +
      " stopped early, " +
      num(count(lastHour, "fault")) +
      " system stops";
    const m = model.report,
      b = m?.benchmark,
      k = m?.[period] ? period : bestKey();
    const d =
      metric === 2 && k?.startsWith("best")
        ? m[k.replace("best", "bestUsed")] || m[k]
        : m?.[k];
    if (!d) {
      rs("Pace").textContent =
        "Waiting for a verified replay and reference data.";
      storyKey = "";
      return;
    }
    const key = JSON.stringify([
      k,
      metric,
      d,
      model.bench?.[d.minute]?.rows,
      m.top,
      m.top70,
      m.topUsed68,
      m.topUsed70,
      m.milestones,
      m.best68?.route,
      m.best70?.route,
      m.extended?.route,
      m.long?.minute,
      m.long?.route,
    ]);
    if (key !== storyKey) {
      const active = document.activeElement,
        id = active?.id,
        prior = rs("Pace").contains(active);
      renderPace(d, k);
      storyKey = key;
      if (prior) {
        const next = id
          ? document.getElementById(id)
          : active.dataset.period
            ? lab.querySelector('[data-period="' + active.dataset.period + '"]')
            : active.dataset.metric
              ? lab.querySelector(
                  '[data-metric="' + active.dataset.metric + '"]',
                )
              : null;
        next?.focus({ preventScroll: true });
      }
    }
    const detail = JSON.stringify([b, model.scaling, m.crossing]);
    if (detail !== rs("Test").dataset.version) {
      if (b?.available) proofTest(b);
      else rs("Test").textContent = "Controlled test awaiting matched logs.";
      methods();
      rs("Test").dataset.version = detail;
    }
    stops(all);
    fillBars(rs("More"));
    markSection();
  }
  function onPlot(e) {
    const svg = e.target.closest("#rsTrend");
    if (!svg || !chartRows.length) return;
    const box = svg.getBoundingClientRect();
    inspect(
      Math.round(
        ((((e.clientX - box.left) * 585) / box.width - 40) / 501) *
          (chartRows.length - 1),
      ),
      e.type === "click",
    );
  }
  lab.addEventListener("pointermove", onPlot);
  lab.addEventListener("keydown", (e) => {
    if (e.target.id !== "rsTrend") return;
    const i = {
      ArrowLeft: chartIdx - 1,
      ArrowRight: chartIdx + 1,
      Home: 0,
      End: chartRows.length - 1,
    }[e.key];
    if (i != null) {
      e.preventDefault();
      e.stopPropagation();
      inspect(i, true);
    }
  });
  lab.addEventListener("change", (e) => {
    if (e.target.id === "rsEarlier") {
      period = e.target.value;
      inspectId = "";
      study();
    }
  });
  lab.addEventListener("click", (e) => {
    if (e.target.closest("#rsTrend")) {
      onPlot(e);
      return;
    }
    const b = e.target.closest("button");
    if (!b) return;
    if (b.id === "rsWatch") {
      nav.querySelector("#home").click();
      return;
    }
    if (b.dataset.period) {
      period = b.dataset.period;
      inspectId = "";
      study();
    }
    if (b.dataset.metric) {
      metric = +b.dataset.metric;
      inspectId = "";
      study();
    }
    if (b.dataset.jump) inspect(chartIdx + Number(b.dataset.jump), true);
    if (b.dataset.trial) choose(b.dataset.trial);
  });

  function size() {
    if (visible) {
      view.style.top =
        document.querySelector("header").getBoundingClientRect().bottom + "px";
      layout();
    }
  }
  function show() {
    if (visible) return;
    visible = true;
    view.hidden = false;
    page = "log";
    journal.hidden = false;
    lab.hidden = true;
    if (model?.mode !== "scheduler") page = "story";
    if (model?.mode === "scheduler") paint(true);
    originalHash = location.hash === "#swarm" ? "#live" : location.hash;
    former = nav.querySelector("button.active");
    former?.classList.remove("active");
    former?.removeAttribute("aria-current");
    tab.classList.add("active");
    tab.setAttribute("aria-current", "page");
    docWrap = document.querySelector("body > .wrap");
    if (docWrap) docWrap.inert = true;
    if (location.hash !== "#swarm")
      history.replaceState(history.state, "", "#swarm");
    size();
    if (model && page === "story") study();
    update();
  }
  function close() {
    if (!visible) return;
    visible = false;
    clearTimeout(timer);
    view.hidden = true;
    tab.classList.remove("active");
    tab.removeAttribute("aria-current");
    former?.classList.add("active");
    former?.setAttribute("aria-current", "page");
    if (docWrap) docWrap.inert = false;
    if (location.hash === "#swarm")
      history.replaceState(
        history.state,
        "",
        location.pathname + location.search + originalHash,
      );
  }
  tab.addEventListener("click", () => (visible ? close() : show()));
  nav.addEventListener(
    "click",
    (e) => {
      if (e.target.closest("button") !== tab && e.target.closest("button"))
        close();
    },
    true,
  );
  window.addEventListener("resize", size);
  window.addEventListener("hashchange", () =>
    location.hash === "#swarm" ? show() : close(),
  );
  document.addEventListener("keydown", (e) => {
    if (visible && e.key === "Escape") {
      close();
      former?.focus();
    }
  });
  if (location.hash === "#swarm") show();
})();
