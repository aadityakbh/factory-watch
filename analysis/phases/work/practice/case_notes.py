"""Capture minimal, read-only practice evidence on the two original reference actors."""
import json,sys
from pathlib import Path
from collections import Counter
from evidence import lines,load,stamp
P=Path(__file__).parent
def collect(lanes,n,events,watch):
    baseline=load(P/f'test{n}_first_six.json')
    run=lanes/f'test{n}'/'runs'/baseline['run']
    if load(run/'run.json')['hashes']['baseline_save']!=baseline['baseline_sha256']:
        raise ValueError('registration changed')
    jobs={r['job_id']:r for r in lines(run/'jobs.jsonl') if r['phase']=='finished'}
    links=lines(run/'workspace'/'links.jsonl')
    out=[]
    for row in links:
        if row.get('stage')!='finished':continue
        ids=row.get('inputs',[])
        common=set(ids)&set(events)
        if not common:continue
        j=jobs[row['job_id']]
        if j['results']!=row['results']:raise ValueError('unexpected actor result')
        if len(j['results'])!=len(ids):raise ValueError('ambiguous batch')
        for i,k in enumerate(ids):
            if k not in common:continue
            rr=j['results'][i]
            p=j['payload']
            out.append(dict(input_no=k,job=j['job_id'],action=j['action'],at=j['at'],slot=i,requested=p['entities'][i] if 'entities' in p else p,
                            duration_seconds=round(stamp(j['at'])-stamp(j['created_at']),3),ok=rr.get('ok'),error=rr.get('error'),
                            center=rr.get('actual_center')))
    if set(e['input_no'] for e in out)!=set(events):raise ValueError('missing proof')
    tel=lines(run/'telemetry.jsonl')
    def compact(t):
        return dict(observed_at=t['observed_at'],game_ticks=t['game_ticks'],**{k:t['production'].get(k,0) for k in
            ('burner-mining-drill','iron-plate','iron-ore','copper-plate','coal','electric-mining-drill')})
    minutes={str(m):compact(next(t for t in reversed(tel) if t['game_ticks']<=m*3600)) for m in (2,4,6,8,10) if tel[-1]['game_ticks']>=m*3600}
    data=dict(run=baseline['run'],reference=baseline['reference'],minutes=minutes,events=out,scope='Selected receipts from a practice observation. No outcome assigned.')
    if watch:
        samples=[compact(t) for t in tel if 26000<=t['game_ticks']<=28600]
        flat=[s for s in samples if s['iron-plate']==719]
        assert flat[-1]['game_ticks']-flat[0]['game_ticks']==1785
        refills=[]
        for j in jobs.values():
            if j['action']!='insert' or j['payload'].get('item')!='coal':continue
            if not '2026-12-22T05:06:10.131Z'<=j['at']<'2026-12-22T05:06:30.025Z':continue
            r=j['results'][0]
            if r['ok'] and r['inserted']==r['removed']>0:
                refills.append(dict(at=j['at'],id=j['job_id'],qty=r['inserted'],entity=r['entity'],tile=j['payload']['entity']))
        row=baseline['reference_checks']['zaspar']['pairs']
        matched=[r for r in row if r['drill'][0]==31 and r['role']=='iron']
        assert len(matched)==8 and all(r['furnace_fuel']['coal']==3 for r in matched)
        assert len(refills)==30 and sum(r['qty'] for r in refills)==30
        data.update(iron_and_coal=samples,refill=refills,east_iron_at_six=matched)
        link=next(s for s in links if s.get('inputs')==[4047])
        guide=lines(run/'workspace'/'opening.jsonl')
        pick=next(s for s in guide if s['input_no']==4047)
        data['progress_check']=dict(actor_time_utc_seconds=link['time'],input_no=4047,record_tick=pick['record_tick'],last_guide_input=guide[-1]['input_no'])
    return data
if __name__=='__main__':
    base=Path(sys.argv[1])
    data=[collect(base,105,[659,662,1429,2116,3990],False),collect(base,106,[1979,2045,2110,2230],True)]
    print(json.dumps(data,indent=2))
