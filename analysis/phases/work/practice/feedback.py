"""Reproduce the Zaspar practice timing comparison. Works on saved evidence only."""
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import argparse,json
from evidence import audit,slot_rows,receipt_pairs,lines
from route_receipts import read_route,join

INPUTS={138,333,375,382,387,388,393,394,397,407,418,561,569,623,673}
def capture(run):
    report,jobs=audit(run,True)
    if report['reference']!='zaspar':raise ValueError('different map')
    meta,detail=read_route(run,report,jobs,slot_rows)
    files=run/'workspace'
    links=[l for l in lines(files/'links.jsonl') if set(l.get('inputs',[])) & INPUTS or
           l.get('why','').startswith('Recovery for 397')]
    ids={l['job_id'] for l in links if 'job_id' in l}
    linked={r['job_id'] for r in detail if 'job_id' in r}
    if not ids<=linked:raise ValueError('missing cross-checked result')
    selected=[j for j in lines(run/'jobs.jsonl') if j['job_id'] in ids]
    raw={}
    for s in (files/'route.jsonl').open():
        r=json.loads(s)
        if r['input_no']>max(INPUTS):break
        if r['input_no'] in INPUTS:raw[r['input_no']]=r
    guide=[r for r in lines(files/'opening.jsonl') if r['input_no'] in INPUTS]
    return dict(run=report['run'],role=report['role'],baseline=report['baseline_sha256'],
       instructions=report['runner_hashes']['instructions'],actor=meta['files']['route.py'],
       guide=meta['files']['opening.jsonl'],route=meta['files']['route.jsonl'],
       route_rows=list(raw.values()),guide_rows=guide,jobs=selected,links=links)

def timings(case):
    jobs,info=receipt_pairs(case['jobs'])
    if info['issues'] or info['unmatched_submissions']:raise ValueError('job mismatch')
    stats,detail=join(case['guide_rows'],{k['input_no']:k for k in case['route_rows']},case['links'],jobs,slot_rows)
    if stats['issues'] or stats['jobs_without_verified_actor_link']:raise ValueError('actor mismatch')
    rows=defaultdict(list)
    for r in detail:
        if r['inputs']:rows[r['inputs'][0]].append(r)
    if rows[375][0]['match']!='unissued':raise ValueError('early click issued')
    byjob={j['job_id']:j for j in jobs}
    times=[]
    for craft,placement in ((397,418),(623,673)):
        a=[r for r in rows[craft] if r['guide_confirmed']]
        b=[r for r in rows[placement] if r['guide_confirmed']]
        if len(a)!=1 or len(b)!=1 or a[0]['amount']!=1:raise ValueError('expected 1 linked craft and placement')
        a,b=a[0],b[0]
        def stamp(r):return datetime.fromisoformat(r['at'].replace('Z','+00:00'))
        times.append(dict(craft=craft,build=placement,craft_receipt=a['at'],placement_receipt=b['at'],seconds=round((stamp(b)-stamp(a)).total_seconds(),3),
          errors=[r.get('error') for r in rows[placement] if r.get('error')],actual_center=b['center'],direction=b['direction']))
    rocks=[]
    for i in (138,561,569):
        r=rows[i][0]
        if not r['guide_confirmed']:raise ValueError('missing mining receipt')
        j=byjob[r['job_id']]
        y=j['results'][0]
        if y['name']!='huge-rock':raise ValueError('different source')
        rocks.append(dict(input_no=i,tile=j['payload']['targets'][0],coal=y['items']['coal'],stone=y['items']['stone']))
    return dict(role=case['role'],times=times,rock_yields=rocks,total_stone=sum(r['stone'] for r in rocks),
       total_coal=sum(r['coal'] for r in rocks))

def compare(cases):
    for attr in ('guide','route','baseline','route_rows','guide_rows'):
        if cases['106'][attr]!=cases['103'][attr]:raise ValueError('different inputs or map')
    return {k:timings(v) for k,v in cases.items()}

if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--capture',type=Path,nargs=2,metavar=('RUN106','RUN103'))
    cli.add_argument('--file',type=Path,default=Path(__file__).with_name('drill_receipts.json'))
    args=cli.parse_args()
    if args.capture:
        cases={k:capture(p) for k,p in zip(('106','103'),args.capture)}
        report=compare(cases)
        with args.file.open('x') as f:json.dump(cases,f,indent=1)
    else:report=compare(json.loads(args.file.read_bytes()))
    print(json.dumps(report,indent=2))
