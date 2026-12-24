"""Reconcile real changes in character inventory including asynchronous craft completions."""
from pathlib import Path
from collections import Counter
from service_cost import read,expand,require
import json
def paid(f,recipes):
 p=list(read(f/'plan.jsonl'));root=f if (f/'route.jsonl').exists()else f/'profile/script-output'
 r={x['step']:x for x in read(root/'route.jsonl')if x['event']=='done'}
 require(len(r)>=2092 and r[1126]['queue']==0 and r[1126]['raw_tick']==51665 and r[2091]['raw_tick']==86025,'opening')
 end=51665;production=[];payments=[];extra=[]
 for i in range(1127,2092):
  a=p[i];v=a['request'];k=v.get('item');s=r[i];prev=r[i-1]
  if a['action']=='craft':
   n=v['count'];debts,work=expand(recipes,prev['inventory'],k,n)
   end=max(s['raw_tick'],end)+sum(int(60*recipes[x]['time']+1)*m for x,m in work.items())
   duration=round(60*recipes[k]['time']+1)
   for j in range(n):production.append((k,end-j*duration,recipes[k]['count']))
  require((s['queue']>0)==(end>s['raw_tick']),'queue at '+str(i))
  if a['action'] not in ('insert','extract'):continue
  m=s['moved'];requested=v['count']
  require(m>0 and (requested=='all' or requested==m),'partial at '+str(i))
  change=s['inventory'].get(k,0)-prev['inventory'].get(k,0)
  made=sum(n for item,t,n in production if item==k and prev['raw_tick']<t<=s['raw_tick'])
  require(change-made==(m if a['action']=='extract'else -m),'payment at '+str(i))
  if made:extra.append((i,k,change,m,made))
  payments.append([i,s['raw_tick'],a['action'],v['entity'],k,m,change,made])
 require(len(payments)==622 and len(extra)==7 and end==91566,'count')
 east=[a for a in payments if 1959<=a[0]<=1970];north=[a for a in east if a[3]['y']==-96 and p[a[0]]['observed']['entity']=='iron-chest']
 require(all(a[2]=='extract'and a[4]=='iron-plate' and a[5]==a[6]for a in east)and len(east)==12 and len(north)==6,'actual sources')
 require(sum(a[5]for a in north)==608 and sum(a[5]for a in east)==1207,'total')
 require([a[5]for a in payments if a[3]==dict(x=-72,y=-86) and a[2]=='extract']==[110,60],'west')
 require([a[5]for a in payments if a[3]==dict(x=46,y=-94)and a[2]=='insert']==[96,60],'buffer')
 require(r[2091]['queue']==3,'last queue')
 return dict(steps=2092,overlap=extra,clock=end,closing=r[2091]['inventory'],verified=payments)
if __name__=='__main__':
 root=Path(__file__).resolve().parent
 x=paid(root/'crossfeed',json.loads((root/'recipes/recipes.json').read_bytes()))
 print('Crossfeed receipts',len(x['verified']),len(x['overlap']))
