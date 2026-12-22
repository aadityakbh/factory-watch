"""Compare requested actions with the earliest observed consequences in closed saves."""
from pathlib import Path
import csv,json
from collections import defaultdict
W=Path(__file__).resolve().parents[1]
FLOW=W.parents[1]/'from/work/record-flow'
BASE=W.parents[1]/'how-does-one-win-on-factorio/work'
OUT=W.parent/'outputs'
HERE=W/'phases'
A,B='JeHor','Zaspar'
DRILL='electric-mining-drill'
GREEN='logistic-science-pack'
BLUE='chemical-science-pack'
RED='automation-science-pack'
LDS='low-density-structure'
PU='processing-unit'
CIR='electronic-circuit'
GEAR='iron-gear-wheel'
BELT='transport-belt'
def read(fn):
    with fn.open(newline='')as f: yield from csv.DictReader(f)
def save(path,rows):
    with path.open('w',newline='')as f:
        a=csv.DictWriter(f,fieldnames=list(rows[0]));a.writeheader();a.writerows(rows)
def clock(seconds):
    h,r=divmod(round(seconds*1000),3600000);m,ms=divmod(r,60000)
    return f'{h}:{m:02}:{ms/1000:06.3f}'
def inputs(p):
    labs=[];groups=[];moves={}
    for line in read(W/'fable'/('wr_'+p.lower()+'_actions.csv')):
        typ=line['action']; item=line['subject']
        if typ not in ('craft','setup_assembling_machine','build','launch_rocket'): continue
        if item not in ('lab',DRILL,BLUE,LDS,PU) and typ!='launch_rocket':continue
        tick=int(line['tick']);v=(int(line['input_no']),tick)
        if typ=='craft' and item==DRILL:moves.setdefault('drill',v)
        if typ=='craft' and item=='lab' and 20*3600<=tick<36*3600:groups.append((v,int(line['count'])))
        if typ=='build' and item=='lab' and line['build_mode']=='normal' and 20*3600<=tick<36*3600:labs.append(v)
        if typ=='setup_assembling_machine':moves.setdefault(item,v)
        if typ=='launch_rocket':moves.setdefault('launch',v)
    assert sum(n for _,n in groups)==32
    assert moves.get('lab',(None,10**9))[1]>36*3600
    assert moves[PU][1]>moves[LDS][1]
    moves['labs']=labs[-1]
    return moves,groups
def victory():
    j=json.loads((BASE/'jehor-audit/final-state.json').read_bytes())['END_STATE']
    z=next(json.loads(l.split('LAB_ROCKET ')[1])for l in (BASE/'proof-lab/receipt.log').read_text().splitlines() if 'LAB_ROCKET 'in l)
    assert j['won'] and j['tick']==369616 and z['won'] and z['tick']==426719
    return j,z
def build():
    coarse=defaultdict(dict);first={};totals={};anchors=[];funding=[]
    for r in read(FLOW/'items.csv'):
        k=(r['player'],r['flow'],r['item']);coarse[k][int(r['end_min'])*60]=int(r['cumulative'])
    for r in read(FLOW/'first.csv'):first[r['player'],r['flow'],r['item']]=(int(r['start_sec']),int(r['end_sec']))
    for r in read(FLOW/'partial.csv'):
        k=(r['player'],r['flow'],r['item']);totals[k]=int(r['total'])
        assert coarse[k][60*int(r['start_min'])]+int(r['partial_count'])==totals[k]
    j,z=victory()
    for p in (A,B):
        def series(k,flow='produced'):return coarse[p,flow,k]
        def made(k):return first[p,'produced',k]
        def net(t,k):return series(k)[t]-series(k,'consumed')[t]
        moves,groups=inputs(p)
        t35=min(t for t,v in series('lab').items()if v>=35)
        assert series('lab')[t35]==35
        assert series('lab')[t35-240]==3
        t0=(groups[0][0][1]//7200)*120
        for t in range(t0-240,t35+361,120):
            funding.append(dict(player=p,game_s=t,labs_made=series('lab')[t],
                    circuits_made=series(CIR)[t],circuits_consumed=series(CIR,'consumed')[t],net_circuits=net(t,CIR),
                    gears_made=series(GEAR)[t],gears_consumed=series(GEAR,'consumed')[t],net_gears=net(t,GEAR),
                    belts_made=series(BELT)[t],belts_consumed=series(BELT,'consumed')[t],
                    green_made=series(GREEN)[t],green_used=series(GREEN,'consumed')[t],
                    steel_made=series('steel-plate')[t],science_units=series('science')[t]))
        assert net(t0,GEAR)>=320 and net(t0,CIR)>=320
        milestones=[
            ('Miner unlock','drill','first electric drill order','first electric drill made',made(DRILL)),
            ('Labs','labs','last normal lab request in minutes 20–36','35 labs made',(t35-120,t35)),
            ('Blue science',BLUE,'first blue pack recipe selection','first blue pack made',made(BLUE)),
            ('Mixed',PU,'both processing unit and low-density structure recipes requested','at least one of each made',tuple(map(max,zip(made(PU),made(LDS))))),
            ('Win','launch','launch requested','victory in end save, event tick unknown' if p==A else 'victory at observed launch',(None,j['tick']/60) if p==A else (z['tick']/60,z['tick']/60))]
        assert moves['launch'][1]<milestones[-1][4][1]*60
        for n,(phase,key,meaning,event,(lo,hi))in enumerate(milestones,1):
            ix,tick=moves[key]
            start=tick//7200*120
            use=first[p,'consumed',{2:GREEN,3:BLUE}[n]] if n in (2,3) else ('','')
            def value(k):
                return totals[p,'produced',k] if n==5 else series(k)[start]
            anchors.append(dict(player=p,phase=n,label=phase,action=meaning,input_id=ix,request_tick=tick,request_clock=clock(tick/60),
                outcome=event,interval_start_s='' if lo is None else round(lo,3),interval_end_s=round(hi,3),
                first_pack_used_start_s=use[0],first_pack_used_end_s=use[1],
                stock_sample='end save' if n==5 else clock(start),
                iron_made=value('iron-plate'),copper_made=value('copper-plate'),drills_made=value(DRILL),
                labs_made=value('lab'),red_made=value(RED),green_made=value(GREEN),blue_made=value(BLUE),
                rocket_parts_made=value('rocket-part'),official_elapsed_s= (6161 if p==A else 7141) if n==5 else ''))
        print(p,groups[0][0],groups[-1][0],t35,t35-groups[0][0][1]/60)
    save(OUT/'Five phases.csv',anchors)
    save(OUT/'Lab stock.csv',funding)
    return anchors,funding
if __name__=='__main__':build()
