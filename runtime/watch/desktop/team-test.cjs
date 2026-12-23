const test = require("node:test");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const fs = require("node:fs");
const path = require("node:path");
const read = name => fs.readFileSync(path.join(__dirname, name), "utf8");
const {teamRows, teamRate, recentComparison, scienceClock, paceScore} = vm.runInNewContext(
  read("team-view.inc.js") + "\n" + read("pace-score.js") +
  "\n({teamRows, teamRate, recentComparison, scienceClock, paceScore})");
const row = {role:"Watch", lane:"Oil", case:"previous", running:["old"],
  queued:["queued", "started"], games:[{case:"old",state:"running"}]};
const data = {now:120, queued:1, pendingNames:["queued","started"], active:[{name:"started"}],
  agentView:{updatedAt:100,agents:[row,{role:"Watch",lane:"Launch"}]}};

test("the same person may have a live lane and an idle one", () => {
  const [oil, late] = teamRows(data);
  assert.equal(oil.state,"Live");
  assert.equal(oil.current,"started");
  assert.equal(oil.case,"previous");
  assert.equal(oil.waiting.join(","),"queued");
  assert.equal(late.state,"Idle");
});
test("the fast feed demotes old running and queued claims", () => {
  assert.equal(teamRows({...data,active:[]})[0].state,"Queued");
  const [oil] = teamRows({...data,active:[],queued:0});
  assert.equal(oil.state,"Last");
  assert.equal(oil.current,"previous");
});
test("expired, future, offline and missing reports are never live", () => {
  for (const now of [NaN, 97, 145.01]) assert.equal(teamRows({...data,now}).length,0);
  assert.equal(teamRows({...data,now:145}).length,2);
  assert.equal(teamRows({},false).length,0);
  assert.equal(teamRows(data,true).length,0);
});
test("a previous best is separate from an incomplete latest test", () => {
  const best = {case:"passed",result:"86 min · 360 blue packs used"};
  assert.equal(recentComparison({...row,bestRecent:best}),best);
  assert.equal(recentComparison({...row,bestRecent:{...best,case:row.case}}),null);
  assert.equal(recentComparison({...row,bestRecent:{case:"failed"}}),null);
});
test("a missing speed stays blank", () => {
  assert.equal(teamRate(41.27),"41.3×");
  for (const v of [NaN,Infinity,-1,0,null]) assert.equal(teamRate(v),"");
});
test("science uses the first completed JeHor interval and labels uncertainty", () => {
  const samples = JSON.parse(read("jehor-scale.json"));
  assert.equal(samples[86].blueUsed,1981);
  assert.equal(samples[102].blueUsed,2987);
  const mark={label:"Use 1,981 blue packs",us:86*3600,ref:1};
  const converted=scienceClock(mark,samples);
  assert.equal(converted.runner,"JeHor");
  assert.equal(converted.ref,86*3600);
  assert.equal(converted.refFrom,84*3600);
  assert.equal(paceScore(converted).text,"Order unclear");
  assert.equal(paceScore({...converted,us:96*3600,usFrom:94*3600}).text,"≈10m behind (11.6%)");
  for (const label of ["Use 4,000 blue","Electric drill #8"]) {
    const other={...mark,label};
    assert.equal(scienceClock(other,samples),other);
  }
});
test("same-clock comparison needs two distinct complete replay reports", () => {
  const compare = vm.runInNewContext(read("team-view.inc.js") + "\ncomparedReplays");
  const a = {name:"first",plan:"a",minutes:102,through:102,decisions:366449,parts:0,blueUsed:544,
    iron:60523,copper:14298,mining:0,redCircuits:838};
  const b = {...a,name:"prior",through:155,plan:"b",blueUsed:432};
  const view = {paceSource:"first",clock102:[b,a]};
  assert.equal(compare(view)[0],a);
  for(const change of [{minutes:100},{through:101},{decisions:0},{blueUsed:null},{plan:"a"}])
    assert.equal(compare({...view,clock102:[a,{...b,...change}]}),null);
  assert.equal(compare({...view,paceSource:"missing"}),null);
});
const strategy = vm.runInNewContext(read("watch-chat.inc.js") + "\n({strategyPosts,strategyRace})",
    {scaleData:JSON.parse(read("jehor-scale.json"))});
test("only authored race posts appear, newest first, separated from the game log", () => {
  const a = {author:"Watch",kind:"race",at:2,text:"Timing changed."};
  const feed = {strategy:{messages:[a,{...a,at:3},{...a,kind:"move"},a,null]}};
  assert.equal(strategy.strategyPosts(feed).map(x => x.at).join(","),"3,2");
  assert.equal(strategy.strategyPosts({}).length,0);
});
test("the closed share measures the original blue deficit, excluding unconfirmed and shorter runs", () => {
  const run = (name,blueUsed) => ({name,blueUsed,minutes:102,through:102,plan:name,decisions:366449,parts:0});
  const clock102=[run("first",432),run("latest",640),{...run("cut",720),through:89}];
  const series=clock102.map((r,i) => ({case:r.name,blue:r.blueUsed,parts:0,at:i,proof:"replay"}));
  const view={clock102,paceSource:"latest",strategy:{clock:102,series:[...series].reverse()}};
  const result=strategy.strategyRace(view);
  assert.equal(result.series.length,2);
  assert.equal(result.parts,91);
  assert.equal(result.target,2987);
  assert.equal(result.change,8.1);
  assert.equal(strategy.strategyRace({...view,paceSource:"cut"}),null);
  series[1].proof="checkpoint";
  assert.equal(strategy.strategyRace(view),null);
});
