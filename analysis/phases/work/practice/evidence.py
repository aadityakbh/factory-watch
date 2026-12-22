"""Audit saved receipts. Interim snapshots carry no result. Never calls the game."""
from pathlib import Path
from collections import Counter
from datetime import datetime
from bisect import bisect_right
import hashlib,json,sys,math,argparse
W=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(W/'grading'))
from opening_validator import check_opening
BASE={'jehor':('208617e37927094d1dec7f86ec541afdb990ae01e93b23535da7ea47115c6505',6161),
      'zaspar':('e0226f6a26cfce41daeb373fc10d72c6f82eeee2a80e3c52dc226384a8e5cf19',7141)}
def load(p):return json.loads(p.read_bytes())
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lines(p):
 if not p.exists():return []
 return [json.loads(s) for s in p.read_bytes().splitlines()if s.strip()]
def stamp(s):
 d=datetime.fromisoformat(s.replace('Z','+00:00'))
 if d.tzinfo is None:raise ValueError('missing time zone')
 return d.timestamp()
def num(x):return type(x)in(float,int)and math.isfinite(x)
def positive(n):return type(n)is int and n>0
def accepted(r):
 return r.get('ok')is True and positive(r.get('inserted'))and r['inserted']==r.get('removed') and positive(r.get('removed'))
def native(r,base):
 t=r.get('launch_tick')
 return (r.get('finished')is True and r.get('continued')is False and positive(t) and
         base['tick']<t<=r['tick'] and positive(r.get('rockets')) and r['rockets']>base['rockets'])
def receipt_pairs(data):
 subs={};ends={};duplicated=Counter();issues=[];out=[]
 for line,r in enumerate(data,1):
  key=r['job_id'];phase=r['phase']
  if phase not in ('submitted','finished') or not key:raise ValueError('bad job row')
  part=subs if phase=='submitted' else ends
  if key in part:
   if part[key][1]!=r:raise ValueError(f'Conflicting {phase} for {key}')
   duplicated[phase]+=1
   continue
  part[key]=(line,r)
  if phase=='finished':
   if key not in subs or any(subs[key][1].get(k)!=r.get(k)for k in ('action','payload','idempotency_key')):
    issues.append([line,'no matching submission']);continue
   out.append(dict(r,line_number=line))
 return out,dict(submitted=len(subs),finished=len(ends),duplicates=dict(duplicated),unmatched_submissions=len(set(subs)-set(ends)),issues=issues)
def slot_rows(job):
 a=job['action'];p=job['payload'];results=job.get('results')or []
 targets=(p['entities'] if a=='build' else p.get('targets',[p]))
 for i in range(max(len(targets),len(results))):
  q=targets[i]if i<len(targets)else None;r=results[i]if i<len(results)else None
  bad='';amount=None
  if q is None or r is None:bad='missing member'
  elif r.get('ok')is not True:bad=r.get('error')or r.get('reason')or 'unsuccessful'
  elif a=='build':
   center=r.get('actual_center')or {}
   if r.get('name')!=q.get('name')or not q.get('anchor')or r.get('requested_anchor')!=q['anchor']or not all(num(center.get(k))for k in 'xy'):bad='unverified build'
  elif a in ('insert','extract'):
   if accepted(r):amount=r['inserted']
   else:bad='no positive balanced movement'
  elif a=='craft':
   if r.get('recipe')!=q.get('item')or not positive(r.get('queued')):bad='unverified queue'
   else:amount=r['queued']
  elif a=='research'and r.get('technology')!=q.get('technology'):bad='wrong technology'
  elif a=='set-recipe'and any(r.get(k)!=q.get(k)for k in ('recipe','x','y')):bad='wrong recipe or position'
  yield dict(line=job['line_number'],slot=i,action=a,job_id=job['job_id'],at=job['at'],status=job['status'],
             ok=not bad,error=bad,amount=amount,request=q,result=r)
def summarize(jobs):
 counts=Counter();good=Counter();items=Counter();mined=Counter();placed=Counter();facing=0;firstbad=None
 for j in jobs:
  for z in slot_rows(j):
   a=z['action'];counts[a]+=1
   if not z['ok']:
    if firstbad is None:firstbad={k:z[k]for k in ('line','slot','action','request','error')}
    continue
   good[a]+=1;r=z['result'];q=z['request']
   if a=='extract':
    src=r.get('entity','')
    if 'furnace'in src:items['furnace_'+q['item']]+=z['amount']
    if src.startswith('crash-site-'):items['salvage_'+q['item']]+=z['amount']
   if a=='mine' and isinstance(r.get('items'),dict):
    src=r.get('name','')
    for key,n in r['items'].items():
     if positive(n):mined[('salvage_'if src.startswith('crash-site-')else 'other_')+key]+=n
   if a=='build':
    placed[r['name']]+=1
    if 'direction'in q and r.get('direction')!=q['direction']:facing+=1
 return dict(requested=dict(counts),successful_slots=dict(good),placements=dict(placed),directions_differ=facing,withdrawals=dict(items),mined=dict(mined),salvaged_iron=items['salvage_iron-plate']+mined['salvage_iron-plate'],first_unconfirmed_slot=firstbad)
def clock(s,r):
 if not r.get('practice_started_at'):return None
 a=s.get('practice_wall_seconds')
 if not num(a)or a<0:return None
 b=stamp(s['observed_at'])-stamp(r['practice_started_at'])
 return max(a,b) if b>=0 else None
def outcome(r,tel,target):
 b=r.get('baseline')
 result={'state':r['state'],'reason':r.get('reason'),'verified_victory':False,'record_eligible':False,'practice_target_seconds':target,'practice_before_target':None}
 if not b or not tel:
  result.update(evidence='no observations',practice_before_target=False if target else None);return result
 if b.get('rockets')!=0 or b.get('finished')is not False or b.get('continued')is not False:raise ValueError('nonempty baseline')
 previous=b['tick'];seen=-1;wall=-1;winner=None;flags=Counter()
 for s in tel:
  t=s['tick'];ts=stamp(s['observed_at'])
  if t<previous or t-b['tick']!=s['game_ticks'] or ts<seen or s['wall_seconds']<wall:raise ValueError('inconsistent clocks')
  previous=t;seen=ts;wall=s['wall_seconds']
  for key,v in [('speed',1),('connected',1),('cheat_mode',False)]:
   if s.get(key)!=v:flags[key]+=1
  if not winner and native(s,b):winner=s
 result.update(last_game_seconds=(previous-b['tick'])/60,last_sample_active_wall_seconds=wall,run_elapsed_seconds=r.get('elapsed_seconds'),sample_warnings=dict(flags))
 if winner:
  wt=clock(winner,r)
  result.update(verified_victory=True,evidence='native launch event and game victory',launch_tick=winner['launch_tick'],
    launch_game_seconds=(winner['launch_tick']-b['tick'])/60,first_victory_sample_wall=wt,
    practice_before_target=wt<target if wt is not None and target and not flags else None)
 else:
  result.update(evidence='no verified victory before observation stopped',practice_before_target=False if target else None)
 return result
def before(jobs,tel,minute):
 times=[stamp(s['observed_at'])for s in tel];early=[]
 for job in jobs:
  n=bisect_right(times,stamp(job['at']))
  if n<len(times)and tel[n]['game_ticks']<3600*minute:early.append(dict(job,opening_tick=tel[n]['game_ticks']))
 return early
def checkpoints(tel):
 rows=[]
 for m in (2,4,6,8,10,12,14,16,18,20,30,40,50,60,90,102,118):
  if not tel or tel[-1]['game_ticks']<3600*m:break
  v=next((s for s in reversed(tel) if s['game_ticks']<=3600*m),None)
  if not v or m*3600-v['game_ticks']>300:continue
  prod=v['production'];cons=v['consumption']
  rows.append(dict(minute=m,game_ticks=v['game_ticks'],burners=prod.get('burner-mining-drill',0),
    drills=prod.get('electric-mining-drill',0),iron=prod.get('iron-plate',0),copper=prod.get('copper-plate',0),
    used={k:cons.get(k+'-science-pack',0)for k in ('automation','logistic','chemical','production','utility')}))
 return rows
def audit(path, snapshot=False):
 sources={}
 def read(name):
  p=path/name
  if name!='run.json' and not p.exists():return []
  data=p.read_bytes()
  sources[name]=hashlib.sha256(data).hexdigest()
  return json.loads(data) if name=='run.json' else [json.loads(s) for s in data.splitlines() if s.strip()]
 r=read('run.json')
 if path.name!=r['id']:raise ValueError('folder/run identity')
 if not snapshot and r['state']not in ('stopped','failed','completed','timed_out','cancelled'):raise ValueError('finalized attempts only')
 jobs,meta=receipt_pairs(read('jobs.jsonl'));tel=read('telemetry.jsonl');sha=r.get('hashes',{}).get('baseline_save')
 if sha and (path/'game.zip').is_file() and sha!=digest(path/'game.zip'):raise ValueError('baseline mismatch')
 name=next((k for k,v in BASE.items()if v[0]==sha),None)
 roster=path.parent.parent/'roster.json'
 registered=load(roster)if name and roster.exists()else {}
 matched=bool(name and (path/'game.zip').is_file() and registered.get('category')=='practice' and registered.get('reference')==name and
    registered.get('baseline_sha256')==sha and registered.get('agents')==1 and registered.get('version')=='2.1.28' and
    registered.get('record_eligible')is False and r.get('versions',{}).get('factorio','').startswith('Version: 2.1.28 '))
 report=dict(run=r['id'],baseline_sha256=sha,reference=name,role=registered.get('role'),matched_practice=matched,
   runner_hashes={k:r.get('hashes',{}).get(k)for k in ('harness','instructions','control_mod','benchmark')},
   sources=sources,
   outcome=outcome(r,tel,BASE[name][1]if matched else None),jobs=meta,actions=summarize(jobs),checkpoints=checkpoints(tel))
 early=before(jobs,tel,6)
 report['first_six']=dict(actions=summarize(early),scope='Finished before a strictly later telemetry sample still below minute 6, conservative completion cutoff.')
 report['reference_checks']={}
 for k in [name]if matched else BASE:
  audit=check_opening(k,early)
  report['reference_checks'][k]=audit if matched else dict(scope='negative control only, different or unverified start',counts=audit['counts'])
 report['strategy_evidence']='reference site receipts available' if matched and report['reference_checks'][name]['counts']['matched_sites'] else 'no identified reference execution'
 report['interpretation']='An overlapping site alone does not identify the policy. The practice result is never an official record. Retain early exits in the assigned count.'
 if matched:
  check=report['reference_checks'][name];counts=check['counts'];n=check['order']['matching_prefix']
  if not tel:hint='Check the startup error before attributing anything to strategy.'
  elif not report['first_six']['actions']['salvaged_iron']:hint='Check the first salvaged iron and whether the gear order was funded.'
  elif n<counts['expected_sites']:hint=f'Inspect the receipt for reference site {n+1}, the first missing or reordered site. Check the stock actually available then.'
  elif counts['connected_pairs']<counts['expected_pairs']:hint='Inspect final drill directions and their adjacent furnaces.'
  elif not counts['connected_plate_items']:hint='Verify fuel and plate collection before drawing any output conclusion.'
  else:hint='Compare actual plate production and drill expansion against the next two-minute sample.'
  report['next_review']=hint

 if snapshot:
  report['outcome']={'state':r['state'],'scope':'Observation in progress, no outcome assigned','record_eligible':False}
  report['outcome']['observed_through']=tel[-1]['observed_at'] if tel else None
 return report,jobs
if __name__=='__main__':
 cli=argparse.ArgumentParser(description=__doc__);cli.add_argument('run',type=Path);cli.add_argument('--slots',type=Path)
 cli.add_argument('--links',type=Path,help='Write the independent route audit to a new JSONL file')
 cli.add_argument('--snapshot',action='store_true',help='Allow a read-only interim observation with no outcome assigned')
 opts=cli.parse_args();report,jobs=audit(opts.run,opts.snapshot)
 if opts.links:
  from route_receipts import read_route
  report['route_receipts'],detail=read_route(opts.run,report,jobs,slot_rows)
  with opts.links.open('x') as f:
   for row in detail:f.write(json.dumps(row,separators=(',',':'))+'\n')
 if opts.slots:
  with opts.slots.open('x') as f:
   for job in jobs:
    for z in slot_rows(job):f.write(json.dumps(z,separators=(',',':'))+'\n')
 print(json.dumps(report,indent=2))
