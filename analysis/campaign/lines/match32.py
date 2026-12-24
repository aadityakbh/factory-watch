"""Read only. Compare the paid continuation with both historical controls at the same clocks."""
from pathlib import Path
from collections import Counter
import json,sys,hashlib
from service_cost import read,require,expand
def analyze(f,reference,previous,meter,recipes,stop=115200):
 path=f/'plan.jsonl';oldpath=previous/'plan.jsonl'
 q=list(read(path));pre=list(read(oldpath))
 require(q[:2092]==pre and len(pre)==2092,'preserve paid route')
 require(all(x['action']!='launch-rocket'for x in q),'short only')
 def source(g):return g if (g/'route.jsonl').is_file()else g/'profile/script-output'
 out=source(f);old=source(previous)
 a={v['step']:v for v in read(out/'route.jsonl')if v['event']=='done'}
 baseline={v['step']:v for v in read(old/'route.jsonl')if v['event']=='done'}
 require(all(a[i]==baseline[i]for i in range(2092))and a[2091]['raw_tick']==86025,'prefix payments')
 with (out/'decision.txt').open('rb')as x,(old/'decision.txt').open('rb')as y:
  for i in range(1+a[2091]['tick']):
   row=x.readline()
   require(row and row==y.readline(),'diverged at decision '+str(i))
 ledger=[];done=51665;made=[];mismatch=[];teardown=[]
 resizes={t['step']:int(t['why'].split('->')[-1])for t in read(out/'route.jsonl')if t['event']=='resize'}
 for i in range(1127,max(a)+1):
  e=q[i];op=e['action'];v=e['request'];k=v.get('item');s=a[i];prior=a[i-1]
  if op=='craft':
   n=resizes.get(i,v['count']);_,work=expand(recipes,prior['inventory'],k,n)
   done=max(done,s['raw_tick'])+sum(round(60*recipes[item]['time']+1)*cnt for item,cnt in work.items())
   duration=round(60*recipes[k]['time']+1)
   for j in range(n):made.append((k,done-j*duration,recipes[k]['count']))
  if i==2091:require(done==91566,'charged prefix')
  if i<2092:continue
  if (done>s['raw_tick'])!=(s['queue']>0):teardown.append(i)
  if op not in ('insert','extract'):continue
  n=s['moved'];change=s['inventory'].get(k,0)-prior['inventory'].get(k,0)
  crafted=sum(cnt for key,t,cnt in made if k==key and prior['raw_tick']<t<=s['raw_tick'])
  if change-crafted!=(n if op=='extract'else -n)or n<=0 or v['count']not in ('all',n):mismatch.append([i,k,n,change,crafted])
  ledger.append([i,s['raw_tick'],op,k,v['entity'],n,change,crafted])
 def timeline(g):
  script=source(g);plan=g/'plan.jsonl'
  orders=meter._orders(plan,meter._stamp(plan));require(bool(orders),'queue')
  gates={z['tick']:z for z in read(script/'gates.jsonl')}
  inst={v['tick']:v['machines']for v in read(script/'machines.jsonl')if 86400<=v['tick']<=stop}
  hist={}
  for v in read(script/'supply.jsonl'):
   t=v['tick']
   if t not in inst:continue
   g=gates.get(t,{})
   step={k:v.get(k)for k in ('iron','copper','circuits','research','mining','red')}
   step.update({k:g.get(k)for k in ('greenUsed','green','redUsed','steelMade','engine')})
   credit=meter._credit(v,g,orders)
   step['score']=round(credit,4) if credit is not None else None
   if stop>115200:step['progress']=v['progress']
   for kind in ('lab','boiler','stone-furnace','electric-mining-drill'):
    step[kind]=Counter(x.get('status')for x in inst[t]if x['name']==kind)
   hist[t]=step
  return hist
 got=timeline(f);ref=timeline(reference);end=a[max(a)];rem=max(a)+1
 delta={t:{k:round(v[k]-ref[t][k],4)for k in ['score','iron','copper','circuits','greenUsed','redUsed','steelMade']if k in v and v[k]is not None and ref[t].get(k)is not None}for t,v in got.items()}
 return dict(last=max(a),raw=end['raw_tick'],total=len(q),queue=end['queue'],inventory=end['inventory'],modeledCompletion=done,
  prefixDecisions=a[2091]['tick']+1,paid=ledger,mismatch=mismatch,queueMismatch=teardown,
  pending=q[rem]if rem<len(q)else None,observed=got,control=ref,delta=delta)
def check(root):
 sys.path.insert(0,str(root/'observer'))
 import launch_outlook as m
 x=analyze(root/'continuation',root/'nearbank',root/'crossfeed',m,json.loads((root/'recipes/recipes.json').read_bytes()))
 require(json.loads(json.dumps(x))==json.loads((root/'outcome32.json').read_bytes()),'results')
 print('Matched 32-minute check',x['last'],x['raw'],len(x['paid']),x['delta'].get(115200))
if __name__=='__main__':check(Path(__file__).resolve().parent)
