const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const reference = require("./record-scale.json");
const source = fs.readFileSync(path.join(__dirname, "pace-score.js"), "utf8");
const score = vm.runInNewContext(source + "\npaceScore");
const at = (us, minute = 72) => score({ us, minute, zaspar: reference[minute] });
test("minute 72 uses the reference's cumulative blue consumption", () => {
  const g = at({ blueUsed: 132, greenUsed: 5000, iron: 180000 });
  assert.equal(g.ref, 453);
  assert.equal(g.text, "321 packs behind");
  assert.equal(g.k, "blueUsed");
  assert.equal(at({ iron: 54 }, 2).k, "iron");
  assert.equal(at({ greenUsed: 100 }, 48).k, "greenUsed");
});
test("missing measurements do not count as zero or use an easier measure", () => {
  for (const v of [undefined, NaN, Infinity, -1, null, 0.5, "1"])
    assert.equal(at({ blueUsed: v, iron: 185000 }), null);
  assert.equal(at({ blueUsed: 0 }).text, "453 packs behind");
  assert.equal(score(), null);
  assert.equal(score({ minute: 0, us: { iron: 10 }, zaspar: { iron: 0 } }), null);
});
test("color boundaries and over-target values use unrounded counts", () => {
  for (const [n, tone] of [
    [0, "low"],
    [49, "low"],
    [50, "behind"],
    [84, "behind"],
    [85, "close"],
    [99, "close"],
    [100, "good"],
    [111, "good"],
  ]) {
    const g = score({ minute: 4, us: { iron: n }, zaspar: { iron: 100 } });
    assert.equal(g.tone, tone);
    assert.equal(Math.max(g.ourWidth, g.refWidth), 1);
    assert.equal(g.ourWidth, n / Math.max(n, 100));
    assert.equal(g.refWidth, 100 / Math.max(n, 100));
    assert.equal(g.diff, n - 100);
    assert.ok(!g.text.includes("%"));
  }
});
test("a near miss, a tiny lead and a tiny positive count remain distinguishable", () => {
  const iron = (n) => score({ minute: 4, us: { iron: n }, zaspar: { iron: 10000 } }).text;
  assert.equal(iron(9999), "1 plate behind");
  assert.equal(iron(10000), "Even");
  assert.equal(iron(10001), "1 plate ahead");
  assert.equal(iron(1), "9,999 plates behind");
});

test("green delivery ahead of the reference fits both bars", () => {
  const g = at({ greenUsed: 213 }, 34);
  assert.equal(g.k, "greenUsed");
  assert.equal(g.text, "152 packs ahead");
  assert.equal(g.us, 213);
  assert.equal(g.ref, 61);
  assert.equal(g.ourWidth, 1);
  assert.equal(g.refWidth, 61 / 213);
});
