"""Offline regression check. Optional argument is a static JeHor opening JSONL to compare.
It checks the 456 *known* linked coal drops. No engine, game files or player API required.
"""
from collections import Counter,defaultdict
from pathlib import Path
import json, sys

HERE=Path(__file__).resolve().parent
S=json.loads((HERE/'handoff_source.json').read_bytes())
START=[[-23,28,'burner-mining-drill'],[-25,28,'stone-furnace']]
GROUND={ev[0]:ev for row in S['fuel'] for ev in row[-1]}
def index(footprints):
    tiles={}
    for x,y,name in footprints:
        if name not in ('burner-mining-drill','stone-furnace'):raise ValueError('unexpected footprint')
        for i in (x,x+1):
            for j in (y,y+1):
                if (i,j) in tiles:raise ValueError(f'overlap at {i},{j}')
                tiles[i,j]=(x,y)
    return tiles

def check(footprints,batches):
    from math import floor
    tiles=index(footprints)
    actual=Counter();target=Counter();errors=defaultdict(list);seen=set()
    for k,x,y,events in batches:
        old=tiles[x,y]
        for i,t,a,b in events:
            if i in seen or [i,t,a,b]!=GROUND[i]:raise ValueError(f'unverified link {i}')
            seen.add(i)
            new=tiles[floor(a),floor(b)]
            actual[old]+=1
            target[new]+=1
            if old!=new:errors[k,old,new].append(i)
    if seen!=GROUND.keys():raise ValueError('missing known links')
    return dict(errors),actual,target

def audit_version(path):
    rows=[json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    ready=START.copy();batches=[]
    for row in rows:
        p=row['payload']
        if row['action']=='build':
            for e in p['entities']:
                if e['name']in ('burner-mining-drill','stone-furnace'):
                    ready.append([e['anchor']['x'],e['anchor']['y'],e['name']])
        ids=[i for i in row['inputs'] if i in GROUND]
        if ids:
            if (row['action']!='insert' or p.get('item')!='coal' or
                len(ids)!=len(row['inputs']) or p['count']!=len(ids)):
                raise ValueError('batch composition changed, review separately')
            batch=[row['step'],p['entity']['x'],p['entity']['y'],[GROUND[i] for i in ids]]
            # The requested machine and each reference target must already be in the plan.
            tiles=index(ready)
            if tuple(batch[1:3]) not in tiles:raise ValueError('transfer before placement')
            batches.append(batch)
        if sum(len(b[-1]) for b in batches)==len(GROUND):break
    return check(ready,batches)[0]

def science():
    tech=S['tech'];rc=S['recipes'];red='automation-science-pack';green='logistic-science-pack'
    steel='steel-processing'
    def costs(order):
        total=seconds=0;result={}
        unlocked={red}
        for name in order:
            r=tech[name]
            assert set(r['prerequisites'])<=unlocked
            assert r['packs']=={red:1}
            total+=r['count'];seconds+=r['count']*r['time']
            result[name]=(total,seconds)
            unlocked.add(name)
        assert set(tech['engine']['prerequisites'])<=unlocked
        return result
    current=costs(S['order'])
    base=S['order'][:2]
    trial=costs(base+[steel,green]);reverse=costs(base+[green,steel])
    later=costs(base+['logistics',steel,green])
    assert S['limits']==[135,135] and current[green]==(160,1475) and current[steel]==(210,1725)
    assert trial[steel]==(85,600) and trial[green]==(160,975)
    assert reverse[green]==(110,725) and reverse[steel]==(160,975)
    assert later[green]==(180,1275)
    assert rc['transport-belt']['tech'] is None and rc['inserter']['tech']=='electronics'
    assert rc['splitter']['tech']==rc['underground-belt']['tech']=='logistics'
    assert [b for b,c in S['costs'].items() if 'fast-inserter' in c]==['parts_extension']
    assert not any({'splitter','underground-belt'}&set(c) for c in S['costs'].values())
    assert rc[red]['time']==5 and rc[red]['inputs']=={'iron-gear-wheel':1,'copper-plate':1}
    assert tech['engine']['packs']=={red:1,green:1} and tech['engine']['time']==15
    # Three continuously supplied AM1 at 0.5 speed. Assume zero backlog at drill unlock.
    from math import ceil
    print('Earliest possible release by packs alone, seconds after the first 35')
    for n in (85,110,160,180,210):
        print(n,ceil((n-35)/3)*10)
    print('Both unlocks, red and lab-seconds:',current[steel],trial[green],later[green])
    print('With 8 pairs per lab for two labs:',trial[green][0]+2*8,'red and',2*8,'green')

def main():
    assert len(GROUND)==456 and len(S['footprints'])==58
    errors,old,new=check(S['footprints'],S['fuel'])
    a=(-23,42);b=(-23,44)
    assert errors=={(151,a,b):[2041], (278,a,b):[3330,3348,3381],
                    (358,a,b):[4182,4198,4266],(430,a,b):[4666,4685,4688]}
    assert (old[a],old[b],new[a],new[b])==(26,5,16,15)
    assert S['history'].endswith('1e4b5be7')
    got=Counter()
    for job,tick,x,y,n in S['receipts']:got[x-1,y-1]+=n
    assert (got[a],got[b],got[-25,42],got[-25,44])==(26,5,7,5)
    fixed=[[k,x,44 if (k,(x,y),b) in errors else y,points] for k,x,y,points in S['fuel']]
    assert check(S['footprints'],fixed)==({},new,new)
    def ceiling(funds,xy):
        return min(funds[xy]*4000//600,got[-25,xy[1]]*4000//288)
    assert [ceiling(old,p) for p in (a,b)]==[97,33]
    assert [ceiling(new,p) for p in (a,b)]==[97,69]
    for (k,src,dst),ids in errors.items():print(k,src,'->',dst,ids)
    print('Verified 456 coordinates, 10 mismatches, 0 after four target substitutions in memory.')
    science()
if __name__=='__main__':
    main()
    if len(sys.argv)>1:
        mismatches=audit_version(sys.argv[1])
        if mismatches:raise SystemExit('Mismatched links in supplied plan '+str(mismatches))
        print('Supplied plan matches all 456 archived links.')
