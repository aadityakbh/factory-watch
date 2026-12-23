const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const source = fs.readFileSync(path.join(__dirname, "pace.inc.js"), "utf8");

// Exercise the actual header renderer with a fresh feed and a minimal DOM.
function header(changes = {}, stale = false) {
  const nodes = {};
  function el(parentElement) {
    const node = {
      parentElement, dataset: {}, classList: { toggle() {} }, before() {},
      set id(key) { nodes[key] = this; },
    };
    parentElement.firstChild ??= node;
    parentElement.lastChild = node;
    return node;
  }
  el({}).id = "sync";
  const snapshot = {
    active: [], queued: 0, benchmarkTick: 426719,
    race: {wins: 1, finishTick: 18295630, hour: {passed: 16, cut: 3, total: 19}},
    ...changes,
  };
  const context = {
    snapshot, stale, entries: Array(6), RECORD_DATA: {}, speedChaptersBar() {},
    el, btn: el, $: id => nodes[id], document: {querySelector: () => ({})},
    label(node, text) { node.text = text; },
    compare() {}, amount: String, time: String,
    clock: seconds => [seconds / 3600, seconds / 60 % 60, seconds % 60]
      .map(x => String(Math.floor(x)).padStart(2, "0")).join(":"),
  };
  vm.runInNewContext(source + "\nraceBar(); raceBar();", context);
  const cells = Object.keys(nodes).filter(id => id.startsWith("metric-")).map(id => nodes[id]);
  assert.equal(cells.length, 6);
  return {
    status: nodes.sync.text,
    values: Object.fromEntries(cells.map(c => [c.firstChild.text, c.lastChild.text])),
  };
}

test("idle Watch keeps the full practice win separate from the record clock", () => {
  const {status, values} = header();
  assert.equal(status, "Queue empty");
  assert.deepEqual(values, {
    "Live games": "0 live · 6 past", Queued: "0 games", "Finished · last hour": "16 tests",
    "Rockets by target": "0", "Practice wins": "1 · 84:42:07.17", "Record target · Zaspar": "01:58:32",
  });
});

test("capacity zero holds new starts even while an active game can finish", () => {
  const waiting = {queued: 2, seats: {cap: 0, reason: "Rapid swap writes"}};
  assert.equal(header(waiting).status, "New starts held · Rapid swap writes");
  const live = header({...waiting, active: [{}]});
  assert.equal(live.status, "New starts held · Rapid swap writes");
  assert.equal(live.values["Live games"], "1 live · 5 past");
  assert.equal(live.values.Queued, "2 games");
  assert.equal(header({queued: 1}).status, "Waiting to start");
  assert.equal(header({active: [{}]}).status, "Running");
  assert.equal(header(waiting, true).status, "Offline · last readings");
});

test("rocket evidence uses exact ticks and never counts checkpoint finishes", () => {
  const rockets = race => header({race}).values["Rockets by target"];
  assert.equal(rockets({wins: 1, finishTick: 426719}), "1");
  assert.equal(rockets({wins: 1, finishTick: 426720}), "0");
  assert.equal(rockets({wins: 2, finishTick: 426718}), "≥1");
  assert.equal(rockets({wins: 0, endings: 17, watchEndings: 4}), "—");
  assert.equal(rockets({wins: 1}), "—");
  const missing = header({benchmarkTick: null}).values;
  assert.equal(missing["Rockets by target"], "—");
  assert.equal(missing["Record target · Zaspar"], "—");
});

test("show the verified route separately from a saved-game proposal", () => {
  const plan = {route: "test", next: "Supply the labs", owners: {Player: "Play"},
    verified: {minutes: 240, parts: 0, name: "from-start"}};
  const {values} = header({launchPlan: plan});
  assert.equal(values["Rocket parts · 240m"], "0 / 100");
  assert.equal(values["Practice wins"], "1 · 84:42:07.17");
  assert.equal(values["Rockets by target"], "0");
});
