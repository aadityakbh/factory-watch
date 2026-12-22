import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {fileURLToPath, pathToFileURL} from 'node:url';
const root=path.dirname(fileURLToPath(import.meta.url));
const record=process.argv[2],challenge=process.argv.includes('--challenge');
const key=(challenge?{jehor:'test101',zaspar:'test103'}:{jehor:'test105',zaspar:'test106'})[record];
if(!['jehor','zaspar'].includes(record))throw Error('Choose jehor or zaspar');
const game=path.resolve(root,'../game');
const {launch,material,plan}=await import(pathToFileURL(path.join(game,'adapter.mjs')));
const files={'continuation.py':root+'/continuation.py','route.py':root+'/route.py','route.jsonl':root+'/../generated/'+record+'.jsonl'};
if(record==='zaspar')files['opening.jsonl']=root+'/../generated/opening_zaspar.jsonl';
files['fuel.py']=root+'/fuel.py';
files['guide.jsonl']=root+'/../generated/guide_'+record+'.jsonl';
if(challenge)for(const file of ['execute.py',record+'_opening.jsonl']) files[file]=root+'/'+file;
const hashes=Object.fromEntries(Object.entries(files).map(([k,p])=>[k,createHash('sha256').update(fs.readFileSync(p)).digest('hex')]));
const challengeBrief=`This is an independent optimization attempt on ${record}'s practice start. A compiled recorded opening and public action plan were provided before the clock. The supplied prefix already played once. Start at links.jsonl, inspect actual production and keep building immediately. route.peek(INPUT,COUNT) and route.rows(INPUT) show recorded requests in order and route.act supports logged adaptation. Use these as a guide. Improve the order or locations freely through the normal API. Verify every receipt. Do not reread the entire plan into context.
Objective: launch a rocket. Ensure continuous growth while moving. Grow the iron row from 1 to 6 to 14+ working drills with adjacent fueled furnaces, copper and stone plus an early self-fueling coal loop. Refill and collect, expand again before leaving. Use repeated batches, avoid walking to every machine individually. Keep crafting through transfers. Put gears and cable in machines early and hand-finish electric drills while walking. Belt five drills to eight stone furnaces, extend this rather than stopping at a lab milestone. Verify new plate output and keep reinvesting into power, machines, science, oil, silo and parts until launch. Respect actual resources and safety. The drill for Zaspar input #418 can only go down after craft #397 actually finishes. Plan fingerprint ${hashes['route.jsonl']}.`;
const info=` Use guide.jsonl as action suggestions for this practice. These are noisy, use visible information and receipts. Never convert ghost markers into real buildings. fuel.refuel(client, [((drill_x, drill_y),(furnace_x, furnace_y),'iron-ore')],visit=1,execute=True) checks nearby known pairs by integer center and leaves a reserve. Increment visit number each trip. `;
const coaching=` Prioritize electricity. Ten red packs for Automation and 25 more for electric mining. Use more than one powered lab as soon as practical. Secure gears and cable, then finish electric drills by hand on the move. Keep the smelter expansion continuous. After the opening, ensure copper, then plan the first electric wave before the mining unlock. Automate gear and cable first. Check the next four sites, reserve power and fuel, 40 iron + 20 gears + 12 circuits, and furnace capacity. Queue funded drills while gathering; do not stop after ten sites. Inspect smelter output. Refill the component machines on each pickup. For coal, leave at least two fuel in a working drill when taking the rest. If the supplied actor stops partway through a batch, repair only remaining tasks, never repeat a completed or pending job. `;
const advice=challenge?challengeBrief+info+coaching:`Your role is the agent replaying ${record==='zaspar'?'Zaspar':'JeHor'} on the migrated starting map. A frozen public practice PLAN is provided as route.jsonl, not a replay file. This lane is practice only. Follow the recorded build order and positions, starting at the handoff in links.jsonl. Do not play an unrelated opening. Each line is a request. Selected targets, inferred items, mining and transfers may be incomplete, and many clicks can do nothing. The coordinates for builds are centers, convert to integer top left anchors for the footprint. Direction uses 0/4/8/12. Only normal build requests can be used for direct physical placement. Do not build the shift or ghost markers, especially JeHor 659 and 662. Leave space for drills 1429 and 2116. Normal movement is automatic for most jobs. Never treat a request or queued craft as a successful change.
Inspect the latest receipts, then keep executing long groups of ordinary actions. python3 route.py INPUT COUNT prints the next targets. From Python use route.rows(start) and route.act(client, [input IDs], action, payload, why) for submissions and checked receipts. Use an empty list and explain any extra recovery action. Never resend a pending job. Use attempt=2 etc only after a confirmed failure. Record skipped, uncertain, or adapted inputs honestly via route.log. Observe and fix failures from visible state. Keep fuel and research running. Use normal player controls to achieve the next build when an input does not map directly. Adapt and document the change; do not stop at an unresolved click. Continue through the launch even when behind. Compare actual production with what the next row of machines requires.
${record==='zaspar'?'opening.jsonl has additional inferred API payloads for the first ten minutes. Start at the input_no from the handoff, not n. Use route.advance(client,INPUT) to continue. On unknowns or failure inspect current inventory and visible entities before resolving. 375 is a premature click. Take at least one fresh iron from the first furnace before drill craft 397, and place the second drill at 418.':'Use route.peek and iterate route.rows for the next batches. In the first iron row match the recorded drill/furnace pairs. Mine the second visible rock, collect iron before the next drill craft, extend the row as each drill is funded.'}
Plan fingerprint ${hashes['route.jsonl']}. No access to hidden map data, observers, or outside help.`+info;
const {lane,specPath,role}=plan(key);
const m=material(key,{advice});
if(role!==(challenge?'challenger':'reference')||m.roster.record_eligible||fs.existsSync(lane)||fs.existsSync(specPath))throw Error('Need an unused practice lane');
if(process.argv[3]==='--check')console.log({key,record,mode:'offline',hashes});
else if(process.argv[3]==='--play'){
  fs.mkdirSync(path.dirname(lane),{recursive:true}); fs.mkdirSync(path.dirname(specPath),{recursive:true});
  const cli=process.env.PRACTICE_CLI;
  if(!cli||!path.isAbsolute(cli))throw Error('Set PRACTICE_CLI to the absolute path of your signed-in Codex CLI');
  fs.accessSync(cli,fs.constants.X_OK);
  const result=await launch(key,{actor:root+'/player',advice,playerEnv:{PRACTICE_CLI:cli,PRACTICE_DIGESTS:JSON.stringify(hashes)}});
  console.log({key:result.key,id:result.id,state:result.state,runDir:path.join(lane,'runs',result.id)});
}else throw Error('Specify --check or --play');
