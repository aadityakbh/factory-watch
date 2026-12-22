"""Offline Zaspar iron startup from archived 2.0.77 inputs, saved totals and two-minute bins.
Run python3 -B zaspar_iron.py. Coordinates are centers. No occupancy or item delivery inferred.
"""
from pathlib import Path
from collections import Counter,defaultdict
import sys,json,hashlib,math
sys.dont_write_bytecode=True
from bridges import load,bp,h,orig
D=Path(__file__).resolve().parent
run=json.loads((D/'chronology/zaspar_default.json').read_text())
assert run['archive']['archive_sha256']==hashlib.sha256((D/'default/Zaspar.zip').read_bytes()).hexdigest()
sample=load('Zaspar')
v,shift,late,cat,rows,tables=sample
assert v==77
b=[r for r in run['events'] if r[1]=='build' and 38000<=r[0]<45000]
assert [(r[0],r[4],r[5],r[6],r[7]) for r in b]==[(t,*orig.point(d),d[8],p)for a,t,d,p,n in rows if a==66 and 38000<=t<45000]
def sites(x,name,direction):
    q={}
    for t,_,kind,_,cx,cy,c,p in b:
        if x==cx and name==kind and direction==c:q.setdefault(cy,t)
    return q
def timing(v):return dict(first=min(v),last=max(v),n=len(v))
def match(y,arms):
    pair=[t for ypos,t in arms.items() if abs(y-ypos)<1]
    assert len(pair)==1
    return pair[0]
def bank(x,dx):
    furnaces=sites(x,'stone-furnace',0)
    gear=12 if dx==1 else 4
    inputs=sites(x-dx*1.5,'inserter',gear)
    outputs=sites(x+dx*1.5,'inserter',gear)
    belt=sites(x+dx*2.5,'transport-belt',0)
    assert len(furnaces)==len(inputs)==len(outputs)==12
    assert set(furnaces)==set(range(-123,-100,2))
    assert set(belt)==set(y+.5 for y in range(int(min(belt)-.5),-101))
    assert outputs.keys()<=belt.keys()
    pairs=[]
    for y in sorted(furnaces):
        inp,out=match(y,inputs),match(y,outputs)
        assert furnaces[y]<inp<out
        pairs.append(dict(x=x,y=y,furnace=furnaces[y],feed=inp,output=out,from_input_s=round((out-inp)/60,3)))
    return dict(furnaces=timing(furnaces.values()),feed=timing(inputs.values()),output=timing(outputs.values()),
                plate_belt=timing(belt.values()),delay_s=timing([p['from_input_s'] for p in pairs])),pairs
west,w=bank(34,-1);east,e=bank(39,1)
pairdata=w+e
assert len(sites(35.5,'electric-mining-drill',4))==8 and len(sites(39.5,'electric-mining-drill',12))==7
assert sites(37.5,'transport-belt',12)[-98.5]==next(t for t,_,k,_,x,y,c,p in b if k=='transport-belt' and x==37.5 and y==-98.5)
assert set(sites(36.5,'transport-belt',0))=={y+.5 for y in range(-123,-97)}
assert sites(37.5,'inserter',4)[-99.5]==40462 and sites(38.5,'iron-chest',4)[-99.5]==40475
start=min(q['furnace']for q in pairdata)
first_out=min(q['output']for q in pairdata)
last_out=max(q['output']for q in pairdata)
last_in=max(q['feed'] for q in pairdata)
assert last_in<first_out
# Test estimated relative targets against independent direct coordinates.
s=h.scan('Zaspar',sample,50000)
assert s['absolute'] is None
tests=Counter((dx,dy)for t,dx,dy in s['checks'])
assert tests.most_common(1)[0][0]==(-8,-8)
new={(x,y)for x in (34,39)for y in range(-123,-100,2)}
old={(x,y)for x in (27,33)for y in range(-74,-59,2)}
def target(pt):
    if pt is None:return None
    return next(((x,y)for x,y in new|old if x-1<=pt[0]<x+1 and y-1<=pt[1]<y+1),None)
picks=[]
for t,xy,k,d,p in s['picks']:
    if xy and start<=t<45000:
        q=target((xy[0]-8,xy[1]-8))
        if q:picks.append(dict(tick=t,site=q,kind=k,payload=d,replay_byte=p))
assert all(r['kind']=='transfer' and r['payload']==0 for r in picks)
def grouped(picks,group):
    pp=[r for r in picks if r['site'] in group]
    if not pp:return dict(n=0)
    return dict(**timing([r['tick'] for r in pp]),unique=len({r['site']for r in pp}),first_example=pp[0])
old_pre=grouped([r for r in picks if r['tick']<first_out],old)
new_after=grouped(picks,new)
assert old_pre['n']==43 and old_pre['unique']==16 and new_after['first']==44499>last_out
# Separate chest top-up, drop cursor and inventory transfer inputs.
x=y=0;pt=gui=cursor=None;coal_slot=None
drops=[];fuel_split=None;other=[]
for a,t,d,p,n in rows:
    if t>=44500:break
    if a in (87,251,252,253):
        x,y=h.importdata.move(x,y,85 if a==87 else a-9,d)
        pt=x/256-8,y/256-8
    if a==10:pt=None
    if a==5:gui=pt
    if a in (6,61):gui=None
    if a in (2,5,81,90) and start<=t<44499:
        where=pt if a==2 else gui
        if target(where)in new:other.append((t,a,where))
        if where==(38.5,-99.5) and a==90:
            assert tables['item'][bp.u16(d)]=='coal'
            fuel_split=(t,p)
    if a==92 and d[4]==11 and bp.u16(d,2)==12:
        assert tables['item'][bp.u16(d,5)]=='coal'
        coal_slot=t
    if a==230:assert 12 not in (bp.u16(d),bp.u16(d,3))
    if a in (11,19,42,76,77,88,128,129,132,143,144,230):cursor=None
    if a==231:cursor=(t,bp.u16(d))
    if start<=t<first_out and a==65:
        q=target(orig.point(d))
        if q in new:
            # A final drop request follows clear_cursor on tick 41375. Leave its item unassigned.
            if cursor is None:
                assert t==41375
                continue
            assert cursor==(41171,12) and coal_slot==880
            drops.append((t,q))
assert not other and len(drops)==102 and fuel_split[0]==40638
assert set(q for t,q in drops)==new
flow={}
for v in run['full_intervals'][4:8]:
    flow[v['start_min']]=dict(ore_output=v['produced']['iron-ore'],ore_use=v['consumed']['iron-ore'],
      plate_output=v['produced']['iron-plate'],plate_use=v['consumed']['iron-plate'],inserters_made=v['produced']['inserter'])
print(json.dumps(dict(west=west,east=east,paired_examples=[w[0],e[-1]],
        all_inputs_to_first_output_s=(first_out-last_in)/60,all_inputs_to_last_output_s=(last_out-last_in)/60,
        coal_chest_split_tick_and_offset=fuel_split,coal_drop_requests=timing([t for t,q in drops]),
        primed_candidates=len(set(q for t,q in drops)),target_controls=[tests[-8,-8],sum(tests.values())],
        burner_row_before_first_output=old_pre,new_row_through_45000=new_after,
        production_and_consumption_per_two_minutes=flow,
        limitations='Build attempts and transfer requests only. Targets estimated from corrected selection coordinates. Saved production includes the old row and inventory. No delivered quantity, operating state or causal time gain established.'),indent=2))
