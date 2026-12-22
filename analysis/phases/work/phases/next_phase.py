"""Offline resource and research calculations using only captured 2.1.28 data."""
from collections import Counter
from pathlib import Path
import json,csv,sys
from math import ceil

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[2]
OUT=HERE.parents[1]/'outputs'
R,G,B,P,Y=[k+'-science-pack' for k in ('automation','logistic','chemical','production','utility')]
HEAVY,LIGHT,GAS='heavy-oil','light-oil','petroleum-gas'
FE,CU='iron-plate','copper-plate'
STOP={FE,CU,HEAVY,LIGHT,GAS,'stone','coal','water','iron-ore'}
EE,F,PU,LD='electric-engine-unit','flying-robot-frame','processing-unit','low-density-structure'
FRONT='automation electric-mining-drill steel-processing logistic-science-pack automation-2 engine fluid-handling oil-gathering logistics plastics sulfur-processing advanced-circuit chemical-science-pack advanced-material-processing advanced-oil-processing battery lubricant'.split()
TECHSTART={'steam-power','electronics',R,'oil-processing'}
PREFIX=['modules','electric-engine']
PURPLE=['productivity-module','advanced-material-processing-2','logistics-2','railway',P]
YELLOW=['robotics',LD,PU,Y]
SOURCE=HERE/'next_phase_inputs.json'

def capture():
    folder=BASE/'how-does-one-win-on-factorio/work/recipes'
    recipes,tech,prereq=[json.loads((folder/f).read_text()) for f in ('recipes.json','technology.json','silo-prerequisites.json')]
    def collect(q):
        if q in STOP or q in r:return
        x=recipes[q]
        r[q]={k:x[k]for k in ('inputs','count','time','category','tech','recipe')}
        for k in x['inputs']:collect(k)
    r={}
    for name in [R,G,B,P,Y,'rocket-silo','rocket-part','productivity-module-3','assembling-machine-2','chemical-plant','oil-refinery']:collect(name)
    t={k:tech[k] for k in [*prereq['technologies'],'electric-mining-drill']}
    folder=BASE/'from/work/record-flow'
    with (folder/'first.csv').open()as fp:
        history=[x for x in csv.DictReader(fp) if x['item'] in (P,Y) or (x['item'] in (EE,F,LD,PU,'battery','electric-furnace','rail','productivity-module') and x['flow']=='produced')]
    with (folder/'items.csv').open()as fp:
        metals=[x for x in csv.DictReader(fp) if x['item']in (FE,CU) and x['flow']=='produced' and 78<=int(x['start_min'])<86]
    SOURCE.write_text(json.dumps(dict(recipes=r,tech=t,history=history,metals=metals),indent=1)+'\n')

if '--capture' in sys.argv and __name__=='__main__':capture()
data=json.loads(SOURCE.read_text())
recipes=data['recipes']
tech=data['tech']

def ordered(names):
    """A topological order so all consumers are aggregated before rounding inputs."""
    out=[];visiting=set()
    def visit(k):
        if k in STOP or k in out:return
        if k in visiting:raise ValueError("circular recipe")
        visiting.add(k)
        for other in recipes[k]['inputs']:visit(other)
        visiting.remove(k);out.append(k)
    for k in names:visit(k)
    return reversed(out)

def bill(target,*,stock=None):
    """A fixed bill, no productivity. Supply only truly uncommitted accessible stock."""
    stock={} if stock is None else stock
    for m in (stock,target):
        if not isinstance(m,dict) or set(m)-set(recipes)-STOP or any(type(n)!=int or n<0 for n in m.values()):
            raise ValueError('Expected valid recipe IDs and whole units')
    q=Counter(target); batches={};taken={};left={}
    for k in [*ordered(target),*sorted(STOP)]:
        take=min(q[k],stock.get(k,0))
        taken[k]=take
        remain=q[k]-take
        if k in STOP:continue
        r=recipes[k]
        n=(remain+r['count']-1)//r['count']
        batches[k]=n
        left[k]=n*r['count']-remain
        for x,d in r['inputs'].items():q[x]+=d*n
    return dict(total=dict(+q),cycles=dict(+Counter(batches)),surplus=dict(+Counter(left)),used=dict(+Counter(taken)),
        needs={k:q[k]-taken[k] for k in sorted(STOP) if q[k]>taken[k]})

def research(sequence,done=()):
    complete=set(done)|TECHSTART
    packs=Counter()
    work=0
    for k in sequence:
        if k in complete:raise ValueError('duplicate research')
        t=tech[k]
        if not set(t['prerequisites'])<=complete:raise ValueError((k,'prerequisites'))
        for item,n in t['packs'].items():packs[item]+=n*t['count']
        work+=t['time']*t['count']
        complete.add(k)
    return dict(packs=dict(packs),lab_seconds=work)

def frames(*,battery,lubricant,engines,circuits,steel,cap=12):
    """Immediate craftable frames from *free* stock, assuming no electric engines ready."""
    a=[battery,lubricant,engines,circuits,steel,cap]
    if any(type(x)!=int or x<0 for x in a):raise ValueError('Check net stock')
    return min(battery//2,lubricant//15,engines,circuits//5,steel,cap)

def show():
    for seq in (FRONT,PREFIX+PURPLE,PREFIX+YELLOW,PREFIX+PURPLE+YELLOW):
        print(seq[-1],research(seq,() if seq is FRONT else FRONT))
    for target in ({P:3},{P:36},{Y:36},{F:12},{R:16,G:16,B:16},{R:24,G:24,B:24,P:24},{R:24,G:24,B:24,P:24,Y:24},{'oil-refinery':3,'chemical-plant':3}):
        print(target,bill(target)['needs'])
    print('yellow',bill({Y:36})['total'])
    print('frames',bill({F:12})['total'])
if __name__=='__main__':show()
