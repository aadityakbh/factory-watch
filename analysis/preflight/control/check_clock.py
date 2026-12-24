"""Recompute the science scenarios and reconcile the stored queue partitions."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(D))
from horizon import load,need,scenario
from collections import Counter
waits={row["run"]:row for row in load(D/'waits.json')}
runs=load(D/'horizons.json')
need(len(runs)==len(waits)==3,'expected three complete examples')
for run in runs:
 w=waits[run['control']]
 need(w['plan']==run['planSHA'],'wrong plan')
 totals=Counter()
 for src in w['bySource']:
  ticks=Counter()
  for step,counts in src['steps']:ticks.update(counts)
  need(sum(ticks.values())==src['total'] and all(ticks[k]==src[k] for k in ('busy','empty','unknown')),'bad source totals')
  totals.update(ticks)
 need(totals==w['queue'] and sum(totals.values())==w['paidStockWait'],'wait totals')
 for sample in run['samples']:
  s=dict(tick=sample['tick'],research=sample['currentTech'],progress=sample['progress'])
  for i,v in zip((2,3,4),sample['scenarios']):
   need(scenario(s,sample['ordersAtSample'],i,sample['installed'])==v,'mismatched scenario')
 print(f"{run['control']} | {totals['empty']/60:.2f}s waiting with empty craft queue, {totals['busy']/60:.2f}s busy, {totals['unknown']/60:.2f}s unknown")
 if run['control']=='r180':
  for s in run['samples'][-1]['scenarios']:
   print(f"  Research speed {s['speedLevel']} | {s['secondsLeftAtCapAfterResearch']:.2f}s left at 150 min | {s['researchOnlyLabsByRecord']} fed labs for research alone by record")
print("Optimistic scenarios only. No construction or launch allowance. Full engine logs are outside this package.")
a,b,c=load(D/'belts.json')
need(a['minimum']==c['minimum']==3 and b['terminal']=='missing_item:transport-belt','control mismatch')
need(a['beltDraw']['moved']==446 and b['beltDraw']['moved']==c['beltDraw']['moved']==406,'draw receipt')
need(c['iron']['moved']==96 and c['extraCraft']['request']==dict(item='transport-belt',count=20),'repair')
for k in ('firstGears','secondGears','beltDraw','earlierStop','minimumPoint','nextDraw'):
 need(a[k]['request']==c[k]['request'],'different request')
 need(a[k]['action']==c[k]['action'],'different action')
for key in ('secondGears','earlierStop','minimumPoint'):
 print(f"r183 at {key} | {(a[key]['tick']-c[key]['tick'])/60:.2f}s earlier than r181")
need(c['earlierStop']['belts']==a['earlierStop']['belts']==39,'unrepaid belts')
before,short,fixed=load(D/'magazines.json')
need(before['turret']['request']==short['turret']['request']==fixed['turret']['request'],'different target')
need(before['pickup']['moved']==234 and short['pickup']['moved']==fixed['pickup']['moved']==230,'different pickup')
need(short['turret']['event']=='blocked' and short['turret']['held']==27,'wrong failure')
need(fixed['before']['iron']-fixed['craft']['iron']==404 and short['before']['iron']-short['craft']['iron']==388,'iron bill')
need(fixed['turret']['event']=='done' and fixed['turret']['moved']==30 and fixed['turret']['held']==1,'invalid payment')
print(f"r184 | 16 extra iron | 30 magazines inserted | 1 left | {(before['turret']['tick']-fixed['turret']['tick'])/60:.2f}s earlier than r181")
loss=load(D/'losses.json')
hit=next(e for e in loss['events']if e['tick']==loss['lossTick'])
x,y,item,entity=loss['source']
need(hit['asset']==entity and hit['position']=={'x':x+0.5,'y':y+0.5} and hit['by']=='enemy','loss identity')
readings=loss['receipts']
need([r['moved'] for r in readings if r['moved']]==[140,120],'steel withdrawals')
need(loss['lastPaid']<hit['tick']<readings[-2]['raw_tick'] and readings[-2]['event']=='wait' and readings[-2]['why']=='no_entity:iron-chest','loss sequence')
print(f"r184 | enemy destroyed the steel chest at tick {hit['tick']} after the second paid withdrawal")
