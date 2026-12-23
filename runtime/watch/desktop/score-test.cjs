const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const source = fs.readFileSync(path.join(__dirname, "pace-score.js"), "utf8");
const {paceScore, latestSplit, paceAnchor, intervalChange, practicePlayback} = vm.runInNewContext(source + "\n({paceScore, latestSplit, paceAnchor, intervalChange, practicePlayback})");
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

test("a chemical plant cannot replace the green research clock",()=>{
  const green=mark(34,34,{label:"Use 250 green packs",approx:true});
  const plant={label:"Chemical plant #1",step:2,us:142962,ref:188543};
  const next=mark(43,42,{label:"Use 500 green packs",approx:true});
  const row={tick:43*3600,splits:[green,plant,next]};
  assert.equal(paceAnchor(row,40*3600),green);
  assert.equal(paceAnchor(row),next);
  assert.equal(intervalChange(row,next),null);
  assert.equal(paceAnchor({splits:[plant],tick:plant.us}),plant);
});

test("estimate time lost only between same-type placements",()=>{
  const a={label:"Electric drill #25",step:1,us:51456,ref:56470};
  const b={label:"Electric drill #50",step:2,us:70838,ref:67176};
  const row={splits:[a,{label:"Assembler #8",us:60200,ref:93300,step:8},b],tick:b.us};
  assert.equal(paceAnchor(row,70000),a);
  const d=intervalChange(row,b);
  assert.equal(d.us,19382);assert.equal(d.ref,10706);assert.equal(d.loss,8676);
  assert.equal(intervalChange(row,a),null);
});

test("blue consumption stays the comparison as green continues",()=>{
  const blue=mark(78,60,{label:"Use 100 blue packs",approx:true});
  const green=mark(81,70,{label:"Use 1,500 green",approx:true});
  assert.equal(paceAnchor({tick:81*3600,splits:[blue,green]}),blue);
});

test("practice speed uses elapsed time and freezes at the terminal sample", () => {
  const replay = {continuous:true, name:"launch-practice", started:30, state:"running", tick:3600750};
  const reading = practicePlayback(replay,630);
  assert.equal(reading.seconds,600);
  assert.equal(reading.speed,"100× avg");
  assert.equal(practicePlayback({...replay,state:"passed",ended:630},1234).speed,"100× avg");
  assert.equal(practicePlayback({...replay,continuous:false},630),null);
  assert.equal(practicePlayback({...replay,name:"another-route"},630),null);
  assert.equal(practicePlayback(replay,30),null);
  assert.equal(practicePlayback({...replay,started:null},630),null);
});
