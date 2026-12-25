from pathlib import Path
import json,hashlib
if not __debug__:raise RuntimeError('Run without -O')
root=Path(__file__).resolve().parent
def get(k):return (root/k).read_bytes()
def load(k):return json.loads(get(k))
def sha(b):return hashlib.sha256(b).hexdigest()
v=load('match.json')
for k,h in load('sha256.json').items():
 assert sha(get(k))==h,k
for k,f in [('decisions','decision.txt'),('events','route.jsonl')]:
 control=get('fresh/'+f)
 first=get('prefix/'+f)
 assert sha(control)==v[k]['sha256']
 assert control==first+get('resume/'+f)
 assert control.count(b'\n')==v[k]['total'] and first.count(b'\n')==v[k]['prefix']
print('Matched 377,249 decision rows and 9,108 route events byte for byte.')
assert get('fresh/plan.jsonl')==get('resume/plan.jsonl') and sha(get('fresh/plan.jsonl'))==v['plan']
p=list(map(json.loads,get('fresh/plan.jsonl').splitlines()))
done=[x for x in map(json.loads,get('fresh/route.jsonl').splitlines())if x['event']=='done']
assert len(done)==len(p)==8640 and done[4687]['raw_tick']==167728 and done[-1]['raw_tick']==374905
assert all(a['step']==b['step']==i and a['action']==b['action'] for i,(a,b)in enumerate(zip(p,done)))
for d,cp in [('fresh',None),('resume',v['prefix'])]:
 r=load(d+'/supply-result.json')
 assert r['checkpoint']==cp and r['id']==v[d] and r['measured']['tick']==378000 and r['state']=='passed'
 assert r['decision']==sha(get(d+'/decision.txt'))
assert get('fresh/progress-items.jsonl')==get('resume/progress-items.jsonl')
s=list(map(json.loads,get('fresh/progress-items.jsonl').splitlines()))
assert [r['tick']for r in s]==[m*3600 for m in range(60,106)]
assert s[-1]['purple_used']==11 and all(r['yellow']==r['yellow_used']==r['rocket_parts']==0 for r in s)
print('8,640 completed orders. All 46 minute samples match through minute 105. No win.')
