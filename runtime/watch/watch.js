"use strict";
const el = (id) => document.getElementById(id);
const text = (id, str) => {
  el(id).textContent = str;
};
const format = (n) => n.toLocaleString("en-US");
function clock(seconds) {
  const n = Math.max(0, Math.floor(seconds));
  const fields = [Math.floor(n / 60) % 60, n % 60];
  if (n >= 3600) fields.unshift(Math.floor(n / 3600));
  return fields.map((v) => String(v).padStart(2, "0")).join(":");
}
function node(name, label, style) {
  const element = document.createElement(name);
  if (label !== undefined) element.textContent = label;
  if (style) element.className = style;
  return element;
}
const metrics = {
  "copper-plate": "Copper plates",
  "steel-plate": "Steel plates",
  "burner-mining-drill": "Fuel drills",
  "electric-mining-drill": "Electric drills",
  "stone-furnace": "Stone furnaces",
  "lab": "Labs",
  "assembling-machine-1": "Assemblers Mk 1",
};
for (const [key, name] of Object.entries(metrics)) {
  const box = node("div", name),
    n = node("b", "–");
  n.id = key;
  box.prepend(n);
  el("materials").append(box);
}
["Red", "Green", "Blue", "Purple", "Yellow"].forEach((name, i) => {
  const box = node("div"),
    title = node("span", name),
    n = node("b", "–");
  n.id = "science" + i;
  title.prepend(node("i", "", name.toLowerCase()));
  box.append(title, n);
  el("packs").append(box);
});

function graph(history, current) {
  const start = history[0];
  const span = Math.max(0.01, current.game - start.game);
  const value = (row) => row.made["iron-plate"];
  const scale = Math.max(1, ...history.map(value));
  const points = history.map((row) => [
    ((600 * (row.game - start.game)) / span).toFixed(2),
    (123 - (117 * value(row)) / scale).toFixed(2),
  ]);
  const path = "M" + points.join(" L");
  el("line").setAttribute("d", path);
  el("area").setAttribute(
    "d",
    path + " L" + points[points.length - 1][0] + " 123 L0 123 Z",
  );
  text("from", clock(start.game));
  text("to", clock(current.game));
  const previous = history
    .slice()
    .reverse()
    .find((row) => current.game - row.game >= 60);
  text(
    "gain",
    previous
      ? Math.round(
          (60 * (value(current) - value(previous))) / (current.game - previous.game),
        ) + " per game min · trailing ~60s"
      : "Measuring first minute",
  );
}

const seen = new Map();
let previousStart = Infinity;
function drawJobs(rows) {
  const panel = el("jobs");
  const keys = new Set();
  // Rebuild when seeking backwards so older receipts enter in their proper order.
  if (rows.length && rows[0].t < previousStart && seen.size) {
    panel.replaceChildren();
    seen.clear();
  }
  previousStart = rows.length ? rows[0].t : Infinity;
  rows.forEach((job) => {
    const key = JSON.stringify(job);
    keys.add(key);
    if (seen.has(key)) return;
    const details = node("details"),
      summary = node("summary");
    const steps = job.steps;
    let preview = steps[0] || "No step results";
    if (job.count > 1) preview += " + " + (job.count - 1) + " more";
    summary.append(
      node("time", clock(job.t)),
      node("strong", job.action),
      node("em", job.ok ? "OK" : "Check", job.ok ? "ok" : "check"),
      node("span", preview),
    );
    const list = node("ol");
    steps.forEach((step) => list.append(node("li", step || "No details")));
    if (job.count > steps.length) list.append(node("li", "Remaining steps omitted"));
    if (!steps.length) list.append(node("li", "No step results available"));
    details.append(summary, list);
    seen.set(key, details);
    panel.prepend(details);
  });
  for (const [key, details] of seen) {
    if (!keys.has(key)) {
      details.remove();
      seen.delete(key);
    }
  }
  text("count", rows.length + " recent");
}

let data,
  cursor = 0,
  playing = false,
  lastTime = 0;
function warn(message) {
  text("notice", message);
  el("notice").hidden = !message;
}
function render() {
  const sample = data.example;
  const history = data.samples.filter((s, i) => i === 0 || s.t <= cursor);
  const s = history[history.length - 1];
  const age = Math.floor(Date.now() / 1000 - data.sampled);
  const stale = !sample && data.state === "running" && age > 10;
  text(
    "source",
    sample ? "Recorded sample · 104" : stale ? "Stale data" : "Run log · " + data.state,
  );
  el("source").classList.toggle(
    "running",
    !sample && !stale && data.state === "running" && !!s,
  );
  warn(
    stale
      ? "Last observation " + age + " seconds ago. Showing the last recorded state."
      : "",
  );
  if (!s) {
    warn(
      "Waiting for the first observation. Any counters still visible are from an earlier update.",
    );
    return;
  }
  text("title", sample ? "Zaspar map · agent practice" : "One engineer, one rocket");
  text(
    "summary",
    sample
      ? "Opening excerpt on migrated terrain. No launch in this recording."
      : s.launched
        ? "Launch and finish recorded in this sample. No record verdict."
        : "No confirmed launch in this sample.",
  );
  text("wall", s.setup ? "Elapsed incl. setup" : "Player elapsed");
  text("elapsed", clock(s.elapsed));
  text("game", clock(s.game));
  text("plates", format(s.made["iron-plate"]));
  text("silos", format(s.made["rocket-silo"]));
  text("parts", format(s.made["rocket-part"]));
  Object.keys(metrics).forEach((key) => text(key, format(s.made[key])));
  s.science.forEach(([made, used], i) =>
    text("science" + i, format(made) + " / " + format(used)),
  );
  graph(history, s);
  drawJobs(data.jobs.filter((j) => j.t <= cursor).slice(-40));
  if (sample) {
    el("seek").value = cursor;
    el("seek").setAttribute("aria-valuetext", clock(cursor));
    text("play", playing ? "Pause" : cursor >= +el("seek").max ? "Replay" : "Play");
  }
}
function tick() {
  if (!playing || document.hidden) return;
  const now = performance.now();
  cursor = Math.min(
    +el("seek").max,
    cursor + ((now - lastTime) * +el("rate").value) / 1000,
  );
  lastTime = now;
  if (cursor >= +el("seek").max) playing = false;
  render();
}
el("play").onclick = () => {
  if (cursor >= +el("seek").max) cursor = 0;
  playing = !playing;
  lastTime = performance.now();
  render();
};
el("seek").oninput = () => {
  playing = false;
  cursor = +el("seek").value;
  render();
};
el("end").onclick = () => {
  playing = false;
  cursor = +el("seek").max;
  render();
};
document.addEventListener("visibilitychange", () => {
  lastTime = performance.now();
});
async function load() {
  if (document.hidden) {
    setTimeout(load, 2000);
    return;
  }
  try {
    const response = await fetch("/data", { cache: "no-store" });
    const next = await response.json();
    if (!response.ok || next.error) throw Error();
    data = next;
    if (data.example) {
      el("player").hidden = false;
      el("seek").max = data.samples[data.samples.length - 1].t;
      cursor = 85;
      playing = true;
      lastTime = performance.now();
      render();
      setInterval(tick, 125);
      return;
    }
    cursor = Infinity;
    render();
  } catch {
    warn("No update received. Check the server and run files. Retrying in two seconds.");
    text("source", "Disconnected");
    el("source").classList.remove("running");
  }
  setTimeout(load, 2000);
}
load();
