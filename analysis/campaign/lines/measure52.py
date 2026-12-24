"""Compare paid Crossfeed oil extension against the same-start Nearbank."""
from pathlib import Path
import sys,hashlib,json
from collections import Counter
from match32 import read,require,analyze
def trace(folder):
 return folder if (folder/'route.jsonl').is_file() else folder/'profile/script-output'
def values(d):
 return {r['step']:r for r in read(d/'route.jsonl') if r['event']=='done'}
def extra(folder,series):
 out=trace(folder);orders=list(read(folder/'plan.jsonl'))
 done=values(out)
 gates={x['tick']:x for x in read(out/'gates.jsonl')};rows={x['tick']:x for x in read(out/'supply.jsonl')}
 costs=[]
 for n,v in done.items():
  if v['raw_tick']<=143392:continue
  p=orders[n];r=p['request'];k=r.get('name')or r.get('item')or r.get('technology')
  if p['action']=='research' or (p['action']=='build' and k in ('lab','pumpjack','oil-refinery','chemical-plant')) or k=='plastic-bar' and p['action']in ('extract','insert'):
   costs.append([n,v['raw_tick'],p['action'],k,v.get('moved')])
 table={}
 for t in sorted(set(series)&set(gates)):
  if t<144000 or t>187200:continue
  g=gates[t];s=rows[t];z=series[t];labs=z['lab']
  table[t//3600]=dict(tick=t,complete=s['step'],mandatory=z['score'],laboratories=sum(labs.values()),working=labs.get('working',0),short=labs.get('missing_science_packs',0),boilers=z['boiler'],iron=s['iron'],copper=s['copper'],circuits=s['circuits'],steel=g['steelMade'],red=s['red'],redUsed=g['redUsed'],green=g['green'],greenUsed=g['greenUsed'],crude=g.get('crude'),gas=g.get('gas'),plastic=g.get('plastic'),sulfur=g.get('sulfur'),blue=g.get('blue'),tech=s['research'],progress=s['progress'])
 for v in table.values():
  if v['tech']=='-':
   v['mandatory']=None
   v['caution']='No active research. The current tech cannot identify completed work.'
 first=next((t for t in sorted(gates) if gates[t].get('crude',0)>0),None)
 return dict(timeline=table,receipts=costs,firstCrudeSample=first if first and first<=187200 else None)
def measure(run,prior,baseline,early,meter,recipes):
 s=trace(run);p=trace(prior)
 q=list(read(run/'plan.jsonl'));u=list(read(prior/'plan.jsonl'))
 require(len(q)==5159 and len(u)==3945 and q[:len(u)]==u,'40m commands')
 with (s/'decision.txt').open('rb')as a,(p/'decision.txt').open('rb')as b:
  n=0;idle=0
  for line in b:
   if n==142642:
    require(line.split()[1:3]==[b'3945',b'idle'],'expected only idle tail')
    idle+=1;continue
   require(line==a.readline(),'decision '+str(n));n+=1
 require(n==142642 and idle==607,'decision count')
 curr=values(s);old=values(p)
 require(len(old)==3945 and all(curr[i]==e for i,e in old.items()),'40m signed events')
 result=analyze(run,baseline,early,meter,recipes,187200)
 summary={k:result[k]for k in ('last','raw','total','queue','pending','modeledCompletion','inventory','mismatch','queueMismatch')}
 summary['trial']=extra(run,result['observed']);summary['nearbank']=extra(baseline,result['control'])
 summary.update(decisions=n,replacedIdle=idle,transfers=[x for x in result['paid']if x[0]>=3945])
 summary['delta']={}
 for m,r in summary['trial']['timeline'].items():
  b=summary['nearbank']['timeline'][m]
  summary['delta'][m]={k:round(v-b[k],4) for k,v in r.items()if isinstance(v,(int,float)) and isinstance(b[k],(int,float)) and k not in ('tick','complete','progress')}
 return summary
def check(folder):
 sys.path.insert(0,str(folder/'observer'));import launch_outlook as meter
 x=measure(folder/'oil',folder/'downstream',folder/'nearbank',folder/'crossfeed',meter,json.loads((folder/'recipes/recipes.json').read_bytes()))
 require(json.loads(json.dumps(x))==json.loads((folder/'outcome52.json').read_bytes()),'oil summary')
 print('Oil',x['decisions'],x['last'],x['raw'],len(x['transfers']),x['delta'].get(52))
if __name__=='__main__':check(Path(__file__).resolve().parent)

