"""Offline comparison of successful opening jobs with two historical build-request lists.

check_opening(name, jobs) is deterministic and has no I/O. Pass an ordered list of
finished jobs already restricted to the opening by telemetry, or add opening_tick
(elapsed game ticks at completion, 0 inclusive to 21600 exclusive) to each finished
job. Raw jobs.jsonl timestamps are wall time. No elapsed game time can be recovered
from movement.game_ticks, which measures only a sub-action.

Embedded data from outputs/Burner evidence.json. Columns are center x,y, kind,
role, target center (for drills), and all [tick, direction, replay byte] requests.
Only receipt-supported actions are credited. This does not measure production.
"""
from collections import Counter
import json, math

# Numbers are world centers. Labels are from offline replay reconstruction.
_REFERENCE = r'''
{"jehor":["2.0.28",[[-24,29,"stone-furnace","iron",null,[[978,0,57427]]],
[-22,29,"burner-mining-drill","iron",[-24,29],[[1023,12,57555]]],
[-24,31,"stone-furnace","iron",null,[[1439,12,58681]]],
[-24,33,"stone-furnace","iron",null,[[1445,12,58756]]],
[-24,35,"stone-furnace","iron",null,[[1453,12,58809]]],
[-24,37,"stone-furnace","iron",null,[[1459,12,58862]]],
[-22,31,"burner-mining-drill","iron",[-24,31],[[1804,12,59705]]],
[-24,39,"stone-furnace","iron",null,[[4612,12,65824]]],
[-24,41,"stone-furnace","iron",null,[[4624,12,65899]]],
[-24,43,"stone-furnace","iron",null,[[4638,12,65952]]],
[-24,45,"stone-furnace","iron",null,[[4651,12,66005]]],
[-18,45,"stone-furnace","iron",null,[[4724,12,66306]]],
[-18,43,"stone-furnace","iron",null,[[4740,12,66398]]],
[-18,41,"stone-furnace","iron",null,[[4751,12,66451]]],
[-18,39,"stone-furnace","iron",null,[[4763,12,66504]]],
[-18,37,"stone-furnace","iron",null,[[4775,12,66557]]],
[-22,33,"burner-mining-drill","iron",[-24,33],[[4832,12,66926]]],
[-22,35,"burner-mining-drill","iron",[-24,35],[[4979,12,67668]]],
[-22,37,"burner-mining-drill","iron",[-24,37],[[7857,12,75802]]],
[-26,29,"stone-furnace","copper",null,[[8009,12,76720]]],
[-26,31,"stone-furnace","copper",null,[[8016,12,76790]]],
[-26,33,"stone-furnace","copper",null,[[8020,12,76843]]],
[-26,35,"stone-furnace","copper",null,[[8029,12,76896]]],
[-26,37,"stone-furnace","copper",null,[[8036,12,76949]]],
[-26,39,"stone-furnace","copper",null,[[8043,12,77024]]],
[-22,39,"burner-mining-drill","iron",[-24,39],[[8085,12,77207]]],
[-22,41,"burner-mining-drill","iron",[-24,41],[[8619,12,79031]]],
[-22,43,"burner-mining-drill","iron",[-24,43],[[8622,12,79084]]],
[-22,45,"burner-mining-drill","iron",[-24,45],[[8624,12,79126]]],
[-20,37,"burner-mining-drill","iron",[-18,37],[[10983,4,87179]]],
[-20,39,"burner-mining-drill","iron",[-18,39],[[10987,4,87238]]],
[-20,41,"burner-mining-drill","iron",[-18,41],[[10989,4,87291]]],
[-20,43,"burner-mining-drill","iron",[-18,43],[[11472,4,90750]]],
[-20,45,"burner-mining-drill","iron",[-18,45],[[11476,4,90803]]],
[-28,29,"burner-mining-drill","copper",[-26,29],[[11646,4,91628]]],
[-28,31,"burner-mining-drill","copper",[-26,31],[[14699,4,102978]]],
[-28,33,"burner-mining-drill","copper",[-26,33],[[14703,4,103053]]],
[-28,35,"burner-mining-drill","copper",[-26,35],[[14706,4,103106]]],
[-28,37,"burner-mining-drill","copper",[-26,37],[[14710,4,103159]]],
[-28,39,"burner-mining-drill","copper",[-26,39],[[14714,4,103212]]],
[-17,14,"burner-mining-drill","coal",[-19,14],[[15129,12,106863]]],
[-19,14,"burner-mining-drill","coal",[-21,14],[[15134,12,106933]]],
[-21,14,"burner-mining-drill","coal",[-23,14],[[15136,12,106986]]],
[-23,14,"burner-mining-drill","coal",[-25,14],[[15137,12,107028]]],
[-25,14,"burner-mining-drill","coal",[-27,14],[[15139,12,107081]]],
[-27,14,"burner-mining-drill","coal",[-29,14],[[15228,12,107209]]],
[-29,14,"burner-mining-drill","coal",[-29,12],[[15247,0,107296]]],
[-29,12,"burner-mining-drill","coal",[-27,12],[[15278,4,107397]]],
[-27,12,"burner-mining-drill","coal",[-25,12],[[16377,4,114289]]],
[-25,12,"burner-mining-drill","coal",[-23,12],[[16380,4,114364]]],
[-23,12,"burner-mining-drill","coal",[-21,12],[[16383,4,114417]]],
[-21,12,"burner-mining-drill","coal",[-19,12],[[16387,4,114470]]],
[-19,12,"burner-mining-drill","coal",[-17,12],[[16391,4,114523]]],
[-17,12,"burner-mining-drill","coal",[-17,14],[[16451,8,114670],[16558,8,115163]]],
[18,8,"burner-mining-drill","stone",[17.5,6.5],[[17410,0,118675]]],
[16,7,"burner-mining-drill","stone",[17.5,6.5],[[17437,4,118765]]],
[17,5,"burner-mining-drill","stone",[17.5,6.5],[[17461,8,118841]]],
[19,6,"burner-mining-drill","stone",[17.5,6.5],[[17495,12,118906]]],
[17.5,6.5,"iron-chest","stone",null,[[17680,12,120540]]]]],"zaspar":["2.0.77",[[29,-74,"burner-mining-drill","iron",[27,-74],[[1383,12,36290]]],
[27,-74,"stone-furnace","iron",null,[[1452,12,36577]]],
[29,-72,"burner-mining-drill","iron",[27,-72],[[1753,12,38062],[2008,12,38700]]],
[27,-72,"stone-furnace","iron",null,[[1917,12,38494]]],
[29,-70,"burner-mining-drill","iron",[27,-70],[[4277,12,44617]]],
[27,-70,"stone-furnace","iron",null,[[4296,12,44684]]],
[29,-68,"burner-mining-drill","iron",[27,-68],[[9156,12,56006]]],
[29,-66,"burner-mining-drill","iron",[27,-66],[[9159,12,56059]]],
[29,-64,"burner-mining-drill","iron",[27,-64],[[9163,12,56112]]],
[29,-62,"burner-mining-drill","iron",[27,-62],[[9166,12,56165]]],
[27,-68,"stone-furnace","iron",null,[[9212,12,56365]]],
[27,-66,"stone-furnace","iron",null,[[9217,12,56434]]],
[27,-64,"stone-furnace","iron",null,[[9220,12,56487]]],
[27,-62,"stone-furnace","iron",null,[[9223,12,56540]]],
[29,-60,"burner-mining-drill","iron",[27,-60],[[9302,12,57367]]],
[27,-60,"stone-furnace","iron",null,[[9326,12,57443]]],
[31,-74,"burner-mining-drill","iron",[33,-74],[[9690,4,60738]]],
[33,-74,"stone-furnace","iron",null,[[9769,4,61003]]],
[33,-72,"stone-furnace","iron",null,[[9775,4,61073]]],
[33,-70,"stone-furnace","iron",null,[[9778,4,61126]]],
[33,-68,"stone-furnace","iron",null,[[9781,4,61201]]],
[33,-66,"stone-furnace","iron",null,[[9786,4,61254]]],
[33,-64,"stone-furnace","iron",null,[[9790,4,61307]]],
[33,-62,"stone-furnace","iron",null,[[9795,4,61360]]],
[33,-60,"stone-furnace","iron",null,[[9801,4,61413]]],
[31,-72,"burner-mining-drill","iron",[33,-72],[[10005,4,63003]]],
[31,-70,"burner-mining-drill","iron",[33,-70],[[10090,4,63315],[10234,4,63547]]],
[31,-68,"burner-mining-drill","iron",[33,-68],[[10447,4,64305]]],
[31,-66,"burner-mining-drill","iron",[33,-66],[[10663,4,65188]]],
[31,-64,"burner-mining-drill","iron",[33,-64],[[10881,4,66091]]],
[31,-62,"burner-mining-drill","iron",[33,-62],[[11092,4,67087]]],
[31,-60,"burner-mining-drill","iron",[33,-60],[[11311,4,68078]]],
[-61,-76,"burner-mining-drill","coal",[-63,-76],[[13221,12,73997]]],
[-63,-76,"burner-mining-drill","coal",[-63,-78],[[13241,0,74051]]],
[-63,-78,"burner-mining-drill","coal",[-63,-80],[[13250,0,74121]]],
[-63,-80,"burner-mining-drill","coal",[-63,-82],[[13261,0,74196]]],
[-63,-82,"burner-mining-drill","coal",[-63,-84],[[13271,0,74249]]],
[-63,-84,"burner-mining-drill","coal",[-63,-86],[[13309,4,74333],[15915,0,83229]]],
[-61,-84,"burner-mining-drill","coal",[-61,-82],[[13331,8,74420]]],
[-61,-82,"burner-mining-drill","coal",[-61,-80],[[13336,8,74479]]],
[-61,-80,"burner-mining-drill","coal",[-61,-78],[[13338,8,74521]]],
[-61,-78,"burner-mining-drill","coal",[-61,-76],[[13445,8,75106]]],
[-63,-86,"burner-mining-drill","coal",[-61,-86],[[15937,4,83341]]],
[-61,-86,"burner-mining-drill","coal",[-61,-84],[[15956,8,83406]]],
[-65,-76,"burner-mining-drill","coal",[-67,-76],[[15998,12,83631]]],
[-67,-76,"burner-mining-drill","coal",[-67,-78],[[16028,0,83743]]],
[-67,-78,"burner-mining-drill","coal",[-67,-80],[[16034,0,83813]]],
[-67,-80,"burner-mining-drill","coal",[-67,-82],[[16037,0,83866]]],
[-67,-82,"burner-mining-drill","coal",[-67,-84],[[16040,0,83919]]],
[-67,-84,"burner-mining-drill","coal",[-67,-86],[[16047,0,83972]]],
[-67,-86,"burner-mining-drill","coal",[-65,-86],[[16079,4,84056]]],
[-65,-86,"burner-mining-drill","coal",[-65,-84],[[16202,8,84767]]],
[-65,-84,"burner-mining-drill","coal",[-65,-82],[[16206,8,84826]]],
[-65,-82,"burner-mining-drill","coal",[-65,-80],[[16208,8,84879]]],
[-65,-80,"burner-mining-drill","coal",[-65,-78],[[16284,8,85311],[16412,8,85623]]],
[-65,-78,"burner-mining-drill","coal",[-65,-76],[[16583,8,86368]]],
[0,-61,"burner-mining-drill","copper",[2,-61],[[18644,4,95525]]],
[0,-63,"burner-mining-drill","copper",[2,-63],[[18654,4,95595]]],
[0,-65,"burner-mining-drill","copper",[2,-65],[[18661,4,95670]]],
[0,-67,"burner-mining-drill","copper",[2,-67],[[18669,4,95723]]],
[0,-69,"burner-mining-drill","copper",[2,-69],[[18678,4,95776]]],
[0,-71,"burner-mining-drill","copper",[2,-71],[[18687,4,95829]]],
[0,-73,"burner-mining-drill","copper",[2,-73],[[18697,4,95882]]],
[0,-75,"burner-mining-drill","copper",[2,-75],[[18705,4,95935]]],
[2,-75,"stone-furnace","copper",null,[[18810,4,96263]]],
[2,-73,"stone-furnace","copper",null,[[18816,4,96333]]],
[2,-71,"stone-furnace","copper",null,[[18819,4,96386]]],
[2,-69,"stone-furnace","copper",null,[[18823,4,96439]]],
[2,-67,"stone-furnace","copper",null,[[18945,4,97187]]],
[2,-65,"stone-furnace","copper",null,[[18948,4,97257]]],
[2,-63,"stone-furnace","copper",null,[[18950,4,97310]]],
[2,-61,"stone-furnace","copper",null,[[18952,4,97363]]],
[0,-95,"burner-mining-drill","stone",[-0.5,-96.5],[[20897,0,110081]]],
[-2,-96,"burner-mining-drill","stone",[-0.5,-96.5],[[20920,4,110171]]],
[-1,-98,"burner-mining-drill","stone",[-0.5,-96.5],[[20941,8,110294]]],
[1,-97,"burner-mining-drill","stone",[-0.5,-96.5],[[20963,12,110384]]],
[-0.5,-96.5,"wooden-chest","stone",null,[[21023,0,110630]]]]]}
'''
_DRILL='burner-mining-drill'
_FURNACE='stone-furnace'
_FUEL={'wood','coal','solid-fuel','rocket-fuel','nuclear-fuel'}
_VECTOR={0:(-.5,-1.3),4:(1.3,-.5),8:(.5,1.3),12:(-1.3,.5)}
_LIMIT=21600

def _number(x):
    return type(x) in (float,int) and math.isfinite(x)

def _integer(x):
    return _number(x) and x==int(x)

def _point(d,tiles=False):
    if not isinstance(d,dict):return None
    x,y=d.get('x'),d.get('y')
    valid=_integer if tiles else _number
    return (x,y) if valid(x) and valid(y) else None

def _direction(r):
    value=r.get('direction')
    return int(value) if _integer(value) and value in _VECTOR else None

def _footprint(center,name):
    x,y=center
    width=2 if name in (_DRILL,_FURNACE) else 1
    u,v=x-width/2,y-width/2
    return {(u+i,v+j) for i in range(width) for j in range(width)}

def _box(b):
    if not isinstance(b,dict):return None
    values=[b.get(k) for k in ('min_x','min_y','max_x','max_y')]
    if not all(map(_integer,values)):return None
    x,y,X,Y=map(int,values)
    if not (0<=X-x<64 and 0<=Y-y<64):return None
    if b.get('width',X-x+1)!=X-x+1 or b.get('height',Y-y+1)!=Y-y+1:return None
    return {(i,j) for i in range(x,X+1) for j in range(y,Y+1)}

def _reference(name):
    if name not in ('jehor','zaspar'):
        raise ValueError("name must be 'jehor' or 'zaspar'")
    version,raw=json.loads(_REFERENCE)[name]
    sites={}
    for rank,(x,y,kind,role,target,requests) in enumerate(raw,1):
        drill=kind==_DRILL
        sites[x,y]=dict(rank=rank,x=x,y=y,name=kind,role=role,target=target,requests=requests,
            initial= requests[0][1] if drill else None,final=requests[-1][1] if drill else None,
            first=None,first_direction=None,latest=None,direction=None,changes=[],removed=None,
            builds=0,present=False,fuel={},plates=0)
    return version,sites

def check_opening(name,jobs):
    """Return a JSON-serializable evidence report. Job and result indexes are zero-based."""
    version,sites=_reference(name)
    # Do not combine timed and untimed jobs to make a timed opening claim.
    timed=any(isinstance(j,dict) and 'opening_tick'in j for j in jobs)
    by_tile={};seen=set();first_order=[];transfers=[];ignored=Counter();accepted=0
    def retire(xy,ref):
        site=sites[xy]
        for tile in _footprint(xy,site['name']):by_tile.pop(tile,None)
        site.update(present=False,removed=ref,direction=None)
    def connected(xy):
        s=sites[xy];direction=s['direction']
        if not s['present'] or direction is None:return False
        dx,dy=_VECTOR[direction]
        tile=math.floor(xy[0]+dx),math.floor(xy[1]+dy)
        return by_tile.get(tile)==tuple(s['target'])
    metal={tuple(s['target']):xy for xy,s in sites.items()
            if s['name']==_DRILL and s['role']in ('iron','copper')}
    for i,j in enumerate(jobs):
        if not isinstance(j,dict) or j.get('phase')!='finished' or j.get('status')!='completed' or j.get('error'):
            ignored['unconfirmed_job']+=1;continue
        tick=j.get('opening_tick')
        if timed and not (_integer(tick) and 0<=tick<_LIMIT):
            ignored['outside_or_unclocked']+=1;continue
        uid=j.get('job_id')
        if not isinstance(uid,str) or not uid:
            ignored['unidentified_job']+=1;continue
        if uid in seen:ignored['repeated_job']+=1;continue
        seen.add(uid)
        act=j.get('action');results=j.get('results')
        if act not in ('mine','rotate','build','insert','extract'):continue
        if not isinstance(results,list) or (act in ('insert','extract') and len(results)!=1):
            ignored['ambiguous_results']+=1;continue
        accepted+=1
        for k,r in enumerate(results):
            if not isinstance(r,dict) or r.get('ok') is not True or r.get('error'):
                ignored['unconfirmed_result']+=1;continue
            ref=dict(job_id=uid,job_index=i,result_index=k,at=j.get('completed_at') or j.get('at'),opening_tick=tick)
            item=r.get('name')
            if act=='mine':
                entity=r.get('entity')
                xy=_point(entity.get('center')) if isinstance(entity,dict) else None
                if xy in sites and sites[xy]['present'] and item==sites[xy]['name'] and entity.get('name',item)==item:
                    retire(xy,ref)
                continue
            if act=='build':
                xy=_point(r.get('actual_center'))
                occupied=_box(r.get('occupied_tiles'))
                expected=sites.get(xy)
                if xy is None or not isinstance(item,str) or not item or r.get('placed_with_item',item)!=item:
                    ignored['malformed_build']+=1;continue
                matches=bool(expected and item==expected['name'])
                if matches and 'occupied_tiles' not in r:occupied=_footprint(xy,item)
                if not occupied or (matches and occupied!=_footprint(xy,item)):
                    ignored['missing_or_conflicting_footprint']+=1;continue
                # A later successful build occupying a tracked square supersedes it.
                for old in {by_tile[q] for q in occupied if q in by_tile}:retire(old,ref)
                if not matches:continue
                d=_direction(r) if item==_DRILL else None
                if not expected['first']:
                    expected.update(first=ref,first_direction=d)
                    first_order.append(expected['rank'])
                if item==_DRILL:expected['changes'].append(dict(**ref,action='build',direction=d))
                expected.update(direction=d,present=True,latest=ref,removed=None,builds=expected['builds']+1)
                for tile in occupied:by_tile[tile]=xy
                continue
            if act=='rotate':
                xy=by_tile.get(_point(r,tiles=True))
                if xy and item==_DRILL and item==sites[xy]['name']:
                    s=sites[xy];d=_direction(r)
                    s['changes'].append(dict(**ref,action='rotate',direction=d))
                    s.update(direction=d,latest=ref)
                continue
            payload=j.get('payload')
            if not isinstance(payload,dict):continue
            tile=_point(payload.get('entity'),tiles=True);xy=by_tile.get(tile)
            if not xy:continue
            s=sites[xy];qty=r.get('inserted');got=r.get('removed')
            if r.get('entity')!=s['name'] or not _integer(qty) or qty<=0 or not _integer(got) or got!=qty:continue
            want=payload.get('count')
            if want is not None and want!='all' and (not _integer(want) or qty!=want):continue
            what=payload.get('item')
            if not isinstance(what,str):continue
            if act=='insert' and what in _FUEL and s['name'] in (_DRILL,_FURNACE):
                s['fuel'][what]=s['fuel'].get(what,0)+qty
            elif act=='extract' and xy in metal and what==s['role']+'-plate':
                s['plates']+=qty
            else:continue
            linked=connected(metal[xy]) if xy in metal else connected(xy)
            transfers.append(dict(**ref,action=act,item=what,count=qty,x=xy[0],y=xy[1],
                                  entity=s['name'],role=s['role'],linked_at_transfer=linked))
    drill_sites=[s for s in sites.values() if s['name']==_DRILL]
    turns=[];pairs=[]
    for s in drill_sites:
        xy=s['x'],s['y'];tar=sites[tuple(s['target'])]
        s['initial_match']=s['first_direction']==s['initial']
        s['final_match']=s['present'] and s['direction']==s['final']
        s['linked']=connected(xy)
        if s['initial']!=s['final'] or len(s['changes'])>1:
            after=next((r for r in s['changes'][1:] if r['direction']==s['final']),None)
            expected=s['initial']!=s['final']
            matched=bool(expected and s['initial_match'] and after)
            turns.append(dict(x=xy[0],y=xy[1],initial=s['initial'],final=s['final'],expected=expected,
                              initial_match=s['initial_match'],final_match=s['final_match'],observed=matched,
                              via=after['action'] if matched else None,changes=s['changes']))
        if s['role'] in ('iron','copper'):
            before=tar['rank']<s['rank']
            actual=tar['rank'] in first_order and s['rank'] in first_order
            order=(first_order.index(tar['rank'])<first_order.index(s['rank'])) if actual else None
            pairs.append(dict(role=s['role'],drill=list(xy),furnace=s['target'],connected=s['linked'],
                expected_furnace_first=before,furnace_first=order,order_matches=order==before if actual else None,
                drill_fuel=s['fuel'],furnace_fuel=tar['fuel'],plates=tar['plates']))
    n=len(first_order);prefix=0
    while prefix<n and first_order[prefix]==prefix+1:prefix+=1
    comparisons=n*(n-1)//2
    reversed_pairs=sum(a>b for i,a in enumerate(first_order)for b in first_order[i+1:])
    counts=dict(expected_sites=len(sites),matched_sites=n,present_sites=sum(s['present'] for s in sites.values()),
                expected_drills=len(drill_sites),matched_drills=sum(bool(s['first'])for s in drill_sites),
                initial_facing=sum(s['initial_match']for s in drill_sites),final_facing=sum(s['final_match']for s in drill_sites),
                expected_pairs=len(pairs),connected_pairs=sum(q['connected']for q in pairs),
                coal_links=sum(s['linked'] and s['role']=='coal' for s in drill_sites),
                stone_links=sum(s['linked'] and s['role']=='stone' for s in drill_sites),
                fuel_items=sum(t['count'] for t in transfers if t['action']=='insert'),
                plate_items=sum(t['count'] for t in transfers if t['action']=='extract'),
                connected_plate_items=sum(t['count'] for t in transfers if t['action']=='extract' and t['linked_at_transfer']))
    return dict(name=name,version=version,scope=dict(reference_ticks=[0,_LIMIT],clock='opening_tick' if timed else 'caller_prefiltered',
                 jobs_reviewed=accepted,ignored=dict(ignored)),counts=counts,
                 order=dict(first_site_ranks=first_order,matching_prefix=prefix,comparable=comparisons,
                            in_order=comparisons-reversed_pairs,inversions=reversed_pairs),
                 turns=turns,sites=list(sites.values()),pairs=pairs,transfers=transfers,
                 notes=['The reference records build requests. Rank excludes repeats and ignores unrelated jobs.',
                        'Presence and links describe the last known successful receipts. Destruction and production are unobserved.',
                        'Only drill facing affects the link. Fuel and plate counts are historical transfers, including before removals.',
                        'Raw job timestamps are wall time. Without opening_tick the caller must restrict jobs to the first six game minutes.'])
