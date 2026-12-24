"""Run with Python 3 in the unpacked archive. No external libraries or game required."""
import hashlib, json
from pathlib import Path
root=Path(__file__).resolve().parent
def load(p):return json.loads((root/p).read_bytes())
def rows(p):return [json.loads(s) for s in (root/p).read_bytes().splitlines()if s.strip()]
def check(ok):
    if not ok:raise ValueError('archive or assertion differs from recorded evidence')
def sha(p):return hashlib.sha256((root/p).read_bytes()).hexdigest()
manifest=load('manifest.json')
for p,h in manifest.items():check(sha(p)==h)
o=load('cycle-proof.json')
ore=load('ore-proof.json')
for t in (o['trials'][-1],o['latest'],ore['trial']):
    d=Path(t['id']);p=rows(d/'plan.jsonl')
    check(sha(d/'plan.jsonl')==t['sha256'])
    rr=rows(d/'route.jsonl')
    rec={a['step']:a for a in rr if a['event']=='done'}
    check(rr[-1]['event']in ('blocked','cut') and rr[-1]['raw_tick']==t['last'])
    check(rec[1159]['raw_tick']==54162)
    sample=next(a for a in rows(d/'supply.jsonl')if a['tick']==86400)
    check(all(t['samples']['86400'][k]==sample[k] for k in ('iron','copper','circuits')))
    furnace=[a for a in next(f['machines']for f in rows(d/'machines.jsonl')if f['tick']==86400)if a['name']=='stone-furnace']
    check(sum(a['status']=='working'for a in furnace)==t['samples']['86400']['workingFurnaces'])
    check(sum(a['status']=='no_fuel'for a in furnace)==t['samples']['86400']['dryFurnaces'])
    payments={9:0,15:0,21:0}
    for i,a in rec.items():
        r=p[i]['request'];e=r.get('entity',{})
        if i<=1159 or a['raw_tick']>72000 or p[i]['action']!='extract' or r.get('item')!='electronic-circuit' or e.get('y')!=-77:continue
        check(a['moved']==r['count']==a['inventory']['electronic-circuit']-rec[i-1]['inventory'].get('electronic-circuit',0))
        payments[e['x']]+=a['moved']
    check(list(payments.values())==[60]*3)
    if t==ore['trial']:
        check(rr[-1]['step']==2429 and rr[-1]['raw_tick']==115200)
        totals={'iron-gear-wheel':0,'inserter':0}
        for i,a in rec.items():
            k=p[i]['request'].get('item')
            if i>=1387 and a['action']=='extract' and k in totals:
                check(a['inventory'].get(k,0)-rec[i-1]['inventory'].get(k,0)==a['moved']==p[i]['request']['count'])
                totals[k]+=a['moved']
        check(totals=={'iron-gear-wheel':400,'inserter':156})
        last=next(v for v in rows(d/'supply.jsonl')if v['tick']==115200)
        check((last['iron'],last['copper'],last['circuits'])==(16253,5517,1784))
        sites={(a['request']['anchor']['x'],a['request']['anchor']['y'])for a in p[1921:1955]if a['action']=='build'and a['request']['name']=='stone-furnace'}
        machines=next(x for x in rows(d/'machines.jsonl')if x['tick']==115200)['machines']
        held=sum(i['count']for m in machines if m['name']=='stone-furnace'and (m['x']-1,m['y']-1)in sites for i in m.get('output')or []if i['name']=='iron-plate')
        paid=sum(a['moved']for i,a in rec.items()if a['action']=='extract'and p[i]['request']['item']=='iron-plate' and tuple(p[i]['request']['entity'][k]for k in ('x','y'))in sites)
        check(len(sites)==12 and (held,paid)==(672,624))
    elif t==o['latest']:
        check(rec[1812]['moved']==8 and rec[1812]['raw_tick']==84988 and rr[-1]['step']==1893)
        plate={'iron-plate':0,'copper-plate':0}; bill=load('hotclear-plan.json')
        for j,xy,k,n,_ in bill['additionalTransfers']:
            i=bill['oldToNew'][str(j)]+1
            if i not in rec:continue
            check(p[i]['request']['entity']=={'x':xy[0],'y':xy[1]} and n==rec[i]['moved']==rec[i]['inventory'][k]-rec[i-1]['inventory'].get(k,0))
            plate[k]+=n
        check(plate==o['earlierPlatePickups'])
    else:check(rr[-1]['step']==1795 and rec[1794]['inventory']['coal']==704)
    print(t['label'],payments,'stop',t['last'],'step',rr[-1]['step'])
v=o['screen']['remaining']
check(v['combined']['minimumTicks']==max(v['boundsTicks'].values())==6561039)
check(o['futureIronRequired']==19850-8614-o['latestCapacity']['ceiling']['iron-plate'])
check(o['latestMeanEffectiveStart']==115200-o['futureIronRequired']*192/12)
f=load('new-integration.json');d=Path(f['id'])
check(sha(d/'plan.jsonl')==f['sha'])
rec={a['step']:a for a in rows(d/'route.jsonl')if a['event']=='done'}
p=rows(d/'plan.jsonl')
for kind,total in [('inserter',156),('iron-gear-wheel',400)]:
    payments=[]
    for i,a in rec.items():
        if a['raw_tick']<=63037 or p[i]['action']!='extract' or p[i]['request']['item']!=kind:continue
        check(a['moved']==p[i]['request']['count']==a['inventory'].get(kind,0)-rec[i-1]['inventory'].get(kind,0))
        payments.append(a['moved'])
    check(sum(payments)==total)
check(f['sample']['mandatory']==3580.917)
z=next(v for v in rows(d/'machines.jsonl')if v['tick']==104400)
check(sum(m['name']=='lab'and m['status']=='missing_science_packs'for m in z['machines'])==7)
if 'acquisition-paid.json' in manifest:
    a=load('acquisition-paid.json');d=Path(a['code'])
    check(sha(d/'plan.jsonl')==a['sha'])
    rec={z['step']:z for z in rows(d/'route.jsonl')if z['event']=='done'}
    if a['matchedInventory']:
        check(len(a['transactions'])==14 and rec[a['lastPaid']]['inventory']==a['feed'])
        check(all(rec[i]['moved']==n for i,t,op,k,n,delta in a['transactions']))
    print(a['code'],'orders completed',a['lastPaid']+1)
if 'physical-result.json' in manifest:
    z=load('physical-result.json');n=z['lastComparableMinute'];v=z['trial'];d=Path(v['code'])
    check(sha(d/'plan.jsonl')==z['sha'])
    cmp=load('acquisition-paid.json')
    check(rows(d/'plan.jsonl')[:781]==rows(Path(cmp['code'])/'plan.jsonl'))
    rr={e['step']:e for e in rows(d/'route.jsonl')if e['event']=='done'}
    check(rr[780]['raw_tick']==42895)
    end=next(u for u in rows(d/'supply.jsonl')if u['tick']==n*3600)
    check(v['samples'][str(n)]==end)
    print(v['code'],'minute',n,'iron',end['iron'],'copper',end['copper'])
if 'revision-proof.json' in manifest:
    x=load('revision-proof.json');v=x['trial'];d=Path(v['code'])
    check(sha(d/'plan.jsonl')==x['sha'])
    check(rows(d/'plan.jsonl')[:781]==rows(Path(load('acquisition-paid.json')['code'])/'plan.jsonl'))
    rec={a['step']:a for a in rows(d/'route.jsonl')if a['event']=='done'}
    check(rec[780]['raw_tick']==42895)
    k=x['lastComparableMinute']
    sample=next(u for u in rows(d/'supply.jsonl')if u['tick']==3600*k)
    check(v['samples'][str(k)]==sample)
    check((k,len(rec),rec[993]['raw_tick'],rec[993]['queue'])==(14,994,49605,0))
    check(rec[993]['inventory']==v['stock'] and rec[993]['inventory']['iron-plate']==39)
    check(sample['steel'] and sample['research']=='logistics' and abs(sample['progress']-0.122888889)<1e-8)
    check([sample[t]for t in ('iron','copper','gears','red','circuits','mining')]==[3336,896,573,88,185,17])
    m=next(u for u in rows(d/'machines.jsonl')if u['tick']==50400)['machines']
    line=[z for z in m if z['name']=='stone-furnace' and z['x']==40 and -78<=z['y']<=-56]
    check(len(line)==12 and all(z['status']!='no_fuel'for z in line))
    check(sum(b['count']for z in line for b in z.get('output')or []if b['name']=='iron-plate')==352)
    check(sum(z['status']=='working' and z['name']=='lab'for z in m)==3)
    print(v['code'],'minute',k,'iron',sample['iron'],'copper',sample['copper'])
if 'jobs-50399.json' in manifest:
    from service_cost import audit
    for name in [k for k in manifest if k.startswith('jobs-') and k.endswith('.json')]:
        for key,e in load(name).items():
            check(audit(root/key,load('recipes.json'),e['endInclusive'])==e)
    for key,record in load('rowfeed-score.json').items():
        s=next(z for z in rows(Path(key)/'supply.jsonl')if z['tick']==50400)
        prefix=rows(Path(key)/'plan.jsonl')[:s['step']]
        q=[a['request']['technology']for a in prefix if a['action']=='research']
        check(q[:4]==['automation','electric-mining-drill','steel-processing','logistics'])
        credit=100+(250+300*s['progress'] if s['steel'] else 250*s['progress'])
        check(round(credit,4)==record['samples']['50400']['mandatory'])
if 'extension-proof.json' in manifest:
    proof=load('extension-proof.json')
    t=proof['data']
    d=Path(t['id'])
    check(sha(d/'decision.txt')==t['decision'] and sha(d/'plan.jsonl')==t['sha'])
    p=rows(d/'plan.jsonl')
    check(p[:994]==rows(Path('checkpoint-o8ntfrar')/'plan.jsonl'))
    gate=load('roll-price.json')
    check(gate['sha']==t['sha'] and gate['summary']=='diagnostic only' and not gate['ruledOut'])
    check(len(gate['priceRowsChecked'])==34 and not gate['differentFromRoll'])
    check(all(z['action']!='launch-rocket'for z in p))
    rec={a['step']:a for a in rows(d/'route.jsonl')if a['event']=='done'}
    check(rec[993]['raw_tick']==49605 and rec[993]['queue']==0)
    check(max(rec)==proof['lastComplete'] and rec[max(rec)]['inventory']==proof['inventory'])
    for i,tick,op,k,n,delta,exact in proof['transfers']:
        check(rec[i]['moved']==n and rec[i]['raw_tick']==tick)
        check(rec[i]['inventory'].get(k,0)-rec[i-1]['inventory'].get(k,0)==delta)
        check(exact==((p[i]['request']['count']=='all' or n==p[i]['request']['count'])and delta==(n if op=='extract'else -n)))
    for a in rows(d/'supply.jsonl'):
        if str(a['tick'])in t['samples']:
            check(all(t['samples'][str(a['tick'])][k]==v for k,v in a.items()))
    check(len(p)==len(rec)==1598 and rec[1597]['raw_tick']==77199)
    check(len(proof['transfers'])==390 and not proof['check'])
    check(proof['inventory']==load('roll-price.json')['conditionalClosing'])
    check(load('actual-budget.json')['minimumTicks']==gate['minimumTicks'])
    check(load('actual-budget.json')['verifiedVersion'])
    check(all(rec[i]['moved']==90 for i in (1082,1083)))
    check([rec[i]['raw_tick']for i in (1082,1083)]==[54643,54645])
    gates={a['tick']:a for a in rows(d/'gates.jsonl')}
    check(all(gates[k]['greenTech']and gates[k]['redUsed']==190 and t['samples'][str(k)]['research']=='-' for k in (72000,75600)))
    check(all(t['samples'][str(k)]['mandatory']==625 for k in (72000,75600)))
    check((gates[86400]['green'],gates[86400]['greenUsed'])==(36,30))
    check(t['samples']['57600']['research']=='gun-turret' and t['samples']['68400']['research']=='logistic-science-pack')
    check(round(1025+1500*gates[86400]['engineFraction'],4)==1451.0833)
    ref=next(z for z in rows(Path('checkpoint-jjfy1gkn')/'gates.jsonl')if z['tick']==86400)
    check(round(1025+1500*ref['engineFraction'],4)==1326.1167)
    for frame in rows(d/'machines.jsonl'):
        if 50400<=frame['tick']<=86400:
            check(not any(a['status']=='no_fuel'and a['name']=='boiler'for a in frame['machines']))
        if frame['tick']in (75600,79200,86400):
            furnaces=[z for z in frame['machines']if z['name']=='stone-furnace']
            check(len(furnaces)==78)
            check(sum(any(m['name']=='iron-plate'for m in z.get('output')or [])for z in furnaces)==59)
        if frame['tick']==86400:
            check(sum(z['status']=='no_fuel'for z in furnaces)==49)
    check(t['samples']['79200']['iron']==6859 and 6859+59*((115200-77199+191)//192)==18541)
    check(rec[1597]['iron']==6454 and 6454+59*((115200-77199+191)//192)==18136)
    f=next(a['machines']for a in rows(d/'machines.jsonl')if a['tick']==75600)
    line=[z for z in f if z['name']=='stone-furnace' and z['x']in range(50,61,2) and z['y'] in (-93,-88)]
    held=sum(b['count']for z in line for b in z.get('output')or []if b['name']=='iron-plate')
    check(len(line)==12 and held==125 and 12*((77199-54000+191)//192)-held==1327)
    def occupied(moves):
        tiles={}
        for row in moves:
            if row['action']!='build':continue
            a=row['request']['anchor'];c=row['observed']['actual_center']
            for x in range(a['x'],round(c['x']*2-a['x'])):
                for y in range(a['y'],round(c['y']*2-a['y'])):tiles[x,y]=row['step']
        return tiles
    a=occupied(p[994:]);b=occupied(rows('alternative/arm.jsonl'))
    check({a[k]for k in set(a)&set(b)}=={1236,1305,1308})
    print(t['id'],len(rec),'completed',len(p),'planned')
print(len(manifest),'file hashes matched. No rocket win.')

