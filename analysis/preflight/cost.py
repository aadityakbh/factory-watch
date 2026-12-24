"""Read-only cost forecast, never used as execution or victory evidence."""
import json,sys,math,hashlib,re
from pathlib import Path
from collections import Counter
D=Path(__file__).resolve().parent
G=D/'map-practice/117'
B=D
Z=B/'zaspar-sprint/experiments'
ACTOR='9ddf8ef9d2ea7410aac66824a45ba9d7cf2dbc5bf94f445f68afcff071385aa3'
START={'guide':'22f2086b5d601eaec14195372d45922cfb199f8db8c60c9b54a6d7b99ba98c94','fixed':'e0226f6a26cfce41daeb373fc10d72c6f82eeee2a80e3c52dc226384a8e5cf19'}
def need(cond,why):
 if not cond:raise ValueError(why)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def load(p):return json.loads(p.read_bytes())
def pos(x):return type(x)is int and 0<x<=10**7
rec=(B/'recipes/recipes.json').read_bytes()
need(sha(rec)=='19ae9a449f4220637b50d7d145daffd7647d50e7ec0a8a6412592d152638db16','recipes changed')
R=json.loads(rec)
def recipe(k):
 r=R.get(k)
 if r and r['category']=='crafting' and r['recipe']==k and r['outputs']=={k:r['count']} and pos(r['count']) and all(pos(c)for c in r['inputs'].values()):return r
def make(b,k,n,jobs,path=()):
 need(k not in path and pos(n),'recursive or invalid craft')
 r=recipe(k)
 need(r is not None,'unsupported craft '+str(k))
 for item,c in r['inputs'].items():
  due=n*c
  if due>b[item] and (sub:=recipe(item)):
   make(b,item,math.ceil((due-b[item])/sub['count']),jobs,path+(k,))
  b[item]-=due
 jobs[k]+=n
 b[k]+=n*r['count']
def check_bag(b):
 return {k:-n for k,n in b.items() if n<0}
def project(stock,orders,start):
 """Optimistic finish-first queue. Track unresolved inputs to identify subsequent bills."""
 need(isinstance(stock,dict) and all(type(v)is int and v>=0 for v in stock.values()),'missing inventory')
 bag=Counter(stock);debt=Counter();jobs=Counter();draws=Counter();mines=Counter();red=[];count=0;launch=[];unsupported=None
 for i,t in enumerate(orders,start):
  need(type(t.get('step'))is int and t['step']==i and t.get('accepted')is True,'noncanonical step')
  a,x=t['action'],t['request']
  k=x.get('item') or x.get('name');n=x.get('count')
  if a in ('build','craft','insert','extract'):need(isinstance(k,str)and k,'missing item')
  before=bag.copy() if a=='craft' else None
  if a in ('extract','insert'):
   if n!='all':need(pos(n),'invalid quantity')
   if not pos(n):unsupported=dict(step=i,reason='variable transfer',item=k);break
   if a=='extract':draws[k]+=n;bag[k]+=n
   else:bag[k]-=n
  elif a=='build':
   k=t['observed'].get('placed_with_item',k)
   bag[k]-=1;n=1
  elif a=='mine':
   v=t['observed'].get('items')
   if not v or not all(pos(vv) for vv in v.values()):unsupported=dict(step=i,reason='variable recovery');break
   bag.update(v);mines.update(v)
  elif a=='craft':
   if not recipe(k):unsupported=dict(step=i,reason='unsupported craft',item=k);break
   make(bag,k,n,jobs)
  elif a=='launch-rocket':launch.append(i)
  elif a not in ('research','move','set-recipe','set-chest-bar'):
   unsupported=dict(step=i,reason='unknown action',action=a);break
  count+=1
  missing=check_bag(bag)
  if not missing:continue
  if before is not None:
   lo,hi=0,n
   while lo+1<hi:
    trial=before.copy();mid=(lo+hi)//2;make(trial,k,mid,Counter())
    if check_bag(trial):hi=mid
    else:lo=mid
   limit=lo
  else:limit=n-missing[k]
  red.append(dict(step=i,action=a,item=k,request=n,modeledLimit=limit,missing=missing))
  bag.update(missing);debt.update(missing)
 return dict(projected=count,firstGap=red[0] if red else None,extraInputs=dict(debt),gaps=red,assumedWithdrawals=dict(draws),assumedMining=dict(mines),nominalCraftSeconds=sum(R[k]['time']*v for k,v in jobs.items()),launchOrders=launch,stoppedAt=unsupported)

def keyed(t):
 return (t['request']['x'],t['request']['y'],t['observed']['entity']['name'])
def record_mine(lookup,t,pre,post):
 # Only raw, non-handcraftable drops at the identical position. Do not count
 # concurrent craft outputs, even if they appear in the inventory change.
 if t.get('action')!='mine' or not pre:return
 raw=tuple(k for k in t.get('observed',{}).get('items',{}) if k in ('wood','coal','stone'))
 if not raw:return
 key=keyed(t)
 if key in lookup:lookup[key]=None;return
 gains={k:post.get(k,0)-pre.get(k,0) for k in raw}
 if all(0<v<150 for v in gains.values()):lookup[key]=gains
def assumed(rows,lookup,report):
 seen=set()
 for t in rows:
  if t['action']=='mine':
   key=keyed(t)
   if key not in seen and lookup.get(key):
    v=t['observed']['items'].copy()
    v.update(lookup[key])
    report['sameLocation']+=1
    t=dict(t,observed=dict(t['observed'],items=v))
   elif any(k in ('wood','stone','coal')for k in t.get('observed',{}).get('items',{})):
    report['variableDrops']+=1
   seen.add(key)
  yield t
def locate(name):
 if re.fullmatch(r'r[0-9]{3,6}',name):return G/name,'guide'
 if re.fullmatch(r'checkpoint-[a-z0-9_]{8}',name):return Z/name,'fixed'
 raise ValueError('unknown historical ID')
def readplan(p):
 need(p.is_file() and p.stat().st_size<64*2**20,'bad plan')
 data=p.read_bytes()
 need(data.endswith(b'\n'),'partial plan')
 return data

def compare_plan(review,raw):
 """Identify stale advisories without granting any execution or launch credit."""
 plan=sha(raw);count=raw.count(b'\n')
 return dict(matches=review.get('planSHA')==plan and review.get('orders')==count,
             reviewedOrders=review.get('orders'),currentOrders=count,
             reviewedSHA=review.get('planSHA'),currentSHA=plan)

def sender(t):
 q=t['request'];p=q['entity']
 return p['x'],p['y'],q['item'],t['observed'].get('entity')
def source_reading(t,record):
 if not record or record.get('moved',0)!=0 or t['action']!='extract' or record.get('event') not in ('wait','blocked') or record.get('step')!=t['step'] or record.get('action')!='extract':return
 k=t['request']['item'];n=t['request']['count'];why=record.get('why')or''
 if not pos(n):return
 match=re.fullmatch('short:'+re.escape(k)+r':([0-9]+)/'+str(n),why)
 got=0 if why=='source_empty:'+k else int(match[1]) if match else None
 if got is None or not 0<=got<n:return
 return dict(controlStep=t['step'],request=n,available=got,shortBy=n-got,source=sender(t),at=record['raw_tick'])
def unmet(t,record):
 if record and record.get('event')=='blocked':return source_reading(t,record)
def refill(t,prior,rows):
 """Project only an uninterrupted, unit-at-a-time sequence in the control.

 The first reading is a stock snapshot. Ignore its unknown arrival phase.
 Reject slowdowns, gaps and missed refills rather than extending stale rates.
 """
 if not prior or len(rows)<6:return None
 n=t['request']['count'];item=t['request']['item']
 points=[]
 for row in rows:
  if (row.get('step')!=t['step'] or row.get('action')!='extract'
      or row.get('event')!='wait' or row.get('moved',0)!=0):return None
  match=re.fullmatch('short:'+re.escape(item)+r':([0-9]+)/'+str(n),row.get('why') or '')
  if not match or not pos(row.get('raw_tick')):return None
  points.append((row['raw_tick'],int(match[1])))
 if points[-1][1]!=prior['available'] or not 0<=prior['at']-points[-1][0]:return None
 if any(b[0]<=a[0] or b[1]!=a[1]+1 for a,b in zip(points,points[1:])):return None
 intervals={b[0]-a[0] for a,b in zip(points[1:],points[2:])}
 if len(intervals)!=1:return None
 delta=intervals.pop()
 if prior['at']-points[-1][0]>=delta or points[1][0]-points[0][0]>delta:return None
 ready=points[-1][0]+prior['shortBy']*delta
 return dict(conditionalOnly=True,ticksPerItem=delta,matchingIntervals=len(points)-2,
             lastIncrease=points[-1][0],projectedReady=ready,additionalTicks=ready-prior['at'])
def stock_window(order,blocked,rows):
 """Only wait events measure stock. On timeout the driver repeats oldwhy."""
 if not rows or rows[-1].get('event')!='blocked' or unmet(order,rows[-1])!=blocked:return None
 points=[]
 for row in rows[:-1]:
  if row.get('event')!='wait':return None
  observation=source_reading(order,row)
  if not observation or observation['at']>=blocked['at']:return None
  if points and points[-1][0]>=observation['at']:return None
  points.append((observation['at'],observation['available']))
 if not points or points[-1][1]!=blocked['available']:return None
 amounts=[n for _,n in points]
 return dict(readings=len(points),ticks=points[-1][0]-points[0][0],firstObservation=points[0][0],
             lastObservation=points[-1][0],ticksToTimeout=blocked['at']-points[-1][0],low=min(amounts),
             high=max(amounts),change=amounts[-1]-amounts[0],
             shortEvenAtObservedPeak=blocked['request']-max(amounts))
def pickup_batches(draws,risk,prior,debited):
 """Keep separate bills for nearby orders in the same pickup sequence.

 Twelve steps is only a display window. It conveys neither time nor capacity.
 Paid withdrawals are historical amounts, never assumed current stock.
 """
 if not risk:return []
 targets={row['step'] for row in risk[:4]}
 batches=[];previous={}
 for step,key,n,total in draws:
  if not batches or step-batches[-1][0]['step']>12:
   batches.append([])
  row=dict(step=step,source=key,request=n,previousPickup=previous.get(key),
           cumulativeRequest=total,controlWithdrawn=debited[key])
  if key==prior['source']:
   row['controlAtBlock']=prior['available']
   row['additionalNeededVsControl']=max(0,total-debited[key]-prior['available'])
  previous[key]=step
  batches[-1].append(row)
 return [dict(item=prior['source'][2],requested=sum(r['request'] for r in batch),
              sourceCount=len({r['source'] for r in batch}),pickups=batch)
         for batch in batches if any(r['step'] in targets for r in batch)]

def stable_sources(folder,last_draw):
 """Only reference snapshots after the last paid withdrawal, never projected stock."""
 import importlib.util
 path=D/'telemetry/stock.py'
 if not path.is_file():return {}
 spec=importlib.util.spec_from_file_location('guide_stock',path)
 stock=importlib.util.module_from_spec(spec)
 spec.loader.exec_module(stock)
 readings=stock.read(folder)
 if not readings:return {}
 end=load(folder/'result.json')['last']['raw_tick']
 stable={}
 for (x,y,machine,item),series in readings.items():
  k=x,y,item,machine
  samples=[s for s in series if s['source']=='machines.jsonl' and s['rawTick']>last_draw.get(k,0)][-3:]
  if len(samples)!=3 or end-samples[-1]['rawTick']>=3600:continue
  if samples[-1]['rawTick']-samples[0]['rawTick']!=7200:continue
  values=[s['count'] for s in samples]
  if max(values)-min(values)<=1:
   stable[k]=dict(rawTicks=[s['rawTick'] for s in samples],amounts=values)
 return stable

def supply(paid,orders,first,prior,diff,waits=(),stable=None):
 expected=Counter();risk=[];debited=Counter();related=[]
 stable=stable or {};checked=set();flat=[];feeds={};after_feed=[]
 # Even a paid withdrawal can use large amounts of the remaining game clock.
 # Surface only the longest observed shortages at distinct reused sources.
 delayed={}
 for event in waits:
  key=event['source']
  if key not in delayed or event['ticks']>delayed[key]['ticks']:
   delayed[key]=dict(event,candidatePickups=[])
 for i,k,n in paid:
  if i>=first:debited[k]+=n
 for t in orders:
  if t['step']>=diff and t['action'] in ('insert','set-recipe'):
   point=t['request'].get('entity')
   if isinstance(point,dict) and 'x'in point and 'y'in point:
    feeds[(point['x'],point['y'])]=dict(step=t['step'],action=t['action'],
                                         item=t['request'].get('item'),amount=t['request'].get('count'))
  if t['action']!='extract':continue
  k=sender(t);n=t['request']['count']
  if not pos(n):break
  expected[k]+=n
  if k in stable and k not in checked and expected[k]>debited[k]:
   checked.add(k)
   peak=max(stable[k]['amounts'])
   excess=expected[k]-debited[k]
   if excess>peak:
    snapshot=dict(step=t['step'],source=k,request=n,**stable[k],
                  beyondPaid=excess,shortAtPriorPeak=excess-peak)
    if k[:2] in feeds:
     after_feed.append(dict(snapshot,plannedChange=feeds[k[:2]]))
    else:flat.append(snapshot)
  if k in delayed and len(delayed[k]['candidatePickups'])<4:
   delayed[k]['candidatePickups'].append(dict(step=t['step'],request=n))
  if prior and k[2]==prior['source'][2]:
   related.append((t['step'],k,n,expected[k]))
  if prior and k==prior['source']:
   # Compare to the same location after paid quantities. A full source in a
   # different execution has no credit. Show matches even if the order shrank.
   used=expected[k]-debited[k]
   if used>0:
    risk.append(dict(step=t['step'],request=n,cumulativeBeyondReceipts=used,
                     vsBlockedStock=used-prior['available'],unchangedThroughBlock=diff>prior['controlStep'] and t['step']==prior['controlStep']))
 return dict(blockedControl=prior,sameSource=risk[:4],sourcesRequested=len(expected),
             stableControlSourcesChecked=len(checked),shortAtControlSnapshots=flat,
             recheckAfterPlannedChange=after_feed,
             pickupBatches=pickup_batches(related,risk,prior,debited),
             paidAfterWaiting=sorted((v for v in delayed.values() if v['candidatePickups']),
                                     key=lambda v:-v['ticks'])[:4],
             sourcesBeyondControl=sum(n>debited[k]for k,n in expected.items()))

def repeat_draws(reference,proposed,paid,first):
 """Scenario only. Stop at the first unmatched variable pickup.

 Match the full ordered withdrawal history of this source and item, including
 quantities. The character has no guarantee a machine will reproduce a draw.
 """
 actual={i:(k,n) for i,k,n in paid if i>=first}
 by_source={};seen=Counter();diverged=set()
 for t in reference:
  if t['action']=='extract' and t['step'] in actual:
   k,n=actual[t['step']]
   need(k==sender(t),'control receipt mismatch')
   by_source.setdefault(k,[]).append((t['request']['count'],n,t['step']))
 rewritten=[];assumptions=[]
 for t in proposed:
  if t['action']=='extract':
   k=sender(t);q=t['request']['count'];j=seen[k];seen[k]+=1
   chain=by_source.get(k,[])
   if j>=len(chain) or q!=chain[j][0]:diverged.add(k)
   if q=='all' and k not in diverged:
    _,n,old=chain[j]
    if pos(n):
     assumptions.append(dict(step=t['step'],controlStep=old,source=k,amount=n))
     t=dict(t,request=dict(t['request'],count=n))
  rewritten.append(t)
 return rewritten,assumptions

def draw_buffers(folder,used,oldrows,newrows,limit):
 """Compute the control's observed inventory low before its next draw of the item.

 A sensitivity check, keeping other transfers and craft completions fixed.
 Never a promise about what will be in any container in the next game.
 """
 selected={row['controlStep']:row for row in used}
 active={};summary=[]
 def finish(item,next_draw):
  if item not in active:return
  row=active.pop(item)
  row['nextControlDraw']=next_draw
  row['neededToMatchReceipts']=max(0,row['amount']-row['observedLow'])
  summary.append(row)
 with (folder/'profile/script-output/route.jsonl').open('rb') as fp:
  for line in fp:
   event=json.loads(line)
   if event['event']!='done':continue
   i=event['step']
   if i>=limit:break
   if event['action']=='extract':
    order=json.loads(oldrows[i])
    item=order['request']['item']
    finish(item,i)
    if i in selected:
     match=selected[i]
     need(match['amount']==event.get('moved') and sender(order)==match['source'],'draw drift')
     active[item]=dict(match,observedLow=event['inventory'].get(item,0),lowStep=i,unchangedOrders=True)
   for item,row in active.items():
    amount=event['inventory'].get(item,0)
    if amount<row['observedLow']:row.update(observedLow=amount,lowStep=i)
    if row['unchangedOrders']:
     j=i+row['step']-row['controlStep']
     if j>=len(newrows) or (oldrows[i]!=newrows[j] and dict(json.loads(oldrows[i]),step=j)!=json.loads(newrows[j])):
      row['unchangedOrders']=False
   if i+1==limit:break
 for item in list(active):finish(item,None)
 need(len(summary)==len(used),'missing draw receipts')
 return sorted(summary,key=lambda r:r['step'])

def lost_chest(folder,command,stop,last_draw,newrows):
 """Attribute a missing one-tile chest only after a paid draw and a logged loss."""
 if not stop or command['action']!='extract' or stop['event']!='blocked' or stop.get('moved',0):return None
 key=sender(command);x,y,item,entity=key
 if entity not in ('iron-chest','wooden-chest','steel-chest') or stop.get('why')!='no_entity:'+entity:return None
 path=folder/'profile/script-output/losses.jsonl'
 if key not in last_draw or not path.is_file() or path.stat().st_size>1048576:return None
 try:
  losses=[r for r in map(json.loads,path.read_bytes().splitlines()) if r['asset']==entity
          and r['position']=={'x':x+0.5,'y':y+0.5} and last_draw[key]<r['tick']<stop['raw_tick']]
 except (KeyError,ValueError,TypeError):return None
 if len(losses)!=1:return None
 hit=losses[0]
 requests=[t['step'] for t in map(json.loads,newrows) if t['action']=='extract' and sender(t)==key]
 return dict(controlStep=command['step'],source=key,lastPaid=last_draw[key],
             lossTick=hit['tick'],by=hit.get('by'),candidateDraws=requests,
             advisoryOnly=True)

def screen(control,candidate,through=None):
 d,lane=locate(control)
 need(through is None or type(through)is int and through>=0,'invalid receipt cutoff')
 need(d.resolve()==d and (d/'mods/one-engineer_1.0.0').resolve()==d/'mods/one-engineer_1.0.0','control path')
 need(sha((d/'start.zip').read_bytes())==START[lane] and sha((d/'mods/one-engineer_1.0.0/curriculum.lua').read_bytes())==ACTOR,'engine inputs')
 candidate=Path(candidate).resolve()
 for folder,expected in [(G,'guide'),(Z,'fixed')]:
  if folder in candidate.parents:need(lane==expected,'different map family')
 old=readplan(d/'plan.jsonl');raw=readplan(candidate)
 if candidate.name=='plan.jsonl' and (candidate.parent/'start.zip').exists():
  need(sha((candidate.parent/'start.zip').read_bytes())==START[lane],'different map')
 prior=None;lost=None
 paid=[];waits=[];shortage=None;last_draw={}
 if lane=='guide':
  audit=load(d/'audit.json');decl=load(d/'declaration.json')
  need(audit['checkedOpening']is True and audit['run']==control and audit['actorSha']==ACTOR and decl['save']==START[lane] and decl['seed']==4226423258 and decl['plan']==sha(old),'guide provenance')
  done=audit['commandsCompleted']
 else:
  v=load(d/'supply-result.json');meta=load(d/'metadata.json')
  need(meta['route_source']==sha(old) and meta['save']==START[lane] and meta['mode']=='unscored training' and v['id']==control and v['checkpoint'] is None and v['state'] in ('cut','passed') and not v.get('infrastructure'),'fixed provenance')
  done=v['step']+int(v['state']=='passed')
 oldrows=old.splitlines();newrows=raw.splitlines()
 diff=next((i for i,(u,v)in enumerate(zip(oldrows,newrows))if u!=v),min(len(oldrows),len(newrows)))
 stop=min(diff,done)
 if through is not None:stop=min(stop,through+1)
 lookup={};pre=None;ref=None;hits=0
 limit=done if through is None else min(done,through+1)
 if Path(candidate).resolve()==(d/'plan.jsonl'):limit=stop
 need(stop>0 and 0<=limit<=len(oldrows),'no shared prefix')
 with (d/'profile/script-output/route.jsonl').open('rb') as fp:
  while hits<limit:
   line=fp.readline()
   if not line:break
   a=json.loads(line)
   if a['event']=='wait' and a.get('action')=='extract' and a.get('step')==hits and shortage is None:
    if (a.get('why')or '').startswith(('short:', 'source_empty:')):
     shortage=a
   if a['event']!='done':continue
   order=json.loads(oldrows[hits])
   need(a['step']==hits==order['step'] and order['accepted']is True and a['action']==order['action'] and a['raw_tick']==a['tick']+751,'receipt drift')
   if order['action']=='extract' and pos(a.get('moved')):
    paid.append((hits,sender(order),a['moved']))
    last_draw[sender(order)]=a['raw_tick']
    if shortage and a['moved']==order['request']['count'] and a['raw_tick']>shortage['raw_tick']:
     waits.append(dict(controlStep=hits,source=sender(order),moved=a['moved'],
                       initialShortage=shortage['why'],ticks=a['raw_tick']-shortage['raw_tick']))
   shortage=None
   record_mine(lookup,order,pre,a['inventory'])
   pre=a['inventory']
   hits+=1
   if hits<=stop and type(a['queue'])is int and a['queue']==0:ref=a
  if limit==done and done<len(oldrows) and through is None:
   trail=[]
   for line in fp:
    rec=json.loads(line)
    if rec['step']!=done:break
    if rec['event']=='wait':trail.append(rec)
    if rec['event']=='blocked':
     terminal=json.loads(oldrows[done])
     prior=unmet(terminal,rec)
     if lane=='guide' and terminal['step']==rec['step'] and rec['action']=='extract':
      lost=lost_chest(d,terminal,rec,last_draw,newrows)
     if prior:
      window=stock_window(terminal,prior,trail+[rec])
      if window:prior['observedStock']=window
      estimate=refill(terminal,prior,trail)
      if estimate:prior['refillIfUnchanged']=estimate
     break
 need(hits==limit and ref is not None,'no common queue-empty receipt')
 first=ref['step']+1
 report={'sameLocation':0,'variableDrops':0}
 forecast=project(ref['inventory'],assumed(map(json.loads,newrows[first:]),lookup,report),first)
 stable=stable_sources(d,last_draw) if lane=='guide' and through is None and candidate!=d/'plan.jsonl' else {}
 sourcing=supply(paid,map(json.loads,newrows[first:first+forecast['projected']]),first,prior,diff,waits,stable)
 if lost:sourcing['lostSource']=lost
 out=dict(coverage='partial' if forecast['stoppedAt'] else 'modeled',withdrawalReview=sourcing,mining=report,control=control,lane=lane,openingSHA=START[lane],planSHA=sha(raw),firstDifference=diff,receipt=first-1,rawTick=ref['raw_tick'],orders=len(newrows),advisoryOnly=True,**forecast)
 if (forecast['stoppedAt']or{}).get('reason')=='variable transfer' and through is None and candidate!=d/'plan.jsonl':
  changed,assumptions=repeat_draws(map(json.loads,oldrows[first:limit]),map(json.loads,newrows[first:]),paid,first)
  if assumptions and assumptions[0]['step']==forecast['stoppedAt']['step']:
   replay=project(ref['inventory'],assumed(changed,lookup,Counter()),first)
   used=[row for row in assumptions if row['step']<first+replay['projected']]
   trace=sha(json.dumps(used,sort_keys=True).encode())
   buffers=draw_buffers(d,used,oldrows,newrows,limit)
   out['ifPriorDrawsRepeat']=dict(conditionalOnly=True,matched=len(used),assumptionsSHA=trace,
     controlBuffers=[b for b in buffers if b['neededToMatchReceipts']>0],
     firstAssumption=used[0],lastAssumption=used[-1],projected=replay['projected'],
     firstGap=replay['firstGap'],stoppedAt=replay['stoppedAt'],
     withdrawalReview=supply(paid,changed[:replay['projected']],first,prior,diff,waits,stable))
 return out
if __name__=='__main__':
 import argparse
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('control');a.add_argument('candidate',type=Path)
 a.add_argument('--through',type=int)
 a.add_argument('--compare',type=Path,help='Check whether a previous review covers the current orders while repricing them')
 args=a.parse_args()
 out=screen(args.control,args.candidate,args.through)
 if args.compare:
  status=compare_plan(load(args.compare),readplan(args.candidate))
  need(status['currentSHA']==out['planSHA'],'plan changed during pricing')
  out['priorReview']=status
 print(json.dumps(out,indent=2))

