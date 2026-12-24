"""Run in unpacked bundle with python3 verify-line.py. No game or network required."""
from pathlib import Path
import hashlib,json,math,sys
from collections import Counter
from service_cost import read,audit,require
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D/'observer'))
import launch_outlook as meter
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_bytes())
def items(t,k):return sum(v['count']for v in t.get('output',[]) if v['name']==k)
def check():
 seals=load(D/'sha256.json')
 for name,sig in seals.items():require(sha(D/name)==sig,name)
 recipes=load(D/'recipes/recipes.json')
 m=load(D/'runs.json')
 for label,fe,cu,ec,labs,hand,walk in [('nearbank',10882,3758,896,1326.1167,646,37452),('rollout',7447,2194,379,1451.0833,405.5,27905),('peak',9573,2472,489,1387.2167,488.5,32976)]:
  f=D/label
  for q,s in [('decision.txt','decision'),('plan.jsonl','sha')]:require(sha(f/q)==m[label][s],q)
  o=meter._orders(f/'plan.jsonl',meter._stamp(f/'plan.jsonl'))
  act={x['tick']:x for x in read(f/'supply.jsonl')};g={x['tick']:x for x in read(f/'gates.jsonl')}
  r=act[86400];result=round(meter._credit(r,g.get(86400,{}),o),4)
  require((r['iron'],r['copper'],r['circuits'],result)==(fe,cu,ec,labs),'minute 24')
  if label=='nearbank':
   z=act[115200]
   require([z['iron'],z['copper'],z['circuits'],round(meter._credit(z,g.get(115200,{}),o),4)]==[19850,6468,2078,4059.9833],'32m comparison')
  a=audit(f,recipes,86399)
  require(not a['uncertain'] and not a['queueMismatches'] and a['expandedSeconds']==hand and a['total']['walking']==walk,'service '+label)
  print(label,fe,cu,ec,labs,hand,walk)
 from cross_receipts import paid
 f=D/'crossfeed'
 require(sha(f/'plan.jsonl')==m['crossfeed']['sha']==load(D/'local-review.json')['sha'] and sha(f/'decision.txt')==m['crossfeed']['decision'],'exact crossfeed')
 require(len({v['start']for v in m.values()})==1,'same starting save')
 result=paid(f,recipes)
 require(json.loads(json.dumps(result))==load(D/'cross-paid.json'),'payment ledger')
 orders=meter._orders(f/'plan.jsonl',meter._stamp(f/'plan.jsonl'))
 at={r['tick']:r for r in read(f/'supply.jsonl')}
 gates={r['tick']:r for r in read(f/'gates.jsonl')}
 require([round(meter._credit(at[t],gates[t],orders),4)for t in (72000,82800,86400)]==[841.15,1237.35,1537.35],'research trajectory')
 require([at[86400][k]for k in ['iron','copper','circuits']]==[10896,3745,888]and gates[86400]['greenUsed']==37,'crossfeed totals')
 stats=audit(f,recipes,86399)
 require(stats['expandedSeconds']==660.5 and stats['total']['walking']==36508 and not stats['queueMismatches'],'paid work')
 require(stats['uncertain']==[['pickup',1145,'iron-gear-wheel',36,30,'all']] and result['overlap'][0]==(1145,'iron-gear-wheel',36,30,6),'concurrent gear correction')
 print('Crossfeed',len(result['verified']),'payments, +211.2333 required lab-seconds at minute 24')
 from robot_deadline import calc
 require(calc(D)==load(D/'timeline/dependencies.json'),'cost and time')
 f=D/'peak';p=list(read(f/'plan.jsonl'))
 r={t['step']:t for t in read(f/'route.jsonl')if t['event']=='done'}
 require(len(p)==len(r)==1826 and r[1825]['raw_tick']==84908 and not r[1825]['queue'],'orders')
 require(not any(u['action']=='launch-rocket'for u in p),'scope')
 require(r[1157]['raw_tick']==53552 and r[993]['raw_tick']==49605,'timing')
 moved=Counter();intake=Counter();n=0
 for i in range(994,len(p)):
  if p[i]['action'] not in ('insert','extract'):continue
  a=p[i]['request'];k=a['item'];amt=r[i]['moved'];s=1 if p[i]['action']=='extract'else -1
  require(amt==a['count'] and r[i]['inventory'].get(k,0)-r[i-1]['inventory'].get(k,0)==s*amt,'delta '+str(i));n+=1
  key=(a['entity']['x'],a['entity']['y'])
  if key[0] in range(49,60,2)and key[1]in(-94,-89):
   if k=='iron-plate':moved[key,amt]+=s*amt
   if k=='coal':intake[key]-=s*amt
 require(n==574 and sorted(moved.values())==[16]*12+[18]*12+[40]*12 and list(intake.values())==[13]*12,'payments')
 ms={e['tick']:e['machines']for e in read(f/'machines.jsonl')}
 row=lambda t:[v for v in ms[t]if v['name']=='stone-furnace' and v['x'] in range(50,61,2) and v['y']in (-93,-88)]
 for minute,status,num in [(15,'no_ingredients',6),(18,'no_fuel',8),(23,'full_output',12),(24,'working',12)]:
  require(sum(v['status']==status for v in row(minute*3600))==num,'row status')
 require(not row(50400) and sum(items(v,'iron-plate')for v in row(86400))==894,'remaining')
 clk=Counter();dt=r[0]['raw_tick']-r[0]['tick']
 for line in (f/'decision.txt').open():
  a=line.split();t=int(a[0])+dt
  if not 49605<t<=86399:continue
  k=a[2].split(':')[0];clk[k]+=1
  if k=='approach' and p[int(a[1])]['request'].get('item')=='coal':clk['toCoal']+=1
 require([clk[k]for k in ('approach','toCoal','transferring','idle')]==[24876,13300,8426,1491],'decisions')
 print('Peak',n,'exact transfers,',sum(moved.values()),'collected, 894 remaining')

 c=load(D/'copper-contract.json')
 require(c['parent']==sha(f/'plan.jsonl') and c['startingBagIfPaid']==r[1825]['inventory'],'contract initial')
 new=sum(a['action']=='build'and a['request']['name']=='stone-furnace'for a in c['moves'])
 pulls=Counter()
 for a in c['moves']:
  if a['action']=='extract':pulls[a['request']['item']]+=a['request']['count']
 require(new==16 and pulls['copper-plate']==390 and pulls['iron-plate']==0,'fixed contract')
 for k,site,held,produced,extra,cap in [('iron-plate',75,4871,9573,0,12202),('copper-plate',19,1126,2472,16,5236)]:
  stores=[items(u,k)for u in ms[86400]if u['name']=='stone-furnace'and items(u,k)]
  require(len(stores)==site and sum(stores)==held and produced+(site+extra)*100-held+pulls[k]==cap,'space')
 print('Output caps 12202 iron and 5236 copper under the priced branch')
 tag=D/'guide'
 paid={t['step']:t for t in read(tag/'route.jsonl') if t['event']=='done'}
 src=list(read(tag/'plan.jsonl'))
 b=load(tag/'pickup-check.json')
 require(sha(tag/'plan.jsonl')==b['plan'] and sha(tag/'pickup.jsonl')==b['sha'],'guide hashes')
 require(paid[11173]==b['after'] and paid[11173]['queue']==0 and paid[11173]['raw_tick']==512487,'branch')
 for i,k,num in [(10382,'battery',2),(10461,'electric-engine-unit',1),(11006,'flying-robot-frame',1),(11018,'construction-robot',1)]:
  require(paid[i]['moved']==num==paid[i]['inventory'][k]-paid[i-1]['inventory'].get(k,0),'hardware evidence')
 require(src[11016]['request']['recipe']=='construction-robot' and paid[11135]['inventory']['construction-robot']==2,'unlock')
 require(all(paid[i]['inventory'].get('advanced-circuit')==2 for i in range(11018,11495)),'original count')
 for i,x,y,name in [(9341,152,-18,'transport-belt'),(9369,152,-15,'small-electric-pole'),(9372,153,-17,'inserter')]:
  require(src[i]['request']['name']==name and src[i]['request']['anchor']==dict(x=x,y=y),'tap alignment')
 require(len(b['sampleHistory'])==8,'history')
 for entry in b['sampleHistory']:
  cells=entry['points'];bits=[v for w in cells for side in ('one','two')for v in w[side]]
  require({(w['x'],w['y'])for w in cells}=={(i+.5,-17.5) for i in range(140,153)} and entry['tick']<=512487,'segment')
  require({v['name']for v in bits}=={'advanced-circuit'} and sum(v['count']for v in bits)==51,'sample')
 inv=Counter(paid[11173]['inventory']);ticks=0
 for row in read(tag/'pickup.jsonl'):
  z=row['request'];op=row['action']
  if op=='craft':
   v=recipes[z['item']];inv.subtract(v['inputs']);inv[z['item']]+=1;ticks+=round(v['time']*60)
  elif op=='build':inv[z['name']]-=1
  else:
   require(op=='extract'and z==dict(entity=dict(x=152,y=-16),item='advanced-circuit',count=22),'conditional transfer')
   inv['advanced-circuit']+=22
  require(min(inv.values())>=0 and dict(inv)==b['priceIfPaid'][row['step']-11174]['stock'],'conditional funds')
 require(ticks==390 and inv['advanced-circuit']==0 and inv['roboport']==inv['passive-provider-chest']==1,'hardware bill')
 from verify_tap import verify
 trial=verify(D/'calibration',tag)
 require(trial['confirmedAdvanced']==44 and trial['lastDone']==11199 and trial['raw']==517733,'paid pickup')
 ev=list(read(D/'calibration/robot.jsonl'))
 require(ev[0]['researched'] and all(t['scored'] is False for t in ev),'mode')
 require([(t['item'],t['tick'])for t in ev if t['event']=='manual']==[('roboport',517731),('passive-provider-chest',517733)],'build receipts')
 require(any(t['tick']==517732 and t['providers']==1 for t in ev) and any(t.get('providers')==2 and t['energy']==100000000 and t['bots']==0 for t in ev),'power observation')
 require(ev[-1]['ok']==False and ev[-1]['reason']=='network_or_robot_count' and ev[-1]['step']==11200,'stop')
 print('Guide verified',trial['decisions'],'decisions, +44 circuits, physical port and chest. First test blocked.')
 cal=D/'construction'
 second=verify(cal,tag)
 require(second['confirmedAdvanced']==44 and second['lastDone']==11203 and second['payments'][:10]==trial['payments'],'same funding')
 require(load(cal/'result.json')['scriptPassed']is True and sha(cal/'plan.jsonl')==sha(D/'calibration/plan.jsonl'),'same plan')
 obs=list(read(cal/'robot.jsonl'))
 require(all(x['scored'] is False for x in obs) and obs[0]['researched'] and obs[-1]['ok'] and obs[-1]['receipts']==6,'scope')
 physical=[x for x in obs if x['event']not in ('wait','open','prefix','terminal')]
 require([x['event']for x in physical]==['manual','manual','load','load','ghost','robot_built','verified_build'],'event order')
 port,box,bot,obj,ghost,build,settled=physical
 for i,e,num,key,target in [(10,bot,2,'construction-robot',port),(11,obj,48,'stone-furnace',box)]:
  require(e['item']==key and e['unit']==target['unit'] and e['storeBefore']==0 and e['storeAfter']==e['count']==1,'stock '+key)
  require(e['playerBefore']==num and e['playerAfter']==num-1 and second['payments'][i][4]=={key:-1},'debit '+key)
 owners=settled['owners']
 require(len(owners)==2 and {(v['unit'],v['role']) for v in owners}=={(port['unit'],'repair'),(box['unit'],'payload')} and any(v['role']=='repair' and v['empty']for v in owners),'isolation')
 require(all(x['network']==1 and x['isolated'] and x['bots']==1 and x['energy']>=40000000 for x in (bot,obj,ghost,settled)),'network')
 require(ghost['tick']==settled['issue']==518097 and build['tick']==settled['construction']==518200 and settled['tick']==518201 and obs[-1]['tick']==518202,'clock')
 require(build['accepted'] and build['stackValid'] and build['botNetwork']==1 and build['botName']=='construction-robot','native event')
 require(build['robot']==settled['robot'] and build['unit']==settled['unit'] and settled['providerEmpty'],'settlement')
 require(all(e['item']=='stone-furnace' and e['pos']=={'x':89,'y':21}for e in (ghost,build,settled)),'object')
 print('Second unscored calibration confirmed native construction by',build['robot'],'of furnace',build['unit'])
 from match32 import check as run32
 runs=load(D/'runs.json')
 require(sha(D/'continuation/plan.jsonl')==runs['continuation']['sha']==load(D/'second-screen.json')['sha'] and sha(D/'continuation/decision.txt')==runs['continuation']['decision'],'sealed 32')
 run32(D)
 if 'downstream' in runs:
  from measure40 import check as run40
  require(sha(D/'downstream/plan.jsonl')==runs['downstream']['sha']==load(D/'review40.json')['sha'] and sha(D/'downstream/decision.txt')==runs['downstream']['decision'],'sealed 40')
  run40(D)
 if 'oil' in runs:
  from measure52 import check as run52
  require(sha(D/'oil/plan.jsonl')==runs['oil']['sha']==load(D/'review52.json')['sha'] and sha(D/'oil/decision.txt')==runs['oil']['decision'],'sealed 52')
  run52(D)
 print(len(seals),'file hashes verified')
if __name__=='__main__':check()
