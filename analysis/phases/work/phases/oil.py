"""Reconcile measured outputs in selected whole windows. No Factorio client needed."""
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction as F
import csv,json,sys
H=Path(__file__).resolve().parent
B=H.parents[2]
O=H.parents[1]/'outputs'
G='petroleum-gas';A='heavy-oil';L='light-oil';C='crude-oil';S='solid-fuel';R='rocket-fuel'
windows={'JeHor':[(56,60),(64,72),(76,78),(0,86),(86,102)],'Zaspar':[(64,68)]}
fields={'crude_used':'-'+C,'gas':G,'gas_used':'-'+G,'heavy':A,'heavy_used':'-'+A,
        'light':L,'light_used':'-'+L,'lube':'lubricant','solid':S,'rocket_fuel':R}
def capture():
    src=B/'from/work/record-flow'
    game=B/'how-does-one-win-on-factorio/work'
    table=json.loads((game/'recipes/recipes.json').read_text())
    specs={k:table[k] for k in [G,A,L,S,R,'rocket-part','lubricant','electric-engine-unit','flying-robot-frame','utility-science-pack','rocket-silo']}
    flow=defaultdict(dict)
    wanted={('consumed' if f.startswith('-') else 'produced',f.lstrip('-')):k for k,f in fields.items()}
    for fn in ('items.csv','fluids.csv'):
        with (src/fn).open()as f:
            for r in csv.DictReader(f):
                k=wanted.get((r['flow'],r['item']))
                if not k:continue
                m=int(r['end_min']);p=r['player'];c=F(r['count'])
                assert c.denominator==1 and m-2==int(r['start_min']) and k not in flow[p,m]
                flow[p,m][k]=int(c)
    with (O/'Oil production.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,['player','end_min',*fields])
        writer.writeheader()
        for (p,m),v in sorted(flow.items()):
            assert set(v)==set(fields)
            writer.writerow(dict(player=p,end_min=m,**v))
    with (game/'jehor-audit/final-sites.jsonl').open()as f:
        sites=Counter(r.get('recipe') for r in map(json.loads,f)if r['name']=='oil-refinery')
    with (src/'partial.csv').open()as f:
        totals=[r for r in csv.DictReader(f) if r['item'] in ('productivity-module-3','rocket-part',R)]
    base=Path.home()/'Library/Application Support/Steam/steamapps/common/Factorio/factorio.app/Contents/data/base'
    code=(base/'prototypes/entity/entities.lua').read_text()
    def entity(n):return code.split('    name = "'+n+'"',1)[1].split('\n  },',1)[0]
    assert 'volume = 25000,' in entity('storage-tank')
    assert 'rocket_parts_required = 100' in entity('rocket-silo') and 'module_slots = 4' in entity('rocket-silo')
    assert 'crafting_speed = 1,' in entity('oil-refinery')
    module=(base/'prototypes/item.lua').read_text().split('name = "productivity-module-3"',1)[1].split('\n  },',1)[0]
    assert 'productivity = 0.1,' in module and 'speed = -0.15' in module
    state=dict(sites=sites,totals=totals,recipes=specs,base=json.loads((base/'info.json').read_text())['version'],
               capacity=25000,parts=100,productivity_per_module='0.1',slots=4)
    (H/'oil_inputs.json').write_text(json.dumps(state,indent=1)+'\n')
def data():
    rows=defaultdict(dict)
    with (O/'Oil production.csv').open() as file:
        for r in csv.DictReader(file):
            seq=rows[r['player']];i=int(r['end_min'])
            assert i==2*len(seq)+2
            seq[i]=Counter({k:int(r[k]) for k in fields})
    return rows
def equivalent(v,minutes):
    # Assumes no productivity, liquefaction or changes in active batches at boundaries.
    # Do not apply indiscriminately. Report any unmatched source or sink.
    advanced=F(v['heavy'],25)
    basic=F(v['crude_used'],100)-advanced
    cracked=F(v['gas']-advanced*55-basic*45,20)
    extra_light=v['light']-45*advanced
    missing_light=v['light_used']-30*cracked-10*v['solid']-10*v['rocket_fuel']
    return basic/(12*minutes),advanced/(12*minutes),cracked,extra_light,missing_light
def check():
    d=json.loads((H/'oil_inputs.json').read_text());table=d['recipes']
    assert d['base']=='2.1.28'
    assert table[G]['inputs']=={C:100} and table[G]['outputs']=={G:45} and table[G]['time']==5
    assert table[A]['inputs']=={C:100,'water':50} and table[A]['outputs']=={G:55,A:25,L:45} and table[A]['time']==5
    cracking=next(v for v in table[G]['alternatives'] if v['recipe']=='light-oil-cracking')
    assert cracking['inputs']=={L:30,'water':30} and cracking['outputs']=={G:20}
    assert table[R]['inputs']=={S:10,L:10} and table[S]['inputs']=={L:10}
    assert d['sites']=={'basic-oil-processing':45,'advanced-oil-processing':5}
    rows=data()
    expected={('JeHor',56,60):(10,2,0),('JeHor',64,72):(10,5,0),('JeHor',76,78):(45,5,0),
              ('Zaspar',64,68):(0,10,240)}
    for p,intervals in windows.items():
        for start,end in intervals:
            v=sum((rows[p][m]for m in range(start+2,end+1,2)),Counter())
            if (p,start,end) in expected:
                basic,adv,cracks,other,residual=equivalent(v,end-start)
                assert (basic,adv,cracks)==expected[p,start,end]
                assert other==residual==0
                print(p,start,end,'basic, advanced and light cracking crafts',basic,adv,cracks)
            if start==0:assert v['light']==74340 and v['light_used']==0
            if start==86:assert (v['light_used'],v['light'],v['rocket_fuel'])==(103020,30015,912)
    totals={(r['player'],r['flow'],r['item']):int(r['total']) for r in d['totals']}
    for p,parts,fuelmade,fuelused in [('JeHor',106,921,760),('Zaspar',100,928,720)]:
        assert totals[p,'produced','rocket-part']==parts and totals[p,'produced','productivity-module-3']==4
        assert totals[p,'produced',R]==fuelmade and totals[p,'consumed',R]==fuelused
    assert table['rocket-part']['inputs'][R]==10
    from math import ceil
    crafts=ceil(d['parts']/(1+d['slots']*F(d['productivity_per_module'])))
    assert crafts==72 and crafts*10*110==79200
    assert F(74340,79200)>F(93,100)
    # One isolated advanced refinery and two basic running for ten minutes.
    n=120
    assert (n*100,n*50,n*25,n*45,n*55)==(12000,6000,3000,5400,6600)
    assert n*(55+2*45)-600*10==11400
    assert d['capacity']==25000
    assert (d['capacity']//45)==555
    print('Oil accounting checked including the partial final interval for rocket totals.')
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    check()
