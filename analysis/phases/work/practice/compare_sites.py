"""Look for the two JeHor ghost and drill pairs in disjoint attempts, including skipped steps."""
from pathlib import Path
import json,sys
from evidence import load,lines,digest,BASE,receipt_pairs,slot_rows
from route_receipts import key
SITES={659:(-22,45),662:(-20,45),1429:(-22,45),2116:(-20,45)}
def extract(path):
    w=path/'workspace'
    reg=load(path.parents[1]/'roster.json')
    run=load(path/'run.json')
    manifest=load(w/'plan.json')
    check=manifest['sha256']
    if (reg['category']!='practice' or reg['reference']!='jehor' or reg['baseline_sha256']!=BASE['jehor'][0]
        or run['id']!=path.name or run['hashes']['baseline_save']!=digest(path/'game.zip') or
        reg['baseline_sha256']!=run['hashes']['baseline_save'] or manifest['record']!='jehor'):
        raise ValueError('wrong start')
    for name in ('route.py','route.jsonl','jehor_opening.jsonl','execute.py'):
        if name in check and digest(w/name)!=check[name]:raise ValueError('manifest mismatch')
    jobs,meta=receipt_pairs(lines(path/'jobs.jsonl'))
    if meta['issues']:raise ValueError('unpaired receipts')
    byid={j['job_id']:j for j in jobs}
    notes=[]
    submissions={}
    for l in lines(w/'links.jsonl'):
        ids=l.get('inputs') or []
        chosen=[(ix,i) for ix,i in enumerate(ids) if i in SITES]
        if not chosen:continue
        if l['stage']=='unissued':
            notes.extend(dict(input_no=i,status='unissued',reason=l.get('why')) for ix,i in chosen)
        elif l['stage']=='submitted':submissions[l['job_id']]=l
        elif l['stage']=='finished':
            sub=submissions[l['job_id']]
            j=byid[l['job_id']]
            assert all(sub[f]==l[f] for f in ('inputs','action','attempt'))
            assert j['idempotency_key']==key(ids,j['action'],j['payload'],l['attempt'])
            assert j['action']==l['action']=='build' and j['results']==l['results'] and j['status']==l['status']
            slots=list(slot_rows(j))
            assert len(slots)==len(ids)
            for ix,i in chosen:
                s=slots[ix]
                q=s['request']
                actual=s['result'] or {}
                x,y=SITES[i]
                assert q['anchor']==dict(x=x-1,y=y-1)
                assert q['name']==('stone-furnace' if i in (659,662) else 'burner-mining-drill')
                if s['ok']:
                    assert actual['actual_center']==dict(x=x,y=y)
                    if i in (1429,2116):assert actual['direction']==q['direction']==(12 if i==1429 else 4)
                notes.append(dict(input_no=i,status='built' if s['ok'] else 'failed',at=j['at'],job=j['job_id'],slot=ix,attempt=l['attempt'],action=q,
                                  center=actual.get('actual_center'),direction=actual.get('direction'),error=s['error']))
    other=[]
    mined=[]
    queued=0
    furnace_orders=[]
    for j in jobs:
        if j['action']=='mine' and len(mined)<5:
            for item in j['results']:
                if item.get('ok') and item.get('items',{}).get('stone'):
                    mined.append(dict(job=j['job_id'],at=j['at'],name=item['name'],stone=item['items']['stone']))
        if j['action']=='craft' and j['payload'].get('item')=='stone-furnace':
            if len(mined)<5:
                queued+=sum(x.get('queued',0) for x in j['results'] if x.get('ok'))
            elif not furnace_orders or not furnace_orders[-1]['ok']:
                result=j['results'][0]
                furnace_orders.append(dict(job=j['job_id'],at=j['at'],request=j['payload']['count'],ok=result['ok'],
                    queued=result.get('queued'),craftable=(result.get('detail') or {}).get('craftable'),error=result.get('error')))
    stock=sum(q['stone'] for q in mined)-queued*5
    assert len(mined)==5 and queued==26
    for j in jobs:
        if j['action']!='build':continue
        for s in slot_rows(j):
            if s['ok'] and tuple(s['result']['actual_center'][k]for k in ('x','y')) in SITES.values():
                other.append(dict(at=j['at'],job=j['job_id'],slot=s['slot'],name=s['result']['name'],center=s['result']['actual_center']))
    service=[]
    for j in jobs:
        if j['action'] not in ('insert','extract') or 'entity' not in j['payload']:continue
        tile=j['payload']['entity']
        for s in slot_rows(j):
            if not s['ok']:continue
            for x in (-24,-22,-20,-18):
                if tile['x'] not in (x-1,x) or tile['y'] not in (44,45):continue
                service.append(dict(center=[x,45],at=j['at'],job=j['job_id'],action=j['action'],
                    item=j['payload']['item'],amount=s['amount'],entity=s['result'].get('entity')))
    return dict(run=run['id'],registered_role=reg['role'],map=reg['baseline_sha256'],program=check.get('execute.py',check['route.py']),
        route=check['route.jsonl'],selected_jobs=notes,confirmed_at_sites=other,first_five_rocks=mined,early_furnace_orders=queued,
        estimated_stone_at_508=stock,estimated_craftable=stock//5,furnace_receipts_at_508=furnace_orders,
        service=service,scope='Selected sites, transfers and early stone receipts only, no launch outcome.')
if __name__=='__main__':
    if len(sys.argv)>1:
        root=Path(sys.argv[1])
        data=[extract(root/seat/'runs'/id) for seat,id in [('test105','2026-12-21_20-58-34_PST-cb2f7bf3'),('test101','2026-12-21_21-21-06_PST-1e4b5be7')]]
        assert data[0]['route']==data[1]['route']
        print(json.dumps(data,indent=2))
