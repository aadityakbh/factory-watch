"""Verify the first electric drill placements and measured interval totals from Test 105."""
from pathlib import Path
from collections import Counter
import json,sys
from evidence import lines,stamp,receipt_pairs,slot_rows
def window(ticks,a,b):
    first=ticks[a]
    last=ticks[b]
    seconds=(b-a)/60
    result={'start':a,'end':b,'seconds':seconds}
    for item in ['iron-ore','iron-plate']:
        increase=last['production'][item]-first['production'][item]
        result[item]={'increase':increase,'per_minute':round(60*increase/seconds,3)}
    return result
def calc(data):
    ts={t['game_ticks']:t for t in data['samples']}
    assert data['count_new_drills']==7
    assert data['jobs']=={'electric-mining-drill':7,'inserter':12,'small-electric-pole':5}
    assert data['mine_jobs']==0
    assert data['before_removed']==['small-electric-pole']
    assert len({(p['x'],p['y'])for p in data['confirmed_centers']})==7
    a,b=window(ts,46356,49923),window(ts,50273,53945)
    assert stamp(ts[a['end']]['observed_at'])<stamp(data['submitted'])<stamp(data['finished'])<=stamp(ts[b['start']]['observed_at'])
    assert [a['iron-ore']['increase'],b['iron-ore']['increase']]==[179,396]
    assert [a['iron-plate']['increase'],b['iron-plate']['increase']]==[187,338]
    return dict(before=a,after=b,scope='Whole-factory counts. Simultaneous inserter and power changes preclude assigning the difference to drills alone.')
def capture(run):
    r=json.loads(Path(__file__).with_name('test105_first_six.json').read_bytes())
    if run.name!=r['run']:raise ValueError('wrong attempt')
    t=lines(run/'telemetry.jsonl')
    samples=[{k:s[k] for k in ['observed_at','game_ticks','production']} for s in t if s['game_ticks'] in (46356,49923,50273,53945)]
    jobs,meta=receipt_pairs(lines(run/'jobs.jsonl'))
    earlier=[j for j in jobs if samples[0]['observed_at']<j['at']<=samples[1]['observed_at']]
    selected=[j for j in jobs if samples[1]['observed_at']<j['at']<=samples[-1]['observed_at']]
    counts=Counter()
    centers=[]
    drills=[]
    for job in selected:
        if job['action']!='build':continue
        for slot in slot_rows(job):
            if not slot['ok']:continue
            item=slot['result']['name']
            counts[item]+=1
            if item=='electric-mining-drill':
                drills.append(job)
                centers.append(slot['result']['actual_center'])
    assert len({d['job_id'] for d in drills})==1
    return dict(attempt=run.name,samples=samples,submitted=drills[0]['created_at'],finished=drills[0]['at'],job=drills[0]['job_id'],
                count_new_drills=len(drills),confirmed_centers=centers,jobs=dict(counts),mine_jobs=sum(j['action']=='mine' for j in selected),
                before_builds=dict(Counter(r['name'] for j in earlier if j['action']=='build' for r in j['results'] if r['ok'])),
                before_removed=[r['name'] for j in earlier if j['action']=='mine' for r in j['results'] if r['ok']])
if __name__=='__main__':
    dst=Path(__file__).with_name('electric.json')
    if len(sys.argv)==2:
        data=capture(Path(sys.argv[1]))
        data['intervals']=calc(data)
        dst.write_text(json.dumps(data,indent=2))
    else:data=json.loads(dst.read_bytes())
    measured=calc(data)
    assert data['intervals']==measured
    print(json.dumps(measured,indent=2))
