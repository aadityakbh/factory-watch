"""Offline Link18 grenade-branch reader. Caller authenticates native close, prefix and files.
No staging or publication. Only checks evidenced at the specified paid sites are emitted.
"""
from bisect import bisect_left
from collections import Counter,defaultdict
from pathlib import Path
from hashlib import sha256
import json,math
N=5604;HOLD=319560;LAST=313521
PLAN='7e72778b90fbd5268339ba6ccf348b82d02573e3ed9df6d4db9ddc791fb8d35f'
NORMALIZED='35df246dfdb7a2a42e2ab22393e54774b99229b4462bf7703ded14e759106dd6'
CLOSE={'iron-chest': 3, 'underground-belt': 20, 'burner-inserter': 10, 'inserter': 4, 'pipe': 10, 'burner-mining-drill': 24, 'electric-mining-drill': 3, 'stone-furnace': 3, 'coal': 1042, 'stone': 100, 'iron-ore': 28, 'raw-fish': 5, 'copper-plate': 178, 'copper-cable': 1, 'gun-turret': 2}
AM='assembling-machine-1';H='iron-chest';R='inserter';B='transport-belt';GR='grenade';FE='iron-plate';P='small-electric-pole'
BANK=(-25,-22,-31,-28,-37,-34)
STUB=[(-13,y)for y in range(17,10,-1)]+[(x,10)for x in (-13,-14,-15)]
SOURCES={(46,-14):1827,(37,-31):3779,(28,-40):1334,(38,-65):3622}
def need(value,msg):
    if not value:raise ValueError(str(msg))
def rows(f):
    with f.open('rb')as stream:
        for line in stream:
            need(line.endswith(b'\n'),'truncation '+f.name)
            yield json.loads(line)
def xy(e):return e['x'],e['y']
def tile(e):return tuple(map(math.floor,xy(e)))
def ident(e):return (e['unit'],e['name'],*xy(e),e['dir'])
def stock(a):
    c=Counter()
    for x in a:
        need(x['quality']=='normal'and type(x['count'])is int and x['count']>0,'stock')
        c[x['name']]+=x['count']
    return c
def active(e):return e.get('network')==1 and e.get('energy',0)>0
def proven(q,done,z):
    need(len(q)==len(done)==z['completed']==5692 and z['state']=='complete'and z['seed']==4226423258
         and z['plan']==PLAN and z['inert'] and z['noCheat'] and z['character'] and z['player']==z['speed']==1
         and not any(z[k]for k in ('walking','mining','queue','cursor')),'terminal')
    need(sha256(json.dumps(q,sort_keys=True,separators=(',',':')).encode()).hexdigest()==NORMALIZED,'changed orders')
    ticks=[a['raw_tick'] for a in done]
    need(ticks[N-1]==LAST and ticks[N]>HOLD and ticks[-1]==z['lastOrder']<=343900 and z['tick']-ticks[-1]>=6000 and z['tick']<350000,'handoff')
    for i in range(N,len(q)):
        a=q[i];r=done[i]
        need(i==r['step']==r['source_step']==a['step'] and r['event']=='done'and r['action']==a['action']
             and a['accepted']is True and ticks[i]>ticks[i-1],('step',i))
        if a.get('wait_crafts'):need(r['queue']==0,('queue',i))
    return ticks
def receipts(q,done,o,ticks,z):
    placed={};units={};sites={};recipes={};deposit=defaultdict(list);chunks=defaultdict(list)
    for e in rows(o/'paid12.jsonl'):
        if e['step']>=N:chunks[e['step']].append(e)
    need(not any(e['step']>=N for e in rows(o/'mined16.jsonl')),'unexpected salvage')
    need(any(e['name']=='military-2' and e['kind']=='finished' and e['researched']and not e['byScript'] and e['tick']==304599
             for e in rows(o/'tech11.jsonl')),'technology')
    seq=N;seen=set()
    for order in rows(o/'orders12.jsonl'):
        i=order['step']
        if i<N:
            if 'entity'in order:seen.add(order['entity']['unit'])
            continue
        need(i==seq and order['tick']==ticks[i],('payment order',i))
        seq+=1
        cmd=q[i];r=cmd['request'];op=cmd['action'];pre=done[i-1];now=done[i]
        if op=='build':
            e=order['entity'];pt=tile(e);u=e['unit'];name=r['name']
            need(pt not in sites and u>0 and u not in seen and ident(e)[1:]==(name,*xy(cmd['observed']['actual_center']),r['direction'])
                 and pre['queue']==now['queue']==0 and pre['inventory'].get(name,0)-now['inventory'].get(name,0)==1,('build',i))
            placed[u]=ticks[i];sites[pt]=u;units[u]=e;seen.add(u)
        if op=='set-recipe':
            e=order['entity'];u=sites[xy(r)]
            need(ident(e)==ident(units[u]) and u not in recipes and e['recipe']==GR and e['cycles']==0,'recipe')
            recipes[u]=ticks[i]
        if op in ('insert','extract'):
            taking=op=='extract';pt=xy(r['entity']);k=r['item'];n=r['count']
            u=SOURCES[pt] if taking else sites[pt]
            need((now['inventory'].get(k,0)-pre['inventory'].get(k,0))==(n if taking else -n)and now['moved']==n,('bag',i))
            got=0;t=ticks[i-1]
            for e in chunks.pop(i):
                need(e['taking']is taking and e['unit']==u and e['name']==(H if taking else AM)and tile(e)==pt and e['item']==k
                     and e['removed']==e['added']==e['src0']-e['src1']==e['dst1']-e['dst0']>0 and t<e['tick']<=ticks[i],('payment',i))
                t=e['tick'];got+=e['added']
            need(t==ticks[i]and got==n,('payment sum',i))
            if not taking:
                need(recipes[u]<t and n==5 and k==FE,'charge')
                deposit[u].append(dict(tick=t,step=i,count=n))
    need(seq==len(q)and not chunks and len(placed)==43 and len(recipes)==len(deposit)==6,'coverage')
    need(all(len(v)==2 and v[0]['step']<5683<=v[1]['step'] for v in deposit.values()),'second charge')
    need(Counter(done[-1]['inventory'])==Counter(CLOSE)+Counter({'firearm-magazine':2}) and Counter(z['inventory'])==Counter(CLOSE),'closing inventory')
    return placed,units,sites,recipes,dict(deposit)
def series(o,ticks,z,placed,units,sites,recipes):
    arms={};live={};boxes={};belts=Counter();last=HOLD;post=0
    for f in rows(o/'proof19.jsonl'):
        t=f['tick']
        if t<=HOLD:continue
        need(t==last+60 and t<=z['tick']and f['completed']==bisect_left(ticks,t),('sensor',t))
        last=t;post+=int(t>ticks[-1]);seen=set()
        for e in f['units']:
            u=e['unit'];k=e['name'];pt=tile(e);x,y=pt
            if u not in units:
                need(pt not in sites,('replaced unit',pt))
                continue
            need(u not in seen and t>placed[u]and ident(e)==ident(units[u]),('drift',u))
            seen.add(u)
            if k==AM and t>recipes[u]:
                v=live.setdefault(u,dict(unit=u,x=x,y=y,cycles=0,powered=0,working=0,first=None,coalSeen=0,last=None))
                need(e['recipe']==GR and 0<=v['cycles']<=e['cycles']<=2,'cycles')
                c=stock(e['input']);need(not set(c)-{'coal',FE}and not set(stock(e['output']))-{GR},'products')
                v['coalSeen']+=int(c['coal']>0);v['powered']+=int(active(e));v['working']+=int(active(e)and e['working'])
                if e['cycles']and v['first']is None:v['first']=t
                v.update(cycles=e['cycles'],last=t)
            if k==R:
                need(e['dir']==8 and tile(e['pickup'])==(x,y+1)and tile(e['drop'])==(x,y-1),'arm ends')
                item='coal' if y==18 else GR
                need(e['held']in('-',item),'arm item')
                v=arms.setdefault(u,dict(unit=u,x=x,y=y,item=item,powered=0,carrying=0,last=None))
                v['powered']+=int(active(e));v['carrying']+=int(e['held']==item);v['last']=t
            if k==H:
                item='coal' if pt==(-16,17)else GR
                c=stock(e['stock']);need(not set(c)-{item},'mixed buffer')
                v=boxes.setdefault(u,dict(unit=u,x=x,y=y,item=item,stock=0,positive=0,first=None,last=None))
                need(v['stock']<=c[item],'unexplained chest drain')
                if c[item]>0 and not v['positive']:v['first']=t
                v['positive']+=int(c[item]>0);v.update(stock=c[item],last=t)
            if k==B:
                c=stock(e['one'])+stock(e['two']);need(not set(c)-{'coal'},'mixed stub')
                if c['coal']:belts[pt]+=1
    need(last==z['tick'] and post>=100,'short observation')
    return live,arms,boxes,belts,post
def decisions(sites,deposit,obs,end):
    live,arms,boxes,belts,post=obs
    def on(pt):return arms.get(sites[pt],{}).get('powered',0)>0
    messages={};charges=0;ran=0;produced=0;stored=0;afterCycle=0
    for x in BANK:
        u=sites[x,16];m=live.get(u);b=boxes.get(sites[x,13])
        charges+=int(len(deposit[u])==2)
        if m:
            produced+=m['cycles']
            if m['first'] is not None and m['first']<deposit[u][1]['tick']:afterCycle+=1
        if b:
            stored+=b['stock'];need(not b['stock'] or m and b['stock']<=m['cycles'],'unexplained grenades')
        if (m and b and m['last']==b['last']==end and m['cycles'] and m['powered'] and b['stock']
                and on((x,14))and on((x,18))):ran+=1
    if ran==6:
        messages['s20.04']=f'Six powered grenade assemblers completed {produced} cycles and delivered {stored} grenades to their six chests.'
    if charges==6:
        messages['s20.05']='Each of six machines received two separate hand transfers of five iron plates, 60 paid in total. The second pass followed setup, without waiting for empty inputs.'
    buf=boxes.get(sites[-16,17])
    if buf and buf['positive']>=2 and buf['stock']>0 and buf['last']==end and on((-16,18)):
        messages['s20.06']=f"The new buffer at (−16,17) held {buf['stock']} coal at close. It had coal at {buf['positive']} samples."
    if on((-13,18)) and all(belts[pt]>0 for pt in STUB)and belts[STUB[-1]]>=2:
        messages['s20.07']='Coal reached all ten belts of a separate dead-end feed reserved for plastic. No plastic production is claimed.'
    return dict(newChecks=list(messages),messages=messages,poweredDeliveries=ran,produced=produced,stored=stored,
                secondPaymentsAfterObservedCycle=afterCycle,iron=deposit,assemblers=live,arms=arms,boxes=boxes,
                separateFeed=[dict(x=x,y=y,positive=belts[x,y])for x,y in STUB],post=post)
def verify(q,done,o,z):
    o=Path(o);ticks=proven(q,done,z)
    placed,units,sites,recipes,deposit=receipts(q,done,o,ticks,z)
    return decisions(sites,deposit,series(o,ticks,z,placed,units,sites,recipes),z['tick'])
