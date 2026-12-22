"""Read saved 12-second counters and selected replay requests, never game state."""
from pathlib import Path
from collections import defaultdict
from itertools import groupby
import csv,json,sys
W=Path(__file__).resolve().parent
OUT=W/'record_windows.csv'
J,Z='JeHor','Zaspar'
packs=['automation','logistic','chemical','production','utility','military']
items={k+'-science-pack':v for k,v in zip(packs,['red','green','blue','purple','yellow','military'])}
items.update({k:k for k in ('science','iron-stick','rail','productivity-module','electric-furnace','beacon','iron-ore','copper-ore','copper-plate','processing-unit','low-density-structure','rocket-fuel','rocket-part')})
def collect(flow,fable,game):
    table=defaultdict(dict)
    with (flow/'last-hour.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            if r['item'] not in items:continue
            key=r['player'],int(r['start_sec'])
            assert int(r['end_sec'])-key[1]==12
            k=items[r['item']]+'_'+r['flow']
            assert k not in table[key]
            table[key][k]=int(r['count'])
    # Reconcile every complete aligned interval with the independent coarser series.
    with (flow/'items.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            p=r['player'];sec=60*int(r['start_min'])
            if r['item'] not in items or (p,sec)not in table:continue
            k=items[r['item']]+'_'+r['flow']
            assert sum(table[p,t].get(k,0)for t in range(sec,sec+120,12))==int(r['count'])
    # Missing prefixes before the first nonzero historical bin are zero.
    cols=sorted(set().union(*(v.keys()for v in table.values())))
    with OUT.open('w',newline='')as f:
        wr=csv.writer(f);wr.writerow(['player','start_seconds','end_seconds','game_start','game_end']+cols)
        fmt=lambda t:f'{t//3600}:{t//60%60:02}:{t%60:02}'
        for (p,t),row in sorted(table.items()):wr.writerow([p,t,t+12,fmt(t),fmt(t+12)]+[row.get(k,0) for k in cols])
    actions=[]
    for p,ids in ((J,{53537,74253,74488,74518,74747,74748,74749,74750,76460,78542}),(Z,{110844,117712})):
        with (fable/f'wr_{p.lower()}_actions.csv').open(newline='')as f:
            for r in csv.DictReader(f):
                if int(r['input_no']) in ids:
                    actions.append({'player':p,**{k:v for k,v in r.items() if v and k in ('input_no','tick','game_time','action','subject','x','y','build_mode','area_x0','area_y0','area_x1','area_y1')}})
    tech=json.loads((game/'technology.json').read_bytes())
    rec=json.loads((game/'recipes.json').read_bytes())
    checks=json.loads((flow/'checks.json').read_bytes())
    data=dict(actions=actions,technology={r['subject']:tech[r['subject']]for r in actions if r['action']=='start_research'and int(r['input_no'])>=74747},
              recipes={k:rec[k]for k in ('iron-stick','rail','production-science-pack')},
              archives={p:checks[p]['archive_sha256']for p in (J,Z)})
    (W/'late_requests.json').write_text(json.dumps(data,indent=1))
def check():
    with OUT.open(newline='') as f:
        raw=list(csv.DictReader(f))
    tab={(r['player'],int(r['start_seconds'])):r for r in raw}
    assert len(tab)==len(raw)==600
    def count(p,k,a,b):
        assert b>a and a%12==b%12==0
        return sum(int(tab[p,t][k])for t in range(a,b,12))
    def first(p,k):
        return min(t for pp,t in tab if pp==p and int(tab[p,t][k]))
    def packs(p,a,b,flow):
        return [count(p,k+'_'+flow,a,b) for k in ('red','green','blue','purple','yellow','military')]
    for p in (J,Z):
        starts=sorted(t for pp,t in tab if pp==p)
        assert starts==list(range(starts[0],starts[-1]+12,12))and len(starts)==300
    assert packs(J,4908,5148,'consumed')==[0]*6
    assert packs(J,4908,5148,'produced')==[205,220,358,39,141,0]
    assert count(J,'science_produced',4908,5148)==0
    assert count(J,'science_produced',4896,4908)>0 and count(J,'science_produced',5148,5160)==3
    assert count(J,'science_produced',3108,3132)==26
    assert packs(J,3108,3132,'consumed')[:2]==[28,30]
    assert packs(J,5700,5880,'produced')[:2]==[302,293] and packs(J,5700,5880,'consumed')[:2]==[216,242]
    firsts={k:first(J,k)for k in ('electric-furnace_produced','iron-stick_produced','rail_produced','rail_consumed','purple_produced','purple_consumed')}
    assert list(firsts.values())==[4956,5052,5064,5088,5112,5160]
    ev=json.loads((W/'late_requests.json').read_bytes())
    remaining=count(J,'science_produced',5148,6156)
    assert len(ev['technology'])==4 and remaining==sum(x['count']for x in ev['technology'].values())==1675
    assert all(x['packs']['production-science-pack']==1 for x in ev['technology'].values())
    a={int(r['input_no']):r for r in ev['actions']}
    assert a[110844]['action']=='deconstruct' and a[117712]['build_mode']=='ghost'
    for axis in 'xy':
        assert float(a[110844]['area_'+axis+'0'])<=float(a[117712][axis])<=float(a[110844]['area_'+axis+'1'])
    z={k:[count(Z,k,t,t+120) for t in (6240,6360,6480,6600,6720,6840)] for k in ('copper-ore_produced','copper-plate_produced','iron-ore_produced','low-density-structure_produced','processing-unit_produced')}
    assert z['copper-ore_produced']==[9767,2657,2697,2700,3815,10558]
    return dict(first_positive_interval_start=firsts,remaining_units=remaining,Zaspar_two_minutes_starting_104=z)
if __name__=='__main__':
    if len(sys.argv)>1:collect(*map(Path,sys.argv[1:]))
    print(json.dumps(check(),indent=1))
