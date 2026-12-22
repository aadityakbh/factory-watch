"""Read the learned 101 receipts. Default mode only verifies the included snapshot."""
from bisect import bisect_left,bisect_right
from collections import Counter
from pathlib import Path
import json,sys
from evidence import BASE,load,lines,receipt_pairs,slot_rows
F=Path(__file__).with_name('transition101.json')
ID='2026-12-21_21-21-06_PST-1e4b5be7'
IRON,COPPER,RED,LAB,DRILL='iron-plate','copper-plate','automation-science-pack','lab','electric-mining-drill'
PARTS=('iron-gear-wheel','electronic-circuit','copper-cable','transport-belt')
ITEMS=(IRON,COPPER,RED,LAB,DRILL,'assembling-machine-1','steam-engine','small-electric-pole','inserter')+PARTS
def capture(root):
    folder=root/'practice-adapter'/'lanes'/'test101'/'runs'/ID
    if not (folder/'run.json').exists():
        folder=root/'practice-adapter'/'history'/ID/'test101'/'runs'/ID
    meta=load(folder/'run.json')
    assert meta['id']==ID and meta['hashes']['baseline_save']==BASE['jehor'][0]
    tel=lines(folder/'telemetry.jsonl')
    times=[r['observed_at'] for r in tel]
    g=[r['game_ticks'] for r in tel]
    cap=bisect_left(g,960*60)
    assert cap<len(tel) and g==sorted(g) and times==sorted(times)
    jobs,issues=receipt_pairs(lines(folder/'jobs.jsonl'))
    assert not issues['issues']
    sampled=set(range(bisect_left(g,360*60)-1,cap+1))
    events=[]
    for j in jobs:
        k=bisect_left(times,j['at'])
        if k>cap:continue
        for s in slot_rows(j):
            a=j['action'];q=s['request'] or {};r=s['result'] or {}
            item=q.get('item') or q.get('name') or q.get('recipe')
            if a=='mine':
                assert not any(r.get('items',{}).get(i) for i in (IRON,COPPER))
                continue
            if not (a=='set-recipe' or a in ('extract','insert') and item in (IRON,COPPER,RED)+PARTS or
                    a=='craft' and g[k]/60>300 or
                    a=='build' and item in (LAB,DRILL,'assembling-machine-1')):continue
            events.append(dict(job=j['job_id'],by_tick=g[k],action=a,item=item,amount=s.get('amount'),
                               ok=s['ok'],error=s['error'],count=q.get('count'),entity=r.get('entity'),target=q.get('entity') or ([q.get('x'),q.get('y')] if a=='set-recipe' else None),
                               pos=r.get('movement',{}).get('final_position'),center=r.get('actual_center')))
    samples=[dict(tick=g[k],wall_s=tel[k].get('practice_wall_seconds'),
                  made={x:y for x,y in tel[k]['production'].items() if x in ITEMS},
                  used={x:y for x,y in tel[k]['consumption'].items() if x in ITEMS},
                  tech=[x for x in ('automation',DRILL) if tel[k]['research'].get(x)]) for k in sorted(sampled)]
    recipes=load(root/'recipes'/'recipes.json')
    return dict(attempt=ID,baseline=meta['hashes']['baseline_save'],samples=samples,events=events,
                recipes={i:recipes[i]for i in PARTS+(RED,LAB,DRILL)})
def bill(recipes,item,n):
    if item in (IRON,COPPER):return Counter({item:n})
    r=recipes[item]
    cycles=(n+r['count']-1)//r['count']
    total=Counter(seconds=cycles*r['time'])
    for i,k in r['inputs'].items():total+=bill(recipes,i,k*cycles)
    return total
def check(d):
    assert d['attempt']==ID and d['baseline']==BASE['jehor'][0]
    rows=d['samples']; events=d['events'];recipes=d['recipes']
    def at(t):return max((s for s in rows if s['tick']<=t*60),key=lambda s:s['tick'])
    def by(p):return next(s['tick']/60 for s in rows if p(s))
    def net(t):
        c=Counter()
        for e in events:
            if e['by_tick']<=t*60 and e['ok'] and e['action'] in ('extract','insert') and e['item'] in (IRON,COPPER):
                c[e['item']]+=e['amount']*(1 if e['action']=='extract' else -1)
        return [c[IRON],c[COPPER]]
    assert net(383)==[708,156] and net(453)==[910,241]
    prev=at(453)
    assert [prev['used'][i]for i in (IRON,COPPER)]==[504,35]
    assert all(prev['made'].get(i,0)==prev['used'].get(i,0) for i in PARTS)
    assert prev['made'][RED]==10 and at(540)['made'][RED]==10
    assert [e['item'] for e in events if 453*60<e['by_tick']<455*60 and e['action']=='craft' and e['ok']]==['iron-chest','small-electric-pole','inserter','electronic-circuit','iron-gear-wheel']
    s=at(720)
    assert [s['made'][k] for k in (IRON,COPPER,LAB,RED,DRILL,'electronic-circuit')]==[1797,661,3,49,2,107]
    assert s['used'][RED]==40
    placed=[e for e in events if e['item']==DRILL and e['action']=='build' and e['ok'] and e['by_tick']<=730*60]
    lab=next(e for e in events if e['action']=='build' and e['item']==LAB and e['ok'])
    feed=next(e for e in events if e['action']=='insert' and e['item']==RED and e['entity']=='lab' and e['ok'])
    assert lab['pos']==feed['pos'] and lab['pos'] and feed['amount']==10
    assert by(lambda r:r['made'].get(RED,0)>=4)<411
    raw=bill(recipes,LAB,1)+bill(recipes,RED,25)
    assert raw==Counter({'seconds':159,IRON:86,COPPER:40})
    grants=[(q,net(q)[0]-504,net(q)[1]-35) for q in (383,453)]
    ok=[e for e in events if e['ok']]
    wire='copper-cable'
    def deposits(x,y):
        return [e['amount'] for e in ok if e['action']=='insert'and e['item']==COPPER and e['target']=={'x':x,'y':y} and e['by_tick']<=894*60]
    for x,y in [(-24,20),(-20,20)]:
        assert deposits(x,y)==[50]
    for x,y in [(-11,23),(-11,26),(-8,28)]:
        assert deposits(x,y)[:2]==[45,40]
    withdrawn=[e for e in ok if e['action']=='extract' and e['item']==wire and e['by_tick']<=894*60]
    assert [e['amount'] for e in withdrawn]==[72,74,24,26]
    assert max(e['by_tick'] for e in withdrawn)<=643*60
    hand=next(e for e in ok if e['action']=='craft'and e['item']==wire and e['by_tick']>=840*60)
    assert hand['amount']==90 and hand['by_tick']<=894*60
    assert 90*recipes[wire]['time']==45 and 90*recipes[wire]['count']==180
    assert sum(1 for e in ok if e['action']=='build' and e['item']==DRILL and e['by_tick']<=840*60)==10
    assert at(840)['made'][IRON]==2350 and at(840)['made'][COPPER]==792
    return dict(tenth_drill_by=by(lambda r:r['made'].get(DRILL,0)>=10),fourteen=at(840),sixteen=at(960),free_plate_estimates_s_iron_copper=grants,raw_cost=dict(raw),
                auto_by=by(lambda r:'automation'in r['tech']),drill_research_by=by(lambda r:DRILL in r['tech']),
                first_drill_by=by(lambda r:r['made'].get(DRILL,0)>0),twelve=s,
                first_batch_confirmed_by_s=placed[0]['by_tick']/60,placed_through_730=len(placed))
if __name__=='__main__':
    if len(sys.argv)>1:
        d=capture(Path(sys.argv[1]));check(d)
        F.write_text(json.dumps(d,indent=1))
    print(json.dumps(check(load(F)),indent=1))
