"""Portable consistency checks of proposed routes and the two record comparisons."""
from next_phase import *
from purple import six_wave,forecast,cycle,AM,M,MOD,ROD,RAIL,FURN
from sequence import steel_screen,order,aggregate,options,BEFORE,AFTER,PREP,TIER3,FILL,REST,SPEED
from refinery import fixed_line,A,HC,LC
from math import isclose

def rejects(f,*a,**kw):
    try:f(*a,**kw)
    except ValueError:return
    raise AssertionError((a,kw))

def check():
    assert research(FRONT)['packs']=={R:1445,G:1265,B:125}
    assert research(FRONT[:-1])['packs'][R]==1395
    assert research(PREFIX+PURPLE,FRONT)==dict(packs={R:825,G:825,B:400},lab_seconds=24750)
    assert research(PREFIX+YELLOW,FRONT)==dict(packs={R:925,G:925,B:825},lab_seconds=32250)
    assert research(BEFORE,FRONT)==research(AFTER,FRONT)==dict(packs={R:1200,G:1200,B:775},lab_seconds=36000)
    for k,delta in ((PU,375),(P,-1125)):
        def ready(s):return research(s[:s.index(k)+1],FRONT)['lab_seconds']/8
        assert ready(AFTER)-ready(BEFORE)==delta
    assert research(['productivity-module-2'],FRONT+BEFORE[:-1])['lab_seconds']/8==281.25
    rejects(research,[P],FRONT)
    rejects(research,[PU,PU],FRONT)
    for f in [[],FILL]:
        end=order(f)+[x for x in FILL if x not in f]+REST
        assert set(FRONT+end)|TECHSTART==set(tech)
        assert research(end,FRONT)==dict(packs={R:4540,G:4520,B:3225,P:1600,Y:1000},lab_seconds=192800)
    assert set(k for k in tech if Y in tech[k].get('packs',{}))=={'rocket-silo'}
    assert set(k for k in tech if P in tech[k].get('packs',{}))=={'rocket-silo',*TIER3}
    assert sum(tech[k]['count'] for k in TIER3)==600
    assert bill({P:3})['needs']=={FE:158,CU:58,'stone':35,GAS:200,'coal':10}
    q=bill({P:600})
    assert q['needs']=={FE:31500,CU:11500,'stone':7000,GAS:40000,'coal':2000}
    assert [q['total'][k]for k in ('steel-plate','stone-brick','advanced-circuit','rail')]==[5000,2000,2000,6000]
    assert bill({Y:36})['needs']=={FE:1200,CU:1794,GAS:3660,'water':2100,HEAVY:180,'coal':138}
    assert bill({PU:10})['needs']=={FE:241,CU:400,GAS:490,'water':190,'coal':20}
    assert bill({Y:1000})['total'][F]==334
    assert bill({Y:1000,'rocket-silo':1})['total'][EE]==534
    assert bill({Y:36},stock={LD:36,PU:24,F:12})['needs']=={}
    assert frames(battery=26,lubricant=220,engines=12,circuits=60,steel=12)==12
    assert frames(battery=26,lubricant=220,engines=0,circuits=60,steel=12)==0
    keys=['battery','lubricant','engine-unit','electronic-circuit','steel-plate']
    full=dict(zip(keys,[24,180,12,60,12]))
    assert bill({F:12},stock=full)['needs']=={}
    for k in keys:
        assert bill({F:12},stock={**full,k:full[k]-1})['needs']
    rejects(bill,{F:-1});rejects(bill,{F:True});rejects(bill,{'typo':4})
    rejects(cycle,PU,1);rejects(cycle,EE,1)
    assert cycle(EE,2)*4.5==60 and cycle(F,1)==40 and cycle(F,2)*4.5==120
    assert bill({R:16,G:16,B:16})['needs']=={FE:312,CU:160,'coal':24,GAS:600,'water':120}
    assert bill({R:320,G:320,B:320,F:90})['needs']=={FE:8202,CU:4055,'coal':480,GAS:17400,'water':15000,HEAVY:1350}
    assert bill({R:24,G:24,B:24,P:24})['needs'][FE]==1728
    assert bill({R:24,G:24,B:24,P:24})['needs'][CU]==700
    # Direct, independent start times for all 200 purple crafts from the slowest feeder.
    assert [cycle(k,1)for k in [ROD,RAIL,MOD,FURN,P]]==[1,1,30,10,42]
    assert recipes[ROD]['count']==recipes[RAIL]['count']==2
    assert recipes[RAIL]['inputs']['iron-stick']==1 and recipes[P]['inputs']=={MOD:1,RAIL:30,FURN:1}
    for count,tier,lead,first,last,iron in [(2,1,121,79,4240,154),(1,2,1201,65,5637,155)]:
        q=forecast(assemblers=count,tier=tier,transfer=2,delivery=5)
        assert [q[k]for k in ['lead','first','last','active_kw','metal']]==[lead,first,last,525,{FE:iron,CU:32}]
        # First pair can begin at 32 and 35. Subsequent supply beats both cycles.
        def made(t):
            if count==1:return 3*max(0,int((t-37)//28))
            return 3*sum(max(0,int((t-v)//42))for v in (37,40))
        for offset,passes in [(0,True),(-1,False)]:
            assert all(made(lead+offset+j*60)>=8*(j+1) for j in range(75))==passes
    assert [forecast(transfer=2,delivery=5,**kw)['lead']for kw in
        (dict(modules=1),dict(restart=4),dict(restart=5),dict(labs=9),dict(labs=12))]==[1609,221,318,313,1300]
    rejects(forecast,labs=0);rejects(forecast,lab_speed=float('nan'))
    for gap,lead in enumerate([421,428,435,442,537,632]):
        scenario=six_wave(restart=gap)
        assert scenario['lead']==lead and [v['packs']for v in scenario['trips']]==[48]*12+[32]
        assert sum(t['packs']for t in scenario['trips'])==608
        for t in scenario['trips']:
            assert t['delivered']<=lead+(t['wave']-1)*60
        if gap==4:assert scenario['wave']==67
    rejects(six_wave,restart=-1)
    assert research(['productivity-module-2',*SPEED[:1]],FRONT+BEFORE[:-1])['lab_seconds']/8==468.75
    assert research(['productivity-module-2',*SPEED],FRONT+BEFORE[:-1])['lab_seconds']/8==750
    assert bill({P:608})['surplus'][P]==1
    assert len(options(10000,10000))==24
    assert len(options(333.4,150))==1 and options(333.4,150)[0]['extra']==FILL
    assert not options(320,150) and not options(333.4,150,labs=9)
    assert options(405,175)[0]['extra']==[]
    assert not options(333.4,150,speed=1.5)
    rejects(options,-1,100);rejects(options,100,0,free_copper=-1)
    for n,minu,iron,cu in [(0,157.8125,63493,27219),(2,189.0625,67243,28469),(4,205.9375,69268,29144),(5,209.0625,69643,29269)]:
        v=aggregate(FILL[:n])
        assert v['minutes']==minu and (v['needs'][FE],v['needs'][CU])==(iron,cu)
        assert v['steel']==6450 and v['needs'][GAS]==94390
    assert isclose(aggregate(FILL)['minutes']*333.4-69643,58.4375)
    assert ceil(69643-(aggregate(FILL)['minutes']-1)*333.4)==275
    furnace=json.loads((HERE/'growth_inputs.json').read_text())
    assert furnace['machines']['steel-furnace']['speed']==2
    assert recipes['steel-plate']['time']==16 and recipes['steel-plate']['inputs']=={FE:5}
    assert 60*2/16==7.5
    assert bill({R:600,G:600,B:600,P:600})['total']['steel-plate']==5600
    assert ceil((5600/75)/7.5)==10
    q=aggregate(FILL)
    rates=dict(iron_rate=333.4,copper_rate=150,steel_rate=50*60/508.4)
    z=steel_screen(q,**rates)
    assert z['missing']=={FE:0,CU:0,'steel-plate':5217} and not z['passes'] and z['steel_furnaces']==5
    assert steel_screen(q,**rates,reserve_minutes=1)['missing'][FE]==275
    assert steel_screen(q,**rates,reserve_minutes=1,steel=55)['missing'][FE]==0
    assert steel_screen(q,**{**rates,'steel_rate':37.5})['passes']
    rejects(steel_screen,q,**rates,steel=-10)
    rejects(steel_screen,q,**rates,reserve_minutes=210)
    a={(r['player'],r['item'],r['flow']):int(r['end_sec']) for r in data['history']}
    for name,values,totals in [('JeHor',[3456,5064,5124,5172,5604],[90216,67089]),('Zaspar',[3900,6192,5796,5976,6360],[35734,23838])]:
        assert [a[name,k,f] for f in ['produced','consumed'] for k in ([F,Y,P] if f=='produced' else [P,Y])]==values
        assert [sum(int(r['count']) for r in data['metals'] if r['player']==name and r['item']==k)for k in (FE,CU)]==totals
    # Cross-check the saved inputs with our separate traversal of base recipes.
    model=json.loads((HERE/'refinery_inputs.json').read_text())
    for key,parts,modules in [('with_modules',72,4),('without_modules',100,0)]:
        t=bill({P:1600,Y:1000,'rocket-silo':1,'rocket-part':parts,'productivity-module-3':modules})['needs']
        if modules:assert t[FE]==157747 and t[CU]==139018
        t['iron-ore']+=t.pop(FE);t['copper-ore']=t.pop(CU)
        assert t==model['costs'][key]
    assert bill({'oil-refinery':3,'chemical-plant':3})['needs']=={FE:480,CU:68,'stone':60}
    assert bill({'chemical-plant':3})['needs']=={FE:135,CU:23}
    print('Research, frame funding, purple feed, plate recovery and shared oil bill agree.')
if __name__=='__main__':check()
