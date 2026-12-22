"""JeHor 15 electric drills and 24 furnaces. Run with python3 -B jehor_iron.py."""
from pathlib import Path
import json, math, itertools, collections, sys
sys.dont_write_bytecode = True
from bridges import load,h,bp,orig
root=Path(__file__).resolve().parent
d=bp.src/'jehor-audit'
z=json.loads((root/'chronology/jehor_any.json').read_text())
fin={(v['x'],v['y']):v for v in map(json.loads,(d/'final-sites.jsonl').open())}
terrain={(x,y):v['name'] for v in map(json.loads,(d/'terrain.jsonl').open()) for y,l,hx in v['spans'] for x in range(l,hx+1)}
build=[a for a in z['events'] if a[1]=='build']
def pick(it,lo,hi,match):
    sites={}
    for t,_,b,_,x,y,c,p in build:
        if it==b and lo<=t<=hi and match(x,y):
            sites.setdefault((x,y),(t,c,p))
    return sites
def dircheck(sites,it):
    for xy,(t,c,p) in sites.items():
        v=fin[xy]
        assert (v['name'],v['dir'])==(it,c)
def span(sites):
    ts=[t for t,c,p in sites.values()]
    return {'distinct':len(ts),'first_tick':min(ts),'last_tick':max(ts)}
B='transport-belt'
E='electric-mining-drill'
F='stone-furnace'
A='inserter'
f=pick(F,36000,41000,lambda x,y:x==-3)
bel=pick(B,36000,41000,lambda x,y:True)
dr=pick(E,36000,41000,lambda x,y:True)
arms=[pick(A,36000,50000,lambda x,y:x==u and -25<=y<23) for u in (-4.5,-1.5)]
plates=pick(B,47000,49500,lambda x,y:x==-.5)
assert list(map(len,[f,bel,dr,*arms,plates]))==[24,77,17,24,24,58]
for group,name in [(bel,B),(dr,E),(arms[0],A),(arms[1],A)]:dircheck(group,name)
assert {xy for xy in f if fin[xy]['name']!=F}=={(-3,4),(-3,6)}
assert {xy for xy in plates if xy not in fin}=={(-.5,6.5)}
assert fin[0,6.5]['name']=='splitter'
dircheck({xy:v for xy,v in plates.items() if xy in fin},B)
assert all(fin[-3,y]['name']=='steel-furnace' for y in (4,6))
assert all(len([q for q in f if abs(q[1]-y)<1])==1 for x,y in arms[0])
assert all({2*math.floor((y+1)/2) for x,y in aa}==set(range(-24,23,2)) for aa in arms)
assert all(c==12 for aa in arms for t,c,p in aa.values())
# Follow the U from the fuel end, with no splitter and no side loading.
path=[]; xy=(-12.5,-2.5)
while xy in bel:
    assert xy not in path
    path.append(xy)
    x,y=xy;dx,dy={0:(0,-1),4:(1,0),8:(0,1)}[bel[xy][1]]
    xy=x+dx,y+dy
assert len(path)==len(bel) and path[-1]==(-5.5,-23.5)
assert all((-5.5,y) in bel and (-.5,y) in plates for x,y in arms[0])
assert set(plates)=={(-.5,y+.5) for y in range(-24,34)}
lanes=[]
for (x,y),(t,c,p) in dr.items():
    # data/base/prototypes/entity/mining-drill.lua, vector_to_place_result = {0, -1.85}
    out=x+{4:1.85,12:-1.85}[c];center=math.floor(out)+.5
    direction=bel[center,y][1]
    assert direction in (8,0)
    side='left' if (out-center)*(1 if direction==8 else -1)>0 else 'right'
    tiles=collections.Counter(terrain.get((i+math.floor(x),j+math.floor(y))) for i in range(-2,3) for j in range(-2,3))
    assert tiles['iron-ore']>0
    assert (side=='left')==(tiles['coal']==0)
    lanes.append(dict(x=x,y=y,tick=t,direction=c,belt_x=center,lane=side,final_iron_tiles=tiles['iron-ore'],final_coal_tiles=tiles['coal']))
assert collections.Counter((q['x'],q['lane']) for q in lanes)=={(-10.5,'left'):5,(-7.5,'left'):10,(-14.5,'right'):2}
# Trace coal binding and the quickbar picks preceding direct furnace drops.
sample=load('JeHor');rows=sample[-2];tab=sample[-1]
coal=None;slot=None;active=None;drops=[]
for a,t,b,p,n in rows:
    if t>=40915:break
    if a==74 and t==804:
        coal=bp.decode_target('cursor_transfer',b,tab,28)[0]
        assert coal=='coal'
    if a==221 and t==853:
        assert b==bytes.fromhex('0d0000ffff') and coal=='coal'
        slot=13
    if slot and t>853:
        if a==221:assert slot not in (bp.u16(b),bp.u16(b,3))
        if a==90:assert bp.u16(b,2)!=slot
    if a in (11,19,42,74,75,86,126,127,130,141,142,221):active=None
    if a==222:active=t if bp.u16(b)==slot else None
    if a==64 and t>=36589:
        x,y=orig.point(b);site=(-3,2*math.floor((y+1)/2))
        if -4<=x<-2 and site in f:
            assert f[site][0]<t and active and t-active<=180
            drops.append((t,site,active))
assert len(drops)==132 and {q for t,q,u in drops}==set(f)
events=h.scan('JeHor',sample,50000)
tr=[(t,pt) for t,pt,k,v,p in events['picks'] if 36589<=t<48214 and pt and -4<=pt[0]<-2 and -25<=pt[1]<23 and k=='transfer' and v==0]
assert len(tr)==148 and len({q for t,q in tr})==24
stats={q['start_min']:{k:[q[k]['iron-ore'],q[k]['iron-plate'],q[k]['coal']] for k in ('produced','consumed')} for q in z['full_intervals'][5:8]}
result=dict(version='2.0.28',furnaces=span(f),belts=span(bel),drills=span(dr),feed_arms=span(arms[0]),output_arms=span(arms[1]),output_belt=span(plates),
    coal_picks_and_drop_requests=dict(collections.Counter(k for t,q,k in drops)),first_drop=drops[0][0],last_drop=drops[-1][0],
    transfers_before_first_output=len(tr),sites_transferred_before_first_output=len({q for t,q in tr}),
    two_minute_bins_ore_plate_coal=stats,drill_geometry=lanes,
    scope='Direct inputs and surviving sites. Lane derived from prototype offset and belt direction. Final terrain is residual, not the original resource mix. Delivery, exact startup and inventories are not recorded here.')
print(json.dumps(result,indent=2))
