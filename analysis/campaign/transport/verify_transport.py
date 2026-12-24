"""Portable checks, no Factorio or network needed. Run from the unpacked archive."""
from pathlib import Path
import gzip,hashlib,math,json,subprocess,sys
from collections import Counter
D=Path(__file__).resolve().parent
def load(k):return json.loads((D/k).read_bytes())
def require(condition,why):
 if not condition:raise ValueError(why)
manifest=load('manifest.json')
for k,v in manifest.items():
 require(hashlib.sha256((D/k).read_bytes()).hexdigest()==v,k)
raw=gzip.decompress((D/'anvil.jsonl.gz').read_bytes())
info=load('comparison.json')
require(hashlib.sha256(raw).hexdigest()==info[-1]['sha'],'source sha')
p=[json.loads(r)for r in raw.splitlines()]
del raw
require(len(p)==135436 and all(a['accepted'] and i==a['step']for i,a in enumerate(p)),'orders')
require(p[-1]['action']=='launch-rocket','missing terminal order')
R=load('recipes.json');caps=load('stacks.json')
e=load('start.json')
require(e['step']==7798 and e['raw_tick']==331451 and e['queue']==0,'boundary')
def delta(a):
 r=a['request'];op=a['action']
 if op=='craft':
  k=r['item'];n=r['count'];v=R[k]
  return {**{x:-y*n for x,y in v['inputs'].items()},k:v['count']*n}
 if op in ('insert','extract'):return {r['item']:r['count']*(1 if op=='extract' else -1)}
 if op=='build':return {r['name']:-1}
 if op=='mine':return a['observed']['items']
 require(op in ('research','launch-rocket','set-recipe'),'unknown op')
 return {}
def time_of(seq,offset):
 t=0;count=0;last=None;forced=0;pending=0
 for j in seq[offset:]:
  z=p[j];r=z['request']
  if z.get('wait_crafts'):forced+=pending;pending=0
  if z['action']=='craft' and r['item']!='stone-furnace':pending+=r['count']*R[r['item']]['time']
  if z['action'] not in ('insert','extract'):continue
  count+=1;a=z.get('observed_position')
  if a is None:continue
  pt=(a['x'],a['y'])
  if last is not None:
   d=math.floor(max(0,math.dist(last,pt)-.46000001)*1e6)
   t+=max(1,math.ceil(d/250000))
  last=pt
 return dict(commands=len(seq)-offset,forcedHand=math.floor(60*forced),movement=max(t,count-1))
def check(label,data):
 seq=list(range(len(p)))
 if label!='original':
  for dest,src in load(label+'-permutation.json'):seq[dest]=src
 require(sorted(seq)==list(range(len(p))) and all(n==x for n,x in enumerate(seq[:7799])),'permutation')
 bag=Counter(e['inventory']);hi=0;site={};last=7798
 for n in range(7799,len(seq)):
  j=seq[n];z=p[j];op=z['action']
  if op in ('insert','extract'):
   t=z['request']['entity'];key=t['x'],t['y']
   require(j>site.get(key,-1) and j>last,'entity chronology or crossed boundary')
   site[key]=j
  else:
   require(n==j,'nontransfer changed')
   last=n
  diff=delta(z);bag.update(diff)
  require(all(bag[k]>=0 for k in diff),'unfunded step '+str(n))
  hi=max(hi,sum((v+caps[k]-1)//caps[k]for k,v in bag.items()if v))
 require(not +bag and hi==data['ledger']['peak'] and hi<=80,'terminal/slots')
 for start,k in [(0,'full'),(7799,'remaining')]:
  ticks=time_of(seq,start)
  require(ticks==data[k]['boundsTicks'],'bound '+label)
  require(max(ticks.values())>540000,'infeasible')
 print(label,data['full']['boundsTicks']['movement'],'transfer ticks,',hi,'slots')
for label,row in load('freight-bounds.json').items():
 if not label.startswith('belt'):check(label,row)
kit=load('robot-v1/bill.json')
require(not kit['nativeRobotProof']and kit['starter']['debits']['lubricant']==15,'no live robot proof')
line=load('robot-v1/manual-line.json')
require(line['stockSamples']['75600']['held']==125,'manual evidence')
subprocess.run([sys.executable,'-B','flow.py'],cwd=D/'robot-v1',check=True)
print(len(manifest),'hashes checked. Offline only. No native win.')
