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
  assert.equal(live.status, "1 live · Starts held · Rapid swap writes");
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

test("public game updates keep author context, deduplicate and distinguish an interruption", () => {
  const script = fs.readFileSync(path.join(__dirname, "watch-chat.inc.js"), "utf8");
  const room = {inGame: () => "2:00", stopLabel: () => "Action blocked",
    why: () => "No iron plate to collect"};
  vm.runInNewContext(script, room);
  const plan = {id: "shared", author: "Player", text: "Refill", at: 12};
  const rows = room.gamePosts({
    board: [plan, plan],
    ideas: [{id: "shared", run: "relay", at: 10, body: "Try coal", step: 5}],
    recent: [{ended: 14, state: "cut", name: "relay", infrastructure: true}],
  });
  assert.equal(rows.length, 3);
  assert.equal(rows[0].author, "Ideas");
  assert.equal(rows[0].step, 5);
  assert.equal(rows[1], plan);
  assert.equal(rows[2].kind, "Game log");
  assert.match(rows[2].text, /unscored/);
  const results = room.gamePosts({recent: [{ended: 16, verifiedFromStart: true}]});
  assert.match(results[0].text, /verified from the opening/);
  const [cut] = room.gamePosts({recent: [{ended: 18, state: "cut", reason: "source_empty:iron-plate",
    stats: {PurpleMade: 129, Purple: 125, Yellow: 0, Parts: 0}}]});
  assert.match(cut.text, /No iron plate to collect · 125 purple used · 0 yellow used · 0 rocket parts/);
  assert.doesNotMatch(cut.text, /source_empty/);
});

test("a late result distinguishes packs made from packs used and physical parts", () => {
  const room = {amount: String, stale: false};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, "pace-card.inc.js"), "utf8"), room);
  const result = stats => room.activity({state: "passed", stats});
  assert.equal(result({PurpleMade: 3, Purple: 0}), "3 purple made");
  assert.equal(result({PurpleMade: 99, Purple: 69, Parts: 0}), "69 purple used");
  assert.equal(result({YellowMade: 6, Yellow: 0, Purple: 99}), "99 purple used");
  assert.equal(result({Yellow: 6, Parts: 1}), "1 rocket part");
});

test("late research uses the technology reading, independently of consumed packs", () => {
  const room = {amount: String, compact: s => s.replaceAll("-", " ")};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, "pace-card.inc.js"), "utf8"), room);
  const r = {
    research: "productivity-module-3", progress: 0.8146638888777954,
    state: "cut", stats: {Purple: 245, PurpleMade: 249, Yellow: 0, Parts: 0},
    labSnapshot: {working: 3, total: 21},
  };
  const data = room.researchReading(r);
  assert.equal(data.title, "Productivity module 3");
  assert.equal(data.pack, "245 purple used");
  assert.equal(data.first.text, "81.5%");
  assert.equal(data.first.fraction, r.progress);
  assert.equal(data.second.text, "3 / 21");
  assert.equal(room.researchPercent(0.629999999995), "63%");
  assert.equal(room.researchPercent(0.999999), "99.9%");
  assert.equal(room.researchPercent(1), "100%");
  assert.equal(room.researchReading({...r, progress: null}).first.name, "Drills mining");
  assert.equal(room.researchReading({...r, labSnapshot: null}).second.text, "—");
  for (const n of [69, 99, 189, 300]) {
    const row = {...r, stats: {Purple: n}};
    assert.equal(room.researchReading(row).pack, n + " purple used");
  }
  for (const skip of [{infrastructure: true}, {type: "Guest"}, {continuous: true},
    {stats: {Purple: 0, PurpleMade: 6}}, {stats: {Purple: 189, Parts: 1}}])
    assert.equal(room.researchReading({...r, ...skip}), null);
});
