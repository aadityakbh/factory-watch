"""Read-only minute comparisons for existing saved attempts. Never starts or drives games."""
import argparse,csv,json,sys,hashlib
from pathlib import Path
from collections import Counter
from bisect import bisect_right
from evidence import receipt_pairs,slot_rows,load,lines,stamp,digest,BASE
from opening_validator import _REFERENCE
PACKS=[i+'-science-pack' for i in ('automation','logistic','military','chemical','production','utility','space')]
ITEMS=['iron-plate','copper-plate','coal','stone','burner-mining-drill','electric-mining-drill','stone-furnace','lab','steam-engine','assembling-machine-1','iron-gear-wheel','copper-cable','electronic-circuit']+PACKS
KINDS=['burner-mining-drill','electric-mining-drill','stone-furnace','lab','boiler','steam-engine','assembling-machine-1']
def measured(totals,player):
    bins={}
    with totals.open() as f:
        for r in csv.DictReader(f):
            if r['player'].lower()==player and r['item'] in ITEMS:
                bins[int(r['end_min']),r['flow'],r['item']]=int(r['cumulative'])
    return bins
def locations(jobs):
    known={}
    uncertain=0
    for j in jobs:
        if j['action'] not in ('build','mine'):continue
        for s in slot_rows(j):
            if not s['ok']:continue
            r=s['result']
            if j['action']=='mine':
                ent=r.get('entity') or {}
                c=ent.get('center') or {}
                if 'x' in c and 'y' in c:known.pop((r['name'],c['x'],c['y']),None)
                elif r.get('name') in KINDS:uncertain+=1
                continue
            c=r['actual_center']
            site=(r['name'],c['x'],c['y'])
            t=r.get('occupied_tiles') or {}
            rectangle=None
            if all(x in t for x in ('min_x','max_x','min_y','max_y')):
                rectangle=(t['min_x'],t['max_x'],t['min_y'],t['max_y'])
                for s,b in list(known.items()):
                    if b and max(b[0],rectangle[0])<=min(b[1],rectangle[1]) and max(b[2],rectangle[2])<=min(b[3],rectangle[3]):
                        known.pop(s)
            else:uncertain+=1
            known[site]=rectangle
    return set(known),uncertain

def wanted(route,player,until):
    initial={(name,x,y) for x,y,name,*extra in json.loads(_REFERENCE)[player][1]}
    targets={}
    missing=0
    for v in route:
        if v['tick']>until:break
        if v['action']!='build':continue
        key=(v.get('subject'),v.get('x'),v.get('y'))
        if None in key or v.get('build_mode','').strip()!='normal':
            missing+=1
            continue
        if v['tick']<21600 and key[0] in ('burner-mining-drill','stone-furnace','iron-chest','wooden-chest') and key not in initial:
            missing+=1
            continue
        targets.setdefault(key,v['input_no'])
    return targets,missing

def compare(run,flow,pose):
    meta=load(run/'run.json')
    reg=load(run.parents[1]/'roster.json')
    player=reg['reference']
    if (reg['role']!='reference' or reg['category']!='practice' or reg['version']!='2.1.28' or
        reg['baseline_sha256']!=BASE[player][0] or digest(run/'game.zip')!=BASE[player][0] or
        meta['hashes']['baseline_save']!=BASE[player][0] or meta['id']!=run.name):
        raise ValueError('unverified reference assignment')
    tel=lines(run/'telemetry.jsonl')
    if not tel:return [],{}
    jobs,info=receipt_pairs(lines(run/'jobs.jsonl'))
    jobs.sort(key=lambda j:j['at'])
    if info['issues']:raise ValueError(info['issues'][:1])
    times=[stamp(j['at'])for j in jobs]
    ts=[s['game_ticks'] for s in tel]
    sample_times=[stamp(s['observed_at']) for s in tel]
    if ts!=sorted(ts) or any(s['tick']-meta['baseline_tick']!=s['game_ticks'] for s in tel):
        raise ValueError('clock discontinuity')
    w=run/'workspace'
    policy=load(w/'plan.json')
    if policy['record']!=player or digest(w/'route.jsonl')!=policy['sha256']['route.jsonl']:raise ValueError('unexpected plan')
    route=[]
    with (w/'route.jsonl').open() as f:
        for line in f:
            r=json.loads(line)
            if r['tick']>ts[-1]:break
            route.append(r)
    linked={r['job_id']:r['inputs'] for r in lines(w/'links.jsonl') if r.get('stage')=='finished' and r.get('inputs')}
    bins=measured(flow,player)
    positions={r['tick']:r['character']for r in lines(pose)} if player=='zaspar' else {}
    rows=[]
    first_site=None
    first_production=None
    events=[]
    for j in jobs:
        if j['action'] not in ('insert','research'):continue
        for slot in slot_rows(j):
            if not slot['ok']:continue
            q,r=slot['request'],slot['result']
            if j['action']=='research' and q.get('technology')=='electric-mining-drill':event='electric_order'
            elif j['action']=='insert' and r.get('entity')=='boiler' and q.get('item')=='coal':event='boiler_coal'
            elif j['action']=='insert' and r.get('entity')=='lab' and q.get('item')=='automation-science-pack':event='lab_red'
            else:continue
            ix=bisect_right(sample_times,stamp(j['at']))
            if ix<len(tel):events.append((ts[ix],event,slot.get('amount')))
    kinds=set(KINDS)
    for m in range(1,ts[-1]//3600+1):
        end=3600*m
        index=bisect_right(ts,end)-1
        if index<0 or end-ts[index]>300:
            rows.append(dict(minute=m,sample_status='unknown'))
            continue
        sample=tel[index]
        before=bisect_right(times,stamp(sample['observed_at']))
        after=bisect_right(times,stamp(tel[min(index+1,len(tel)-1)]['observed_at'])) if ts[index]<end else before
        standing,uncertain=locations(jobs[:before])
        targets,ignored=wanted(route,player,end)
        overlap=standing & set(targets)
        missing=set(targets)-standing
        first=min((targets[k] for k in missing),default=None)
        border=any(j['action'] in ('build','mine') for j in jobs[before:after])
        if (missing or standing-set(targets)) and first_site is None:
            first_site=dict(minute=m,first_missing_request=first,boundary_uncertain=border,extra_sites=len(standing-set(targets)))
        ids=next((linked[j['job_id']] for j in reversed(jobs[:before]) if j['job_id']in linked),[])
        row=dict(minute=m,sample_status='observed',name=player,attempt=meta['id'],game_seconds=round(ts[index]/60,3),
                 elapsed_seconds=round(sample.get('practice_wall_seconds',0),3),sample_lag_seconds=round((end-ts[index])/60,3),
                 nearby_build_or_mine=int(border),last_linked_input=ids[-1] if ids else None,
                 estimated_standing=len(standing),requested_unique_sites=len(targets),same_item_and_center=len(overlap),
                 first_missing_request=first,unresolved_placements=ignored,unresolved_footprints=uncertain)
        row['electric_unlocked']=sample.get('research',{}).get('electric-mining-drill') is True
        row['first_sample_electric_unlock_s']=next((round(t['game_ticks']/60,3)for t in tel[:index+1]if t.get('research',{}).get('electric-mining-drill') is True),None)
        for event in ('electric_order','boiler_coal','lab_red'):
            row['first_'+event+'_by_s']=next((round(sec/60,3)for sec,kind,q in events if kind==event and sec<=ts[index]),None)
            if event!='electric_order':row['manual_'+event]=sum(q for sec,kind,q in events if kind==event and sec<=ts[index])
        for axis in ('x','y'):row['human_character_'+axis]=positions.get(end,{}).get(axis)
        groups=[Counter(s[0]for s in collection)for collection in (standing,targets,overlap)]
        kinds.update(k for c in groups for k in c)
        for k in sorted(kinds):
            for c,label in zip(groups,('standing','requested','matched')):row[label+'_'+k]=c[k]
        mismatch=[]
        for k in ITEMS:
            v=sample['production'].get(k,0)
            ref=bins.get((m,'produced',k))
            row['made_'+k]=v
            row['record_made_'+k]=ref
            if ref is not None and ref!=v:mismatch.append(k)
        for k in PACKS:
            v=sample['consumption'].get(k,0)
            ref=bins.get((m,'consumed',k))
            row['used_'+k]=v
            row['record_used_'+k]=ref
            if ref is not None and ref!=v:mismatch.append('used '+k)
        if mismatch and first_production is None:first_production=dict(minute=m,items=mismatch)
        rows.append(row)
    for r in rows:
        if r['sample_status']=='observed':
            for k in sorted(kinds):
                for label in ('standing','requested','matched'):r.setdefault(label+'_'+k,0)
    matched_prefix=0
    for row in rows:
        if row['sample_status']!='observed' or row['nearby_build_or_mine'] or not (
            row['estimated_standing']==row['same_item_and_center']==row['requested_unique_sites']):break
        matched_prefix=row['minute']
    return rows,dict(reference=player,attempt=meta['id'],last_complete_minute=len(rows),request_locations_match_through_minute=matched_prefix,
        first_request_set_difference=first_site,first_measured_production_difference=first_production,
        exact_parity_through_minute=None,source_version=reg['source_version'],practice_version=reg['version'],
        map_sha256=reg['baseline_sha256'],route_sha256=policy['sha256']['route.jsonl'],
        scope='State estimated from build and mine receipts, compared to decoded human requests. No exact human building snapshots or causal attribution.')
def write(rows,path):
    if not rows:raise ValueError('no complete minutes')
    fields=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='') as f:
        writer=csv.DictWriter(f,fields)
        writer.writeheader()
        writer.writerows(rows)
if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for opt in ('lanes','flows','positions','destination'):cli.add_argument(opt,type=Path)
    x=cli.parse_args()
    summary={}
    for n in (105,106):
        orig=load(Path(__file__).with_name(f'test{n}_first_six.json'))['run']
        run=x.lanes/f'test{n}'/'runs'/orig
        if not run.exists():run=x.lanes.parent/'history'/orig/f'test{n}'/'runs'/orig
        rows,summary[n]=compare(run,x.flows,x.positions)
        write(rows,x.destination/f'parity_{n}.csv')
        print(n,summary[n]['first_request_set_difference'],summary[n]['first_measured_production_difference'])
        print([(r['minute'],r.get('estimated_standing'),r.get('requested_unique_sites'),r.get('same_item_and_center'),r.get('first_missing_request')) for r in rows[:8]])
    (x.destination/'parity_summary.json').write_text(json.dumps(summary,indent=2)+'\n')
