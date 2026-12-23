const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const source = fs.readFileSync(path.join(__dirname, "pace-score.js"), "utf8");
const {paceScore, latestSplit} = vm.runInNewContext(source + "\n({paceScore, latestSplit})");
const placement = {label: "Electric drill #25", step: 1241, us: 59466, ref: 56470};
const mark = (us, ref, extra = {}) => ({label: "Use 400 blue packs", us: us*3600, ref: ref*3600, ...extra});

test("a real placement uses Zaspar’s action time as denominator", () => {
  const s = paceScore(placement);
  assert.equal(s.label,"Place electric drill #25");
  assert.equal(s.text,"50s behind (5.3%)");
  assert.equal(s.ourWidth,1);
  assert.equal(s.refWidth,56470/59466);
});
test("time differences can be early, late, equal or over 100 percent", () => {
  assert.equal(paceScore(mark(8,10)).text,"2m ahead (20%)");
  assert.equal(paceScore(mark(12,10)).text,"2m behind (20%)");
  assert.equal(paceScore(mark(10,10)).text,"Even (0%)");
  assert.equal(paceScore(mark(240,90)).text,"150m behind (166.7%)");
  assert.equal(paceScore({...placement,us:56469}).text,"<1s ahead (<0.1%)");
});
test("invalid or missing times never fabricate a comparison", () => {
  for (const x of [undefined,0,null,-1,1.5,NaN,'5',Infinity]) {
    assert.equal(paceScore({...placement,us:x}),null);
    assert.equal(paceScore({...placement,ref:x}),null);
  }
  assert.equal(paceScore({...placement,ref:426720}),null);
  assert.equal(paceScore({}),null);
  assert.equal(paceScore(null),null);
});
test("sampled production is labeled, overlapping intervals are unranked", () => {
  const x = mark(63,58.4,{approx:true,window:true});
  assert.equal(paceScore(x).text,"≈4m 36s behind (7.9%)");
  const s = paceScore(mark(71,72,{approx:true,usFrom:70*3600,refFrom:70*3600}));
  assert.equal(s.text,"Order unclear");
  assert.equal(s.tone,"unknown");
  assert.equal(paceScore(mark(70,72,{approx:true,usFrom:69*3600,refFrom:70*3600})).text,"≈2m ahead (2.8%)");
});
test("replay only shows actions reached at the cursor", () => {
  const row={tick:864000,splits:[placement,mark(110,72),mark(180,158)]};
  assert.equal(latestSplit(row,59465),undefined);
  assert.equal(latestSplit(row,59466),placement);
  assert.equal(latestSplit(row).ref,72*3600);
  assert.equal(latestSplit({tick:1}),undefined);
});
test("large research targets still say which item was used", () => {
  for (const color of ["green", "blue"]) {
    const label = "Use 1,750 " + color;
    assert.equal(paceScore(mark(100, 58, {label})).label, label + " packs");
  }
  assert.equal(paceScore(mark(108, 68)).label, "Use 400 blue packs");
});
test("bars share a scale and shorter is faster",()=>{
  for (const [n,tone] of [[85,"good"],[100,"good"],[110,"close"],[120,"behind"],[150,"low"]]) {
    const s=paceScore(mark(n,100));
    assert.equal(s.tone,tone);
    assert.equal(s.ourWidth,n/Math.max(n,100));
    assert.equal(s.refWidth,100/Math.max(n,100));
  }
});
