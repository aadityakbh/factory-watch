const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const source = fs.readFileSync(path.join(__dirname, "pace.inc.js"), "utf8") +
  "\n" + fs.readFileSync(path.join(__dirname, "team-view.inc.js"), "utf8");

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
    "Wins vs JeHor · game": "0", "Practice wins": "1 · 84:42:07.17", "JeHor · real time": "01:42:41",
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
  const rockets = race => header({race}).values["Wins vs JeHor · game"];
  assert.equal(rockets({wins: 1, finishTick: 369615}), "1");
  assert.equal(rockets({wins: 1, finishTick: 369616}), "0");
  assert.equal(rockets({wins: 2, finishTick: 369614}), "≥1");
  assert.equal(rockets({wins: 0, endings: 17, watchEndings: 4}), "—");
  assert.equal(rockets({wins: 1}), "—");
  const missing = header({benchmarkTick: null}).values;
  assert.equal(missing["Wins vs JeHor · game"], "0");
  assert.equal(missing["JeHor · real time"], "01:42:41");
});

test("show the verified route separately from a saved-game proposal", () => {
  const plan = {route: "test", next: "Supply the labs", owners: {Player: "Play"},
    verified: {minutes: 240, parts: 0, name: "from-start"}};
  const {values} = header({launchPlan: plan});
  assert.equal(values["Rocket parts · 240m"], "0 / 100");
  assert.equal(values["Practice wins"], "1 · 84:42:07.17");
  assert.equal(values["Wins vs JeHor · game"], "0");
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

test("each reported result stays attributed to its own game, even on simultaneous finishes", () => {
  const room = {stale:false, amount: String, inGame: t => String(t) + " ticks", compact: s => s};
  for (const file of ["pace-card.inc.js", "watch-chat.inc.js"])
    vm.runInNewContext(fs.readFileSync(path.join(__dirname, file), "utf8"), room);
  const a = {ended: 91, name: "research", state:"passed", trialId:"v1", tick:900,
    research:"rocket-fuel", progress:.26451, stats:{Purple:602, PurpleMade:609, BlueUsed:2135, Parts:0}};
  const b = {...a, name:"fuel", trialId:"v2", research:"concrete",stats:{...a.stats, RocketFuel:15}};
  const rows = room.gamePosts({benchmarkTick:750,recent:[a,b,b]});
  assert.equal(rows.length,2);
  assert.equal(rows[0].case,"research");
  assert.match(rows[0].text,/Fuel research 26.5%/);
  assert.equal(rows[1].case,"fuel");
  assert.match(rows[1].text,/15 rocket fuel made · 0 rocket parts/);
  assert.equal(room.researchReading(a).pack, "2135 blue used");
  assert.equal(room.researchReading(b).pack, "15 rocket fuel");
  assert.equal(room.activity(b),"15 rocket fuel made");
});

test("the right rail only compares a finish with a matching reference minute", () => {
  const room={inGame:String, amount:String,scaleData:{54:{greenUsed:1490}}};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,"watch-chat.inc.js"),"utf8"),room);
  const result={ended:177,name:"a",trialId:"a",state:"passed",tick:54*3600,
    scale:[{minute:54, us:{iron:37720,greenUsed:1008}, zaspar:{iron:97754,greenUsed:1441}}]};
  const text=x=>room.gamePosts({recent:[x]})[0].text;
  assert.match(text(result),/green used 1008 vs JeHor 1490/);
  assert.doesNotMatch(text({...result,tick:55*3600}),/JeHor/);
  assert.doesNotMatch(text({...result,infrastructure:true}),/JeHor/);
  assert.doesNotMatch(text({...result,type:"Guest"}),/JeHor/);
});

test("waiting, playing and offline are distinct even with a memory hold", () => {
  const script = fs.readFileSync(path.join(__dirname, "watch-chat.inc.js"), "utf8");
  const room = {inGame: () => "1:05"};
  vm.runInNewContext(script, room);
  const data = {
    active: [], queued: 2, pendingNames: ["waves", "guard"], now: 320,
    recent: [{name: "mine", ended: 140, state: "passed"}],
    seats: {cap: 0, reason: "High load and low RAM"},
  };
  const delayed = room.roomStatus(data, false);
  assert.equal(delayed.lamp, "Waiting");
  assert.equal(delayed.current, "Queued · waves +1");
  assert.equal(delayed.queue, data.seats.reason);
  assert.match(delayed.detail, /mine · orders completed · 3m ago/);
  assert.equal(room.roomStatus({...data, queued: 0}, false).lamp, "Idle");
  data.saveActivity = "Saving game progress";
  const saving = room.roomStatus(data, false);
  assert.equal(saving.current, "Saving game progress");
  assert.equal(saving.queue, "Queued · waves +1");
  assert.equal(saving.lamp, "Save");
  data.active = [{name: "drills", tick: 3900}];
  const playing = room.roomStatus(data, false);
  assert.equal(playing.lamp, "1 live");
  assert.equal(playing.current, "drills · 1:05");
  assert.equal(playing.queue, "Queued · waves +1 · High load and low RAM");
  assert.equal(room.roomStatus(data, true).lamp, "Offline");
  assert.equal(room.roomStatus(data, true).queue, "");
});

test("a paused run keeps its own controls as new live games take the front slots", () => {
  const room = {tag: i => "Game " + String.fromCharCode(65 + i)};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, "pace-card.inc.js"), "utf8"), room);
  const label = () => ({setAttribute(key, value) { this[key] = value; }});
  const saved = {d: {id: "replay"}, i: 0, t: 910, rate: 30, held: true,
    lane: label(), pick: label(), name: {title: "Game A · test"}};
  const cards = [saved, {d: {id: "outgoing"}, i: 1, pick: label()}];
  assert.ok(room.alignCards(cards, [{id: "new"}, saved.d]));
  assert.equal(cards[1], saved);
  assert.equal(cards[0].i, 0);
  assert.equal(cards[1].t, 910);
  assert.equal(cards[1].rate, 30);
  assert.ok(cards[1].held);
  assert.equal(saved.lane["aria-label"], "Game B");
  assert.equal(saved.pick["aria-label"], "Playback speed for view 2");
  assert.equal(saved.name.title, "Game B · test");
  assert.ok(!room.alignCards(cards, [{id: "new"}, saved.d]));
  assert.ok(room.alignCards(cards, [saved.d]));
  assert.equal(cards[0], saved);
  assert.equal(saved.lane.textContent, "A");
});

test("older recordings use only history slots and release them on Follow", () => {
  const room = {trialKey: r => r.name};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, "pace-card.inc.js"), "utf8"), room);
  const older = {name: "older", ended: 100};
  const card = {rate: 30, d: {id: "older", liveRow: older}};
  const games = Array.from({length: 6}, (_, i) => ({name: String(i)}));
  const past = games.map(r => ({name: "past-" + r.name, ended: 300}));
  const visible = n => Array.from(room.visibleRuns(games.slice(0, n), past, [card]));
  assert.deepEqual(visible(5), [...games.slice(0, 5), older]);
  assert.deepEqual(visible(6), games);
  assert.deepEqual(visible(2), [...games.slice(0, 2), ...past.slice(0, 3), older]);
  card.rate = 0;
  assert.deepEqual(visible(5), [...games.slice(0, 5), past[0]]);
});

test("silo research shows measured progress and yellow consumption even when fuel is unchanged", () => {
  const room = {amount: String, compact: s => s, inGame: String};
  for (const file of ["pace-card.inc.js", "watch-chat.inc.js"])
    vm.runInNewContext(fs.readFileSync(path.join(__dirname, file), "utf8"), room);
  const run = {name: "silo", tick: 2394000, ended: 99, state: "passed", research: "rocket-silo",
    progress: 0.011999999999988244, stats: {RocketFuel: 15, Yellow: 12, Parts: 0}};
  assert.equal(room.researchReading(run).pack, "12 yellow used");
  assert.match(room.gamePosts({recent: [run]})[0].text,/Silo research 1.2% · 12 yellow used · 0 rocket parts/);
  run.stats.Yellow = 0;
  assert.equal(room.researchReading(run).pack, "0 yellow used");
  assert.equal(room.researchReading(run).first.text, "1.2%");
});

test("saving or checking a game explains a gap without inflating the live count", () => {
  const saveActivity = "Checking a saved game";
  const reading = header({saveActivity});
  assert.equal(reading.values["Live games"], "0 live · 6 past");
  assert.equal(reading.values.Queued, "0 games");
  assert.equal(reading.status, saveActivity);
  assert.equal(header({saveActivity, active: [{}]}).status, "Running");
  assert.equal(header({saveActivity}, true).status, "Offline · last readings");
});

test("the parts counter uses the selected 102m replay when two clocks are verified", () => {
  const r = {name:"west",plan:"a",minutes:102,through:155,decisions:557249,parts:0,
    blueUsed:432,iron:100425,copper:20197,redCircuits:796,mining:44};
  const view = {paceSource:"east",clock102:[r,{...r,name:"east",plan:"b",parts:1}]};
  const feed = {agentView:view,launchPlan:{verified:{...r,minutes:155}}};
  assert.equal(header(feed).values["Rocket parts · 102m"],"1 / 100");
  assert.equal(header(feed,true).values["Rocket parts · 155m"],"0 / 100");
});
