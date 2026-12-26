"""Read-only Link20 supplement. Caller authenticates the native exit, file and Link19 prefix hashes.
Only the paid steam bank and its measured operation are considered here.
"""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,math

N=5692;TARGET=5950;CUT=322720;HOLD=328740;LATEST=383900;PROBE=390000
PLAN='f6a42b5abbdcd734f83699b208c125d9bfaa01b6a185f218fc34405657aefbb3'
NORMALIZED='371858fdc52fa38682f4133005ca9897194213d2f44cc92cef931500b31e637e'
S='steam-engine';A='burner-inserter';P='offshore-pump';K='boiler';T='transport-belt';W='small-electric-pole'
B='splitter';F='stone-furnace';Q='pipe';H='iron-chest';I='iron-plate';E='electronic-circuit'
COAL='coal';CA='copper-cable';C='copper-plate'
OPEN={H:3,'underground-belt':20,A:10,'inserter':4,Q:10,'burner-mining-drill':24,'electric-mining-drill':3,F:3,
      COAL:1042,'stone':100,'iron-ore':28,'raw-fish':5,C:178,CA:1,'gun-turret':2}
END={H:3,'underground-belt':20,'inserter':4,'burner-mining-drill':24,'electric-mining-drill':3,COAL:1042,
     'stone':15,'iron-ore':28,'raw-fish':5,C:172,CA:1,'gun-turret':2,T:1,'wood':92,W:1}
AMMO=Counter({'firearm-magazine':2})
DRAW={(37,-31):(3779,E,5),(28,-40):(1334,T,46),(45,-59):(4224,Q,293),(38,-65):(3622,I,1079)}
INSTALL={S:40,K:20,W:11,A:20,Q:20,B:1,T:42,P:1}
# Net funding by queue admission, including hand-made gear, furnace and cable inputs.
BATCH={5715:({I:5,E:5,T:4},{B:1}),5716:({I:4,Q:3},{P:1}),5717:({F:3,'stone':85,Q:80},{K:20}),
       5718:({I:30},{A:10}),5719:({I:416,Q:80},{S:16}),5732:({I:624,Q:120},{S:24}),
       5777:({'wood':6,C:6,CA:1},{W:12,CA:1})}
COLS=tuple(range(-48,10,3))
ENGINE19=[(2493,-19.5,40.5),(2492,-19.5,45.5),(2489,-16.5,40.5),(2488,-16.5,45.5)]
ENGINE19.extend((u,x+.5,y) for x,up,lo in zip(range(-11,11,3),range(2496,2518,3),(1352,1350,1348,1346,1344,425,422,332))
                 for u,y in ((up,41.5),(lo,48.5)))
BOILER19=[(2490,-19.5,49),(2486,-16.5,49)]+[(u,x+.5,52)for x,u in zip(range(-11,11,3),(1351,1349,1347,1345,1343,423,421,331))]
OLD={**{u:(S,x,y,0)for u,x,y in ENGINE19},**{u:(K,x,y,0)for u,x,y in BOILER19},330:(P,12.5,52.5,4)}
BELTS={(-44,51):1905,(-42,51):1907,(-14,54):1869,(9,54):1840}
def need(test,why):
    if not test:raise ValueError(str(why))
def rows(f):
    with f.open('rb')as stream:
        for line in stream:
            need(line.endswith(b'\n'),'truncated '+f.name)
            yield json.loads(line)
def xy(e):return e['x'],e['y']
def tile(e):return tuple(map(math.floor,xy(e)))
def ident(e):return (e['name'],*xy(e),e['dir'])
def index(records):
    records=list(records)
    result={a['unit']:a for a in records}
    need(len(records)==len(result)and all(type(k)is int and k>0 for k in result),'ambiguous site')
    return result
def proven(q,done,z):
    need(len(q)==len(done)==z['completed']==TARGET and z['step']==TARGET-1 and z['state']=='complete'and z['seed']==4226423258
       and z['plan']==PLAN and z['inert']and z['noCheat']and z['character']and z['player']==z['speed']==1 and
       not any(z[k]for k in ('walking','mining','queue','cursor')),'terminal')
    need(sha256(json.dumps(q,sort_keys=True,separators=(',',':')).encode()).hexdigest()==NORMALIZED,'changed orders')
    ticks=[a['raw_tick']for a in done]
    need(ticks[N-1]==CUT and ticks[N]>HOLD and ticks[-1]==z['lastOrder']<=LATEST and
         z['tick']==60*((ticks[-1]+6059)//60)<PROBE and math.dist(xy(z['position']),(8.5,70.5))<.25,'clock or closure')
    for i in range(N,TARGET):
        a=q[i];r=done[i]
        need(i==r['step']==r['source_step']==a['step']and r['event']=='done'and r['action']==a['action']
             and a['accepted']is True and ticks[i]>ticks[i-1],('step',i))
        if a.get('wait_crafts'):need(r['queue']==0,('queue',i))
        if a['action']=='move':need(math.dist(xy(r['position']),xy(a['request']))<.25,('stand',i))
    return ticks
def receipts(q,done,o,ticks,z):
    chunks=defaultdict(list);mined=defaultdict(list);installed={};sites={};seen=set(OLD)
    for f,store in (('paid12.jsonl',chunks),('mined16.jsonl',mined)):
        for e in rows(o/f):
            if e['step']>=N:store[e['step']].append(e)
    bag=Counter(OPEN);pending=Counter();draw=Counter();yielded=Counter();debit=Counter()
    need(Counter(done[N-1]['inventory'])==bag+AMMO,'old inventory')
    seq=N
    for order in rows(o/'orders12.jsonl'):
        i=order['step']
        if i<N:
            if 'entity'in order:seen.add(order['entity']['unit'])
            continue
        need(i==seq<TARGET and order['tick']==ticks[i],('receipt',i));seq+=1
        a=q[i];r=a['request'];op=a['action'];now=done[i];pre=done[i-1]
        if op=='extract':
            pt=xy(r['entity']);u,k,n=DRAW[pt];cnt=r['count']
            need(r['item']==k and now['moved']==cnt and not pending,('transfer',i))
            got=0;t=ticks[i-1]
            for v in chunks.pop(i,[]):
                need(v['taking']is True and v['unit']==u and v['name']==H and tile(v)==pt and v['item']==k and
                  v['removed']==v['added']==v['src0']-v['src1']==v['dst1']-v['dst0']>0 and t<v['tick']<=ticks[i],('transfer unit',i))
                t=v['tick'];got+=v['added']
            draw[k]+=got;bag[k]+=got
            need(t==ticks[i] and got==cnt and draw[k]<=n,('transfer sum',i))
        elif op=='mine':
            need(not pending and not pre['queue'],'mine during queue')
            e=a['observed']['entity'];pt=xy(e['center']);k=e['name'];pair=mined.pop(i,[])
            need(len(pair)==2,('mining',i));b,c=pair
            need(not b['after']and c['after']and b['present']and not c['present']and b['name']==c['name']==k and
                 xy(b)==pt==xy(b['center'])==xy(c['center'])and ticks[i-1]<b['tick']<c['tick']==ticks[i]
                 and Counter(b['inventory'])==+bag and math.dist(xy(b['position']),pt)<3,('mining site',i))
            if k==T:
                extra=c['inventory'].get(COAL,0)-bag[COAL]
                need(b['force']=='player'and b['unit']==1906 and 0<=extra<=8 and pt==(-42.5,51.5),'belt source')
                delta={COAL:extra,T:1}
            else:
                need(b['force']=='neutral','natural obstacle')
                delta={'wood':{'tree-04':4,'dead-grey-trunk':2}[k]}
            yielded.update(delta);bag.update(delta);need(Counter(c['inventory'])==+bag,('mine yield',i))
        elif op=='craft':
            cost,product=BATCH[i];need(now['queue']>0 and product[r['item']]==r['count']*(2 if r['item']==W else 1),('craft',i))
            bag.subtract(cost);pending.update(product);need(min(bag.values())>=0,('debt',i))
            need(Counter(now['inventory'])==+bag+AMMO,('craft funding',i))
        elif op=='build':
            v=order['entity'];u=v['unit'];k=r['name'];pt=xy(r['anchor'])
            need(not pending and pre['queue']==now['queue']==0 and u>0 and u not in seen and pt not in sites and
                 ident(v)==(k,*xy(a['observed']['actual_center']),r['direction'])and bag[k]>0,('placement',i))
            installed[u]=ident(v);sites[pt]=u;seen.add(u);bag[k]-=1;debit[k]+=1
        else:
            need(op=='move','unpriced action')
            if a.get('wait_crafts'):bag.update(pending);pending.clear()
        if not pending:need(not now['queue']and Counter(now['inventory'])==+bag+AMMO,('inventory',i))
    need(seq==TARGET and not chunks and not mined and not pending and debit==INSTALL and draw=={k:n for u,k,n in DRAW.values()}
         and yielded[T]==1 and yielded['wood']==98,'coverage')
    need(+bag==Counter(END)+Counter({COAL:yielded[COAL]})==Counter(z['inventory']),'end balance')
    for k,n in ((P,2),(S,60),(K,30),(W,382)):need(z['production'][k]==n,('hand production',k))
    return installed,sites,dict(draw=dict(draw),salvage=dict(yielded),paid=dict(debit),remaining=dict(+bag),handSteps=sorted(BATCH))
def check_arm(e):
    x,y=tile(e)
    need(e['dir']==0 and y==55 and x in COLS and tile(e['pickup'])==(x,54) and tile(e['drop'])==(x,56) and
         e['held']in ('-',COAL),('fuel endpoints',x,y))
def close_sites(z,installed,sites):
    all_units={**OLD,**installed}
    panel=index(e for e in z['items']if e['name']in (P,K,S,W))
    arms=index(e for e in z['mall']['items']if e['name']in (A,Q))
    belts=index(e for e in z['line']['items']if e['name']==T)
    need({u:ident(v)for u,v in panel.items()if v['name']!=W}=={u:v for u,v in all_units.items()if v[0]in(P,K,S)},'terminal plant')
    need(1906 not in belts,'old belt still present')
    for u,v in installed.items():
        k=v[0]
        if k==B:continue  # full splitter identity is sampled separately
        bank=panel if k in (W,S,P,K)else arms if k in (Q,A)else belts
        need(u in bank and ident(bank[u])==v,('terminal site',u,v))
        if k==W:need(bank[u].get('network')==1,('disconnected pole',u))
        if k==A:check_arm(bank[u])
    for x in COLS:
        for k,dx,y,center,d in [(A,0,55,55.5,0),(K,-1,56,57,8),(S,-1,58,60.5,0),(Q,0,63,63.5,0),(S,-1,64,66.5,0)]:
            need(installed[sites[x+dx,y]]==(k,x+.5,center,d),('column',x,k))
    need(installed[sites[11,56]]==(P,11.5,56.5,4)and installed[sites[-43,51]]==(B,-42.5,52,4),'shore or split')
    return {u:v for u,v in all_units.items()if v[0]not in (W,T)}
def coal(row):
    n=0
    for cell in list(row['one'])+list(row['two']):
        need(cell['name']==COAL and cell['quality']=='normal'and 0<cell['count']<=8,'mixed fuel')
        n+=cell['count']
    return n
def observe(frames,mall,z,expected,sites):
    start=z['lastOrder'];end=z['tick']
    monitors={**BELTS,**{t:sites[t]for t in ((-42,52),(-48,54),(-15,54))}}
    engines={u:dict(x=v[1],y=v[2],new=u not in OLD,working=0,productive=0,lastStatus=None)for u,v in expected.items()if v[0]==S}
    need(len(engines)==60,'engine count')
    new_b={u for u,v in expected.items()if u not in OLD and v[0]==K}
    new_p={u for u,v in expected.items()if u not in OLD and v[0]==Q}
    wet={'water','deepwater','water-green','deepwater-green','water-shallow','water-mud'}
    prior=start-start%60;post=0;streak=0;peak=0;on=0;last=0;meter=None
    water=Counter();fed=Counter();boiling=Counter();steaming=Counter();coal_at=Counter()
    pump=0;ready=0;power=[];first=None;prev=None;shore=None;inactive=[]
    keys=('waterMade','waterUsed','steamMade','steamUsed')
    mall=(f for f in mall if f['tick']>start)
    for row in frames:
        t=row['tick'];post+=1
        need(t==prior+60<=end and row['completed']==TARGET,('sample clock',t));prior=t
        normal=next(mall,None)
        need(normal and normal['tick']==t,('missing independent engine sample',t))
        base=index(normal['engines'])
        need(set(base)==set(engines),'independent list')
        current=index(row['units'])
        need({u:ident(v)for u,v in current.items()}==expected,('replaced plant',t))
        tiles={xy(a):a['name']for a in row['shore']}
        need(len(row['shore'])==9 and set(tiles)=={(x,y)for x in (11,12,13)for y in (55,56,57)}
             and (shore is None or tiles==shore) and tiles[11,56]not in wet and
             all(tiles[x,y]in wet for x in (12,13)for y in (55,56,57)),'wrong eastern shoreline')
        shore=tiles
        now={k:row[k]for k in keys}
        need(all(math.isfinite(n) and n>=0 and (prev is None or prev[k]<=n) for k,n in now.items()),'fluid counters')
        if first is None:first=now
        prev=now
        seen=set()
        for belt in row['belts']:
            pt=tile(belt)
            need(pt in monitors and pt not in seen and monitors[pt]==belt['unit']and belt['name']==T and
                 belt['dir']==(8 if pt==(-42,52)else 4),'changed feed')
            seen.add(pt)
            if coal(belt):coal_at[pt]+=1
        need(seen==set(monitors),'missing belt')
        active=[];watt=0;wet_count=0;hot=0
        for u,e in current.items():
            k=e['name']
            if k==A:check_arm(e)
            if k==K and u in new_b:
                if e.get('water',0)>0:water[u]+=1;wet_count+=1
                if e.get('coal',0)>0 or e['working']:fed[u]+=1
                if e['working']:boiling[u]+=1
            if k==Q and u in new_p and e.get('steam',0)>0:steaming[u]+=1;hot+=1
            if k==P and u not in OLD and (e.get('water',0)>0 or e['working']):pump+=1
            if k!=S:continue
            v=base[u]
            need(ident(v)==expected[u]and e['working']==v['working']and e['network']==v['network'] and
                math.isclose(e.get('steam',0),v.get('amount',0),abs_tol=1e-6)and (not v.get('amount')or v['fluid']=='steam'),('engine mismatch',u,t))
            engines[u]['lastStatus']=e['status'];engines[u]['working']+=int(e['working'])
            if meter is None:meter='joules'in e
            need(('joules'in e)==meter,'partial energy telemetry')
            if meter:
                need(math.isfinite(e['joules']) and e['joules']>=0,'invalid energy')
                watt+=e['joules']*60
            if e['working']and e['network']==1 and e.get('steam',0)>0 and (not meter or e['joules']>0):
                active.append(u);engines[u]['productive']+=1
        if meter:power.append(watt/1e6)
        last=len(active);peak=max(peak,last);inactive=sorted(set(engines)-set(active))
        if last==60:on+=1
        if wet_count==20 and hot==20 and last==60:streak+=1;ready+=1
        else:streak=0
    need(post>=100 and prior==end and next(mall,None)is None,'missing passive measurements')
    need(z['mall']['tick']==end and index(z['mall']['engines'])==base,'different close')
    diagnostics=[]
    def expect(ok,label):
        if not ok:diagnostics.append(label)
    expect(streak>=31,f'{streak} consecutive closing samples with all 60 on grid and working, all 20 water and steam connections live. Need at least 31.')
    expect(pump>0,'New offshore pump never observed working or holding water.')
    for label,hits,keys2 in [('water',water,new_b),('coal',fed,new_b),('steam',steaming,new_p)]:
        missing=sorted(keys2-set(hits))
        expect(not missing,f'No {label} observed at {missing}.')
    missing=[pt for pt in monitors if not coal_at[pt]]
    expect(not missing,f'No coal observed on belt(s) {missing}.')
    report={k:prev[k]-first[k]for k in keys}
    report.update(pumpSamples=pump,wetBoilers=len(water),fuelledBoilers=len(fed),workingBoilers=len(boiling),steamLinks=len(steaming),
                coalBelts=[dict(x=x,y=y,positive=coal_at[x,y])for x,y in monitors],
                shore=[dict(x=x,y=y,name=v)for (x,y),v in sorted(shore.items())])
    stats=dict(installed=60,original=20,added=40,peak=peak,closing=last,allWorkingSamples=on,sustainedSamples=streak,
        fullyServedSamples=ready,closingInactive=inactive,directEnergy=meter,measuredMeanMW=sum(power)/post if meter else None,
        basis='Native generator status, steam and network, corroborated by the second engine stream'+
              (' and positive last-tick meter'if meter else ''),nominalMW=54,atPeakProven=False,perUnit=engines)
    messages={}
    if not diagnostics:
        messages['s20.08']=f'Paid for 40 additional engines and kept the original 20. All 60 ran on grid 1 with steam at the last {streak} one-second samples. All 20 new boiler columns had water and steam. Peak output is untested.'
    return dict(newChecks=list(messages),messages=messages,diagnostics=diagnostics,post=post,engines=stats,flow=report)
def verify(q,done,o,z):
    o=Path(o);ticks=proven(q,done,z)
    installed,sites,payments=receipts(q,done,o,ticks,z)
    expected=close_sites(z,installed,sites)
    result=observe(rows(o/'steam20.jsonl'),rows(o/'mall16.jsonl'),z,expected,sites)
    result['receipts']=payments
    return result
