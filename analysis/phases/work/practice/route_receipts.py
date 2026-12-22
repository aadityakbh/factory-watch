"""Join the shared route actor log and the server's receipts. No game imports or calls."""
import hashlib
import json
from collections import Counter
from pathlib import Path

def sha(data):
    return hashlib.sha256(data).hexdigest()

def key(ids, action, payload, attempt):
    return 'route-' + sha(json.dumps([ids, action, payload, attempt],sort_keys=True).encode())[:28]

def posint(n):
    return type(n) is int and n > 0

def expected(rows, action, payload):
    """Use only one-to-one jobs or batches for which all input contributions are known."""
    if not rows or any(not r or r.get('action') != action or r.get('skip') for r in rows):
        return None
    req = [r['payload'] for r in rows]
    if any(not isinstance(p,dict) for p in req):
        return None
    if len(req) == 1:
        r, p = rows[0], req[0]
        mode = r.get('driver_can_resolve')
        if r.get('confidence') == 'hole':
            n = payload.get('count')
            if not posint(n) or dict(p,count=n) != payload:
                return None
            if (mode,action,p.get('item')) == ('craft-max','craft','stone-furnace'):
                return 'variable quantity'
            if (mode,action,p.get('item')) == ('insert-held','insert','coal') and n<=r.get('resolve_cap',50):
                return 'variable quantity'
            return None
        return 'guide' if p == payload else None
    if action in ('insert','craft') and all(posint(p.get('count')) and
            dict(p,count=0)==dict(payload,count=0) for p in req) and all(r.get('confidence')!='hole' for r in rows):
        if sum(p['count'] for p in req) == payload.get('count'):
            return 'grouped quantity'
    if action in ('build','mine') and all(r.get('confidence')!='hole' for r in rows):
        k = 'entities' if action=='build' else 'targets'
        if all(list(p)==[k] and len(p[k])==1 for p in req) and payload=={k:[p[k][0] for p in req]}:
            return 'per slot'
    return None

def verify_slot(slot, recorded):
    a,q,r = slot['action'],slot['request'],slot['result'] or {}
    if not slot['ok']:
        return slot['error']
    if slot['status'] != 'completed':
        return 'incomplete job'
    if a in ('insert','extract','craft') and type(q.get('count')) is int and slot['amount'] != q['count']:
        return 'partial or excess quantity'
    if a == 'build':
        if recorded.get('action')!='build' or recorded.get('subject') != q['name']:
            return 'unverified item'
        if any(recorded.get(axis) != r['actual_center'][axis] for axis in ('x','y')):
            return 'center mismatch'
        if str(q.get('direction')) != str(recorded.get('direction')) or r.get('direction')!=q.get('direction'):
            return 'direction mismatch'
    if a not in ('build','extract','insert','mine','craft','research','set-recipe'):
        return 'unverified action'
    return ''

def join(opening, route, links, jobs, slot_rows):
    index = {r['input_no']:r for r in opening}
    absent = [i for i in index if i not in route]
    if len(index) != len(opening) or any(route[i]['tick'] != r['record_tick'] for i,r in index.items() if i in route):
        raise ValueError('guide and route inputs disagree')
    byjob = {j['job_id']:j for j in jobs}
    submitted, finished, accounted, exact, paired = {}, set(), set(), set(), set()
    detail, issues, handoffs = [], [], []
    for n,log in enumerate(links,1):
        ids,stage,jid=log.get('inputs'),log.get('stage'),log.get('job_id')
        if stage in ('plan','cancel-request'):
            continue
        if stage=='handoff':
            handoffs.append(dict(line=n,next_input=log.get('next_input')))
            continue
        if not isinstance(ids,list) or any(not posint(i) or (i not in route and i not in index) for i in ids) or len(set(ids))!=len(ids):
            issues.append([n,'unrecognized inputs'])
            continue
        if stage=='unissued':
            detail.append(dict(line=n,inputs=ids,match='unissued',why=log.get('why')))
            accounted.update(ids)
            continue
        if not jid or stage not in ('submitted','finished'):
            issues.append([n,'unrecognized link'])
            continue
        if stage=='submitted':
            if jid in submitted:
                issues.append([n,'job ID reused'])
            else:
                submitted[jid]=log
            continue
        if jid in finished:
            issues.append([n,'duplicate finish'])
            continue
        finished.add(jid)
        start,job=submitted.get(jid),byjob.get(jid)
        if not start or not job or any(start.get(k)!=log.get(k) for k in ('inputs','action','attempt')):
            issues.append([n,'missing or inconsistent job link'])
            continue
        a,p,attempt=job['action'],job['payload'],log.get('attempt')
        if not posint(attempt) or key(ids,a,p,attempt)!=job.get('idempotency_key') or any(
                log.get(k)!=job.get(k) for k in ('status','action','results')):
            issues.append([n,'key or result mismatch'])
            continue
        accounted.update(ids)
        paired.add(jid)
        mode=expected([index.get(i) for i in ids],a,p) if ids else None
        slots=list(slot_rows(job))
        if not slots or any(i not in route for i in ids) or len(slots) != (len(ids) if mode=='per slot' else 1):
            mode=None
        split = mode=='per slot' or (a=='build' and len(ids)==len(slots)==len(p.get('entities',[])))
        for slot in slots:
            group = [ids[slot['slot']]] if split else ids
            source = route.get(group[0],{}) if len(group)==1 else {}
            reason=verify_slot(slot,source)
            result=slot['result'] or {}
            rec=dict(line=n,inputs=group,ticks=[route.get(i,{}).get('tick') for i in group],job_id=jid,server_line=job['line_number'],
                    at=job['at'],attempt=attempt,action=a,slot=slot['slot'],match=mode or ('outside guide or changed' if ids else 'recovery'),
                    amount=slot['amount'],receipt_ok=slot['ok'],error=reason,actor_ok=log.get('ok'))
            if a=='build':
                rec.update(name=result.get('name'),center=result.get('actual_center'),direction=result.get('direction'),
                           requested_direction=(slot['request'] or {}).get('direction'))
                rec['site_confirmed']=reason in ('','direction mismatch')
                rec['direction_confirmed']=not reason
            rec['guide_confirmed']=bool(mode and not reason and log.get('ok') is True)
            if rec['guide_confirmed']:
                exact.update(group)
            detail.append(rec)
    stats=dict(guide_inputs=len(index),guide_inputs_outside_route=absent,linked_or_unissued=len(accounted & index.keys()),
               distinct_confirmed_inputs=len(exact),unissued_rows=sum(r['match']=='unissued' for r in detail),
               jobs_without_verified_actor_link=len(set(byjob)-paired),actor_submissions_without_finish=len(set(submitted)-finished),
               build_slots_at_recorded_site=sum(bool(r.get('site_confirmed')) for r in detail),
               build_slots_at_recorded_site_and_direction=sum(bool(r.get('direction_confirmed')) for r in detail),
               first_unaccounted_input=next((i for i in index if i not in accounted),None),handoffs=handoffs,issues=issues,
               row_types=dict(Counter(r['match']for r in detail)),errors=dict(Counter(r['error'] for r in detail if r.get('error'))))
    return stats,detail

def read_route(run, report, jobs, slot_rows):
    if not report['matched_practice'] or report.get('role') not in ('reference','challenger'):
        raise ValueError('a verified practice registration is required')
    w=Path(run)/'workspace'
    manifest=(w/'plan.json').read_bytes()
    plan=json.loads(manifest)
    if plan['record']!=report['reference']:
        raise ValueError('reference name mismatch')
    files={name:(w/name).read_bytes() for name in ('route.py','route.jsonl','links.jsonl')}
    for name in ('opening.jsonl','guide.jsonl','jehor_opening.jsonl','execute.py','continuation.py','fuel.py'):
        if name in plan['sha256']:
            files[name]=(w/name).read_bytes()
    hashes={name:sha(data) for name,data in files.items()}
    if any(plan['sha256'].get(k)!=v for k,v in hashes.items() if k!='links.jsonl'):
        raise ValueError('route changed since manifest')
    def lines(name):
        return [json.loads(row) for row in files.get(name,b'').splitlines() if row.strip()]
    links=lines('links.jsonl')
    opening=lines('opening.jsonl') or lines('guide.jsonl')
    needed={i for log in links for i in log.get('inputs',[])} | {r['input_no'] for r in opening}
    route={}
    for line in files['route.jsonl'].splitlines():
        if not line: continue
        record=json.loads(line)
        if record['input_no'] in needed:
            route[record['input_no']]=record
    stats,detail=join(opening,route,links,jobs,slot_rows)
    stats.update(manifest_sha256=sha(manifest),files=hashes,registered_role=report['role'],
      scope='Actor links cross-checked with engine jobs. Guide confirmations require a matching plan, payload, quantity and result. Grouped inputs share a receipt. Variable quantities are compatible, not verified maxima. A craft receipt proves queueing only. Source directions are compared even for furnaces.')
    return stats,detail
