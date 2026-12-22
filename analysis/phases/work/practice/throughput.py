"""Observer only. Compare attempts over a common, completed game-time window."""
import csv,json,statistics as S
from bisect import bisect_left
from collections import defaultdict,Counter
from pathlib import Path
import sys
from evidence import lines,load,receipt_pairs,slot_rows,stamp,digest,BASE
from route_receipts import key

def interpolate(times,ticks,x):
    i=bisect_left(times,x)
    if i<len(times) and times[i]==x:return ticks[i]
    if not i or i==len(times):raise ValueError('outside samples')
    u=(x-times[i-1])/(times[i]-times[i-1])
    return ticks[i-1]+u*(ticks[i]-ticks[i-1])

def span(timestamps,game,start,end):
    a=interpolate(timestamps,game,start)
    b=interpolate(timestamps,game,end)
    i,j=bisect_left(timestamps,start),bisect_left(timestamps,end)
    lo=max(0,game[max(0,j-1)]-game[i])
    hi=game[j]-game[max(0,i-1)]
    return a,b,lo,hi

def merged(spans):
    upto=total=0
    for a,b in sorted(spans):
        total+=max(0,b-max(upto,a))
        upto=max(upto,b)
    return total

def median(a):
    return round(S.median(a),2) if a else None

def analyse(run,n,minutes):
    w=run/'workspace'
    meta=load(run/'run.json')
    reg=load(run.parents[1]/'roster.json')
    if meta['id']!=run.name or reg['role']!='reference' or BASE[reg['reference']][0]!=meta['hashes']['baseline_save']:
        raise ValueError('unexpected run')
    if digest(w/'route.jsonl')!=load(w/'plan.json')['sha256']['route.jsonl']:raise ValueError('unexpected reference')
    tel=lines(run/'telemetry.jsonl')
    clock=[stamp(t['observed_at'])for t in tel]
    game=[t['game_ticks'] for t in tel]
    if not (game==sorted(game) and clock==sorted(clock) and game[-1]>=minutes*3600):raise ValueError('incomplete observation')
    cutoff=interpolate(game,clock,minutes*3600)
    jobs,meta=receipt_pairs(lines(run/'jobs.jsonl'))
    if meta['issues']:raise ValueError('inconsistent job data')
    links={}
    for r in lines(w/'links.jsonl'):
        if r.get('stage')=='finished':links[r['job_id']]=r
    top=max((max(r['inputs']) for r in links.values()if r.get('inputs')),default=0)
    ref={}
    prev=0
    with (w/'route.jsonl').open() as f:
        for line in f:
            row=json.loads(line)
            if row['input_no']>top:break
            ref[row['input_no']]=(row['tick'],row['tick']-prev,row['action'])
            prev=row['tick']
    all_spans=[];table=[];seen=set()
    issued=Counter()
    for j in jobs:
        start,end=stamp(j['created_at']),stamp(j['at'])
        if start>=cutoff:continue
        action=j['action'];issued[action]+=1
        a,b,lo,hi=span(clock,game,start,min(end,cutoff))
        all_spans.append((a,b))
        if end>cutoff:continue
        link=links.get(j['job_id'],{})
        ids=link.get('inputs') or []
        if ids and (j.get('idempotency_key')!=key(ids,action,j['payload'],link['attempt']) or
                  link['results']!=j['results'] or link['status']!=j['status'] or link['action']!=action):
            ids=[]
        rs=[ref[i] for i in ids if i in ref]
        confirmed=bool(link.get('ok') is True and j['status']=='completed' and j['results'] and all(r['ok'] for r in slot_rows(j)))
        travel=[r.get('movement',{}).get('game_ticks')for r in j['results']]
        walk=sum(i for i in travel if i is not None)
        eligible=[i for i in ids if i in ref and i not in seen]
        seen.update(eligible)
        # Split a batch over its member requests, then sum their individual preceding gaps.
        prior=sum(ref[i][1] for i in eligible) if eligible else None
        linked=max((x[0]for x in rs),default=None)
        table.append(dict(lane=n,job=j['job_id'],action=action,issued_tick_est=a,finished_tick_est=b,
            elapsed_ticks_est=b-a,elapsed_ticks_lower=lo,elapsed_ticks_upper=hi,
            wall_ms=1000*(end-start),walk_ticks=walk,movement_seen=any(k is not None for k in travel),
            results=len(travel),failed_slots=sum(r.get('ok') is not True for r in j['results']),
            input_ids=' '.join(map(str,ids)),record_tick=linked,record_prior_gap_ticks=prior,confirmed=confirmed,
            record_input_count=len(eligible)))
    table.sort(key=lambda j:j['finished_tick_est'])
    summary=[]
    for action in sorted(issued):
        group=[r for r in table if r['action']==action]
        if not group:continue
        movement=sum(i['walk_ticks'] for i in group)
        total=sum(i['elapsed_ticks_est'] for i in group)
        gaps=[i['record_prior_gap_ticks'] for i in group if i['record_prior_gap_ticks'] is not None]
        med=lambda k:median([i[k] for i in group])
        summary.append(dict(lane=n,minutes=minutes,action=action,issued=issued[action],finished_by_cutoff=len(group),
          result_slots=sum(i['results']for i in group),failed_slots=sum(i['failed_slots']for i in group),
          median_wall_ms=med('wall_ms'),median_game_ticks_est=med('elapsed_ticks_est'),
          median_ticks_lower=med('elapsed_ticks_lower'),median_ticks_upper=med('elapsed_ticks_upper'),
          total_game_s_est=round(total/60,2),walk_s_reported=round(movement/60,2),
          walk_percent_est=round(100*movement/total,1) if total and any(i['movement_seen'] for i in group) else None,
          with_movement_telemetry=sum(i['movement_seen'] for i in group),
          linked_unique_inputs=sum(r['record_input_count'] for r in group),jobs_with_new_inputs=len(gaps),
          median_record_gap_per_linked_job_ticks=median(gaps),total_prior_record_gaps_s=round(sum(gaps)/60,2)))
    pace=[]
    previous=0
    for m in range(1,minutes+1):
        tick=m*3600
        complete=[r for r in table if r['finished_tick_est']<=tick]
        route=[r for r in complete if r['confirmed'] and r['record_tick'] is not None and r['action']!='research']
        latest=route[-1] if route else None
        pos=latest['record_tick'] if latest else 0
        busy=merged((max(a,tick-3600),min(b,tick)) for a,b in all_spans if a<tick and b>tick-3600)
        pace.append(dict(lane=n,minute=m,last_confirmed_nonresearch_inputs=latest['input_ids'] if latest else None,
          record_position_s=round(pos/60,3),record_seconds_per_game_second_cumulative=round(pos/tick,4),
          record_seconds_per_game_second_in_minute=round((pos-previous)/3600,4),
          estimated_seconds_with_jobs=round(busy/60,3),estimated_seconds_without_jobs=round(60-busy/60,3),
          jobs_finished=sum(r['finished_tick_est']>tick-3600 for r in complete),
          server_elapsed_s=round(interpolate(game,clock,tick)-clock[0],3)))
        previous=pos
    return summary,pace,table
def save(path,rows):
    with path.open('w',newline='')as f:
        writer=csv.DictWriter(f,list(rows[0]))
        writer.writeheader()
        for row in rows:writer.writerow({k:round(v,4) if type(v)is float else v for k,v in row.items()})
if __name__=='__main__':
    home=Path(__file__).parent
    classes,pace,details=[],[],[]
    for n in (105,106):
        run=Path(sys.argv[1])/f'test{n}'/'runs'/load(home/f'test{n}_first_six.json')['run']
        s,p,d=analyse(run,n,20)
        classes.extend(s);pace.extend(p);details.extend(d)
        print(n,len(d),round(sum(u['estimated_seconds_without_jobs']for u in p),1),p[9],p[-1])
    save(home/'throughput.csv',classes)
    save(home/'pace.csv',pace)
    save(home/'durations.csv',details)
