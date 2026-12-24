"""Physical and time costs under the installed base-game recipes. No plan or game writes."""
import csv,heapq,math,json,sys
from collections import Counter
from pathlib import Path
def read(p):
 with p.open() as f:
  for line in f:
   if line.strip():yield json.loads(line)
def load(p):return json.loads(p.read_bytes())
def calc(folder):
 R=load(folder/'recipes/recipes.json');T=load(folder/'recipes/technology.json')
 def deps(k):return {k}.union(*(deps(x)for x in T[k]['prerequisites']))
 chain=['advanced-oil-processing','lubricant','electric-engine','robotics','construction-robotics']
 tech=deps(chain[-1]); assert len(tech)==21
 def costs(ch):
  packs=Counter();seconds=0
  for k in sorted(ch):
   a=T[k]
   if 'trigger' in a:continue
   for name,n in a['packs'].items():packs[name]+=a['count']*n
   seconds+=a['time']*a['count']
  return dict(packs=packs,labSeconds=seconds)
 full=costs(tech);early=costs(tech-set(chain));late=costs(chain)
 assert full['labSeconds']==35825 and late['labSeconds']==10500
 # Topological expansion with whole batches. No productivity, oil kept separate.
 def price(d):
  need=Counter(d);craft=Counter();basic={'coal','iron-plate','copper-plate','stone','wood','water','crude-oil','petroleum-gas','heavy-oil','light-oil'}
  def depth(k):
   if k in basic:return 0
   return 1+max(depth(v)for v in R[k]['inputs'])
  visited=set()
  while todo:=[k for k in need if k not in visited and k not in basic]:
   k=max(todo,key=depth);visited.add(k);n=math.ceil(need[k]/R[k]['count']);craft[k]=n
   need.update({v:n*j for v,j in R[k]['inputs'].items()})
  return dict(ingredients={k:need[k]for k in sorted(need)if k in basic},intermediate=need,batches=craft)
 kit={'roboport':1,'passive-provider-chest':1,'construction-robot':1,'stone-furnace':1}
 bill=price(full['packs']+Counter(kit));require=bill['intermediate']
 # Minimise crude for this no-module bill, given an initial basic-oil phase and perfect cracking.
 assert R['petroleum-gas']['count']==45 and R['heavy-oil']['outputs']=={'heavy-oil':25,'light-oil':45,'petroleum-gas':55}
 start=math.ceil(price({'chemical-science-pack':76})['ingredients']['petroleum-gas']/45)
 best=None
 for basic in range(start,330):
  for adv in range(1,201):
   hc=(25*adv-require['heavy-oil'])//40
   if hc<0:continue
   lc=(45*adv+30*hc)//30
   gas=basic*45+adv*55+lc*20
   if gas>=require['petroleum-gas']:
    cost=(basic+adv,basic,adv,hc,lc,gas)
    if best is None or cost<best:best=cost
    break
 assert best and best[0]==180
 # Conditional equipment screen. Whole recipe batches, 80% duty, two seconds to deliver each pair, base labs.
 def finish(machines,labs,start=187200):
  end=start;index=0;times={}
  for name in chain:
   q=[end]*labs
   for _ in range(T[name]['count']):
    available=start+2400*(1+index//(2*machines))+120
    t=max(q[0],available);index+=1
    heapq.heapreplace(q,t+2250)
   end=max(q);times[name]=end
  return dict(blueAM2=machines,labs=labs,finish=end,margin=234531-end,technologies=times)
 cases=[finish(m,l) for m,l in [(9,20),(10,19),(10,20),(11,20)]]
 assert cases[2]['finish']==233370
 # Dedicated equipment for that example only. Hardware excludes smelting, poles, arms, paths, power and pack buffers.
 hardware={'lab':20,'assembling-machine-2':10+9+9+5+6+2,'oil-refinery':2,'chemical-plant':6,'pumpjack':1}
 guide=folder/'timeline'
 milestones=list(csv.DictReader((guide/'reference.csv').open()))
 assert any(v['technology']=='construction-robotics' and v['kind']=='research_finished' and int(v['tick'])==234531 and v['by_script']=='0'for v in milestones)
 assert min(int(v['tick'])for v in milestones if v['kind']=='robot_build')==249653
 installed=list(read(guide/'six-machines.jsonl'))
 assert len(installed)==6 and all(v['name']=='assembling-machine-2'for v in installed)
 cap=sum(2*((234531-v['raw_tick'])//1920)for v in installed)
 assert cap==228
 control=folder/'nearbank'
 at40=next(v for v in read(control/'supply.jsonl')if v['tick']==144000)
 assert at40['research']=='research-speed-1'
 cplan=list(read(control/'plan.jsonl'))
 issued=next(e['raw_tick']for e in read(control/'route.jsonl')if e['event']=='done' and cplan[e['step']]['request'].get('technology')=='plastics')
 needed=costs(['plastics','sulfur-processing','advanced-circuit','chemical-science-pack','battery'])
 assert needed['labSeconds']==18750 and issued==148754
 rates=load(guide/'bonus.json')
 work=needed['labSeconds']/(1+rates['bonus'])
 earlyFinish=187200
 remaining=(earlyFinish-issued)/60
 paidSpeed=dict(at40=at40['progress'],packsChargedForFullUpgrade=rates['count'],labSeconds=rates['count']*rates['seconds'],
    before52=needed,plasticsOrder=issued,workingAtBonus=work/remaining,installedAt80=math.ceil(work/(remaining*.8)))
 return dict(technology=sorted(tech),triggers=[T[k]['trigger']for k in sorted(tech)if 'trigger'in T[k]],full=full,
        beforeBlue=early,blue=late,robotKit=kit,packAndRobotCost=bill,oil=dict(minimumCrude=best[0]*100,basic=best[1],advanced=best[2],heavyCracks=best[3],lightCracks=best[4],gas=best[5]),
        conditionalCases=cases,unchangedSixIdealLimit=cap,exampleEquipment=hardware,additionalHardwareCost=price(hardware),speed=paidSpeed,
        scope='Offline cost and readiness screen. No production, infrastructure or launch credit.')
if __name__=='__main__':
 base=Path(__file__).resolve().parent;out=calc(base)
 assert out==load(base/'timeline/dependencies.json')
 print(out['full'],out['oil'])
