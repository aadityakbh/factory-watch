"""Verify the historical prefix and the *actual* cost of a single staged tap. No game access."""
import hashlib, json,sys
from pathlib import Path
def load(p):return json.loads(p.read_bytes())
def read(p):
 with p.open() as f:
  for line in f:
   if line.strip(): yield json.loads(line)
def check(v,k):
 if not v:raise ValueError(k)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify(cal,guide):
 # Expect a dir containing plan, route and decision, or the original layout.
 c=cal/'profile/script-output'if (cal/'profile/script-output').is_dir()else cal
 g=guide/'profile/script-output'if (guide/'profile/script-output').is_dir()else guide
 ins=load(cal/'runner.json');res=load(cal/'result.json')
 check(res['mode']==ins['mode']=='unscored-robot-calibration'and res['scored']is False and ins['scored']is False,'scope')
 check(ins['pin']==res['pin'],'identity')
 check(sha(cal/'plan.jsonl')==ins['hashes']['plan.jsonl'],'sealed plan')
 for name in ['route.jsonl','decision.txt','robot.jsonl']:
  check(sha(c/name)==res['evidenceSHA256'][name],name)
 plan=list(read(cal/'plan.jsonl'));original=list(read(guide/'plan.jsonl'))
 check(plan[:11174]==original[:11174]and not any(x['action']=='launch-rocket'for x in plan),'opening plan or launch')
 stream=hashlib.sha256();n=0
 with (g/'route.jsonl').open('rb')as src,(c/'route.jsonl').open('rb')as dst:
  for line in src:
   z=json.loads(line)
   if z['step']>=11174:break
   check(z==json.loads(dst.readline()),'prefix route')
   n+=z['event']=='done';stream.update(json.dumps(z,sort_keys=True,separators=(',',':')).encode()+b'\n')
 check(n==11174,'prefix')
 decisions=hashlib.sha256()
 with (g/'decision.txt').open('rb')as src,(c/'decision.txt').open('rb')as dst:
  for i in range(511737):
   row=src.readline()
   check(row.endswith(b'\n')and row==dst.readline() and int(row.split()[0])==i,'decision')
   decisions.update(row)
 check(decisions.hexdigest()=='13ea8f0f38f160bb256d37a9c2e78174ddc294aaaf1ff0cf82d0bced1b0c10f5','prefix hash')
 done={r['step']:r for r in read(c/'route.jsonl')if r['event']=='done'}
 check(done[11173]['raw_tick']==512487,'prefix clock')
 receipts=[]
 for i in range(11174,len(plan)):
  if i not in done:break
  a=plan[i];k=a['request'].get('item',a['request'].get('name'));op=a['action']
  now=done[i];before=done[i-1]['inventory'];after=now['inventory']
  if op=='move':continue
  change={key:after.get(key,0)-before.get(key,0)for key in set(before)|set(after) if before.get(key,0)!=after.get(key,0)}
  receipts.append([i,now['raw_tick'],op,k,change,now['queue']])
  if op=='extract':
   check(k=='advanced-circuit' and now['moved']==change.get(k)==a['request']['count']==22 and a['request']['entity']=={'x':152,'y':-16},'pickup')
  if op=='build':
   completed=int(i>0 and plan[i-1]['action']=='craft' and plan[i-1]['request']['item']==k and done[i-1]['queue']==1 and now['queue']==0)
   check(change.get(k,0)==completed-1,'build')
  if op=='craft':
   delta={'iron-chest':{'iron-plate':-8},'passive-provider-chest':{'steel-chest':-1,'electronic-circuit':-3,'advanced-circuit':-1},'steel-chest':{'steel-plate':-8},'roboport':{'steel-plate':-45,'iron-gear-wheel':-45,'advanced-circuit':-45}}[k]
   if i and plan[i-1]['action']=='craft' and done[i-1]['queue']==1 and a.get('wait_crafts'):
    made=plan[i-1]['request']['item']
    delta[made]=delta.get(made,0)+1
   check(now['queue']==1 and all(change.get(t,0)==v for t,v in delta.items()),'bill '+k)
 pickups=[x for x in receipts if x[2]=='extract']
 check(len(pickups)<=2,'too many pickups')
 if len(pickups)==2:check(done[pickups[-1][0]]['inventory']['advanced-circuit']==46,'post receipt')
 return dict(prefix=n,routeSHA256=stream.hexdigest(),decisions=511737,decisionSHA256=decisions.hexdigest(),payments=receipts,confirmedAdvanced=22*len(pickups),lastDone=max(done),raw=done[max(done)]['raw_tick'],scored=False)
if __name__=='__main__':
 d=Path(__file__).resolve().parent
 print(json.dumps(verify(Path(sys.argv[1]) if len(sys.argv)>1 else d/'calibration', Path(sys.argv[2])if len(sys.argv)>2 else d/'guide')))
