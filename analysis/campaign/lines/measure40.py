"""Downstream verification without launch or score injection."""
from pathlib import Path
import json,sys,hashlib
from match32 import analyze,read,require
def test40(extension,ref,base,trial,meter,recipes):
 def script(f):return f if (f/'decision.txt').exists()else f/'profile/script-output'
 hist=script(trial);d=script(extension)
 v=list(read(extension/'plan.jsonl'));short=list(read(trial/'plan.jsonl'))
 require(v[:len(short)]==short and len(short)==2940,'32 orders changed')
 with (hist/'decision.txt').open('rb')as a,(d/'decision.txt').open('rb')as b:
  count=0
  for line in a:
   require(line==b.readline(),'32 decision mismatch '+str(count));count+=1
 require(count==114449,'incomplete 32 decisions')
 states={z['step']:z for z in read(d/'route.jsonl') if z['event']=='done'}
 prev={z['step']:z for z in read(hist/'route.jsonl') if z['event']=='done'}
 require(all(states[i]==x for i,x in prev.items()) and len(prev)==2932,'paid branch')
 x=analyze(extension,ref,base,meter,recipes,144000)
 x['prefix32']=count;x['labReceipts']=[];x['requests']=[];x['caughtUp']=[]
 carry={};newlabs=[]
 for i,row in states.items():
  if i<2932:continue
  req=v[i]['request'];op=v[i]['action'];stock=row['inventory'];before=states[i-1]['inventory']
  if i<=2939:
   x['caughtUp'].append([i,op,req['item'],row['raw_tick'],row.get('moved'),row['queue']])
  if i==2933:
   require(op=='craft' and req['item']=='lab' and req['count']==6 and row['queue']>0,'lab queue')
  if op=='research':x['requests'].append([i,req['technology'],row['raw_tick']])
  if op=='build'and req['name']=='lab':
   newlabs.append([i,row['raw_tick'],req['anchor'],before.get('lab',0),stock.get('lab',0)])
  if not carry and stock.get('lab',0)>=6:carry=dict(i=i,tick=row['raw_tick'],labs=stock['lab'])
 if 2939 in states:
  require(states[2932]['moved']==113 and all(states[i].get('moved',0)>0 for i in [2934,2935,2936,2937,2938,2939]),'old pending')
 x['labReceipts']=newlabs;x['sixInBag']=carry
 x['sites']={}
 for z in read(d/'machines.jsonl'):
  if z['tick'] in (126000,129600,144000):
   x['sites'][z['tick']]=[[m['x'],m['y'],m['status']] for m in z['machines']if m['name']=='lab']
 return x
def check(root):
 sys.path.insert(0,str(root/'observer'));import launch_outlook as m
 x=test40(root/'downstream',root/'nearbank',root/'crossfeed',root/'continuation',m,json.loads((root/'recipes/recipes.json').read_bytes()))
 require(json.loads(json.dumps(x))==json.loads((root/'outcome40.json').read_bytes()),'downstream results')
 print('Through 40m',x['prefix32'],x['last'],x['raw'],len(x['labReceipts']),x['delta'].get(144000))
if __name__=='__main__':check(Path(__file__).resolve().parent)
