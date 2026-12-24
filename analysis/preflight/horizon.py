"""Read-only, same-opening science scenarios. Never initiates or stops a run."""
import json,math
from pathlib import Path
from cost import readplan,need,sha,load,START,ACTOR,locate
D=Path(__file__).resolve().parent
FACTS=load(D/'science.json')
TECH=FACTS['technology']
SILO={k for k in FACTS['required'] if TECH[k]['count']}
RECORD=426719
CAP=540000
def cost(k):return TECH[k]['count']*TECH[k]['time']
need(sum(map(cost,SILO))==224425,'unexpected base work')
def rows(p):
 with p.open('rb') as f:
  for line in f:yield json.loads(line)
def speed(level):return round(1+sum(TECH['research-speed-'+str(i)]['speed'] for i in range(1,level+1)),2)
def model(s,orders,upgrade):
 """Use the actual queue up through current research, then complete mandatory tech.
 Assumes no loss, every pack delivered exactly on time, no module/beacon bonuses.
 """
 active=s['research']
 need(active in orders and orders.count(active)==1 and 0<=s['progress']<1,'ambiguous research')
 before=set(orders[:orders.index(active)])
 level=sum(k.startswith('research-speed-') for k in before)
 need(level==2 and active=='processing-unit' and 'chemical-science-pack'in before,'unsupported science stage')
 need(upgrade in (2,3,4),'invalid scenario')
 remaining={k:(1-s['progress'] if k==active else 1) for k in SILO-before}
 base=sum(cost(k)*q for k,q in remaining.items())
 first=cost(active)*(1-s['progress'])
 work=first/speed(level)
 for i in range(level+1,upgrade+1):
  k='research-speed-'+str(i)
  need(set(TECH[k]['prerequisites'])<=before|set(remaining),'upgrade requirements')
  remaining[k]=1
  work+=cost(k)/speed(i-1)
 work+=(base-first)/speed(upgrade)
 packs={}
 for k,q in remaining.items():
  for item,n in TECH[k]['packs'].items():
   packs[item]=packs.get(item,0)+q*n*TECH[k]['count']
 return base,work,packs
def scenario(s,orders,upgrade,installed):
 base,work,packs=model(s,orders,upgrade)
 second=(CAP-s['tick'])/60
 record=(RECORD-1-s['tick'])/60
 need(0<record<second and installed>0,'clock or labs')
 def labs(seconds):return math.ceil(work/seconds) if seconds>0 else None
 return dict(speedLevel=upgrade,baseLeft=round(base,3),labSeconds=round(work,3),
             packEquivalents={k:round(n,3) for k,n in sorted(packs.items())},
             researchOnlyLabsByRecord=labs(record),researchOnlyLabsByCap=labs(second),
             labsByCapWith100sParts=labs(second-100),labsByCapWith300sParts=labs(second-300),
             secondsLeftAtCapAfterResearch=round(second-work/installed,3),
             secondsLeftAtRecordAfterResearch=round(record-work/installed,3),
             blueEquivalentsPerMinByCap=round(packs['chemical-science-pack']*60/second,3))
def audit(name):
 folder,lane=locate(name)
 need(lane=='guide','only guide')
 a=load(folder/'audit.json');m=load(folder/'declaration.json');r=load(folder/'result.json')
 raw=readplan(folder/'plan.jsonl')
 need(m['seed']==4226423258 and sha(raw)==m['plan'] and m['save']==START[lane]==sha((folder/'start.zip').read_bytes()),'opening')
 need(a['checkedOpening'] is True and a['run']==name and a['actorSha']==ACTOR==sha((folder/'mods/one-engineer_1.0.0/curriculum.lua').read_bytes()),'actor')
 need(r['state']=='exited' and r['done']==a['commandsCompleted'] and a['terminal']==r['last']['event'],'not closed')
 plan=list(map(json.loads,raw.splitlines()))
 need(all(t['accepted']is True and t['step']==i for i,t in enumerate(plan)),'steps')
 need(not any(t['action']=='cancel-research' or (t['action']=='build' and t['request'].get('name')=='beacon') or (t['action']=='insert' and 'module'in t['request']['item'] and t['observed'].get('entity')=='lab') for t in plan),'unpriced changes')
 route=folder/'profile/script-output'
 done=[v for v in rows(route/'route.jsonl') if v['event']=='done']
 need(len(done)==r['done'] and all(v['step']==i and plan[i]['action']==v['action'] and v['raw_tick']==v['tick']+751 for i,v in enumerate(done)),'receipts')
 q=[(i,t['request']['technology'])for i,t in enumerate(plan) if t['action']=='research']
 ordered=[k for _,k in q]
 need(len(set(ordered))==len(ordered),'duplicate research')
 states={v['tick']:v for v in rows(route/'state.jsonl')}
 series=[]
 for s in rows(route/'supply.jsonl'):
  tick=s['tick']
  if tick>=RECORD or s['research']!='processing-unit' or tick not in states:continue
  need(tick<=r['last']['raw_tick'] and s['step']<=len(done),'tick')
  orders=[k for i,k in q if i<len(done) and done[i]['raw_tick']<tick]
  need(orders==[k for i,k in q if i<s['step']],'queue timing')
  need(orders[orders.index('processing-unit')+1:][:1]==['research-speed-3'] or ordered[ordered.index('processing-unit')+1:][:1]==['research-speed-3'],'queue changed')
  st=states[tick];count=st['labs']
  need(count>0 and count>=st['workingLabs'] and all(t['action']!='build' or t['request'].get('name')!='lab' for t in plan[s['step']:]),'future labs')
  series.append(dict(tick=tick,minute=tick/3600,installed=count,working=st['workingLabs'],currentTech=s['research'],progress=s['progress'],ordersAtSample=orders,
    blue=st['chemical-science-pack'],scenarios=[scenario(s,orders,k,count)for k in (2,3,4)]))
 need(series,'no comparable sample')
 return dict(control=name,planSHA=sha(raw),completed=len(done),orders=len(plan),nativeVictory=a['ascent'],terminal=r['last'].get('why'),
             launchOrdered=any(t['action']=='launch-rocket' for t in plan),missingResearch=sorted(SILO-set(ordered)),
             at84=states.get(302400,{}).get('chemical-science-pack'),samples=series)
if __name__=='__main__':
 import sys
 print(json.dumps([audit(x)for x in sys.argv[1:]],indent=2))
