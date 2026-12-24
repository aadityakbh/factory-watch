"""Price engineer jobs from first common empty queue, preserving actual service delays.
Can run offline in the evidence folder using Python's standard library.
"""
from pathlib import Path
from collections import Counter
from math import ceil, dist
import json
def read(path):
    with path.open() as h:
        for line in h:
            if line.strip():yield json.loads(line)
def require(ok,why):
    if not ok:raise ValueError(why)
def direct(req):
    return req['action'] in ('insert','extract') and str(req.get('observed',{}).get('entity','')).startswith('assembling-machine-')
def expand(recipes,before,item,n):
    bag=Counter(before);debit=Counter();order=Counter()
    def make(key,qty):
        formula=recipes[key];order[key]+=qty
        for ingredient,rate in formula['inputs'].items():
            needed=rate*qty
            existing=min(needed,bag[ingredient]);debit[ingredient]+=existing;bag[ingredient]-=existing
            if needed>existing:
                make(ingredient,ceil((needed-existing)/recipes[ingredient]['count']))
    make(item,n)
    return +debit,order
def audit(folder,recipes,end,start=35329):
    p=list(read(folder/'plan.jsonl'))
    root=folder if (folder/'decision.txt').exists() else folder/'profile/script-output'
    rec={};resized={}
    for e in read(root/'route.jsonl'):
        if e['raw_tick']>end:continue
        if e['event']=='resize':resized[e['step']]=int(e['why'].split('->')[1])
        if e['event']=='done':rec[e['step']]=e
    require(rec[689]['raw_tick']==35329 and rec[689]['queue']==0,'opening or queue changed')
    tags={i:direct(a)for i,a in enumerate(p)}
    byStep=Counter();total=Counter();am=Counter();receipts=Counter();feed=Counter()
    top=Counter();expanded=Counter();uncertain=[];taking=[];ends=start;intervals=[];conflicts=[]
    for i,a in rec.items():
        if a['raw_tick']<=start:continue
        req=p[i]['request'];k=req.get('item')
        if a['action']=='craft':
            n=resized.get(i,req['count']);top[k]+=n
            try:
                paid,work=expand(recipes,rec[i-1]['inventory'],k,n)
                delta=Counter(rec[i-1]['inventory']);delta.subtract(a['inventory'])
                if +delta!=paid:raise ValueError(str((+delta,paid)))
                expanded.update(work)
                begin=max(ends,a['raw_tick'])
                ends=begin+sum(round(60*recipes[x]['time']+1)*u for x,u in work.items())
                intervals.append((begin,ends))
            except (KeyError,ValueError)as why:
                uncertain.append([i,str(why)])
        if (ends>a['raw_tick']) != (a['queue']>0):conflicts.append(i)
        if tags[i]:
            n=a['moved']
            delta=a['inventory'].get(k,0)-rec[i-1]['inventory'].get(k,0)
            if p[i]['action']=='insert':
                feed[k]+=n
            elif delta==n and (n==req['count'] or req['count']=='all'):
                receipts[k]+=n
                taking.append([i,k,n])
            else:uncertain.append(['pickup',i,k,delta,n,req['count']])
    last=None;prev=None;dt=rec[0]['raw_tick']-rec[0]['tick'];idx=0
    with (root/'decision.txt').open() as stream:
        for line in stream:
            row=line.split()
            t=int(row[0])+dt
            if t<=start:continue
            if t>end+1:break
            step=int(row[1]);point=(int(row[4])/256,int(row[5])/256)
            if prev is not None:
                pos,walking,assembly=prev
                if walking:
                    ds=dist(pos,point)
                    total['tiles']+=ds
                    if assembly:am['tiles']+=ds
            if t>end:break
            require(t==(start if last is None else last)+1,'clock gap')
            last=t;walking=row[3]!='-1';assembly=tags.get(step,False)
            while idx<len(intervals) and intervals[idx][1]<=t:idx+=1
            busy=idx<len(intervals) and intervals[idx][0]<=t
            for ticks in ([total,am] if assembly else [total]):
                ticks['all']+=1
                ticks[row[2].split(':')[0]]+=1
                if walking:ticks['walking']+=1
                if busy:ticks['modeledBusy']+=1
                if busy and walking:ticks['modeledConcurrent']+=1
            if walking:byStep[step]+=1
            prev=point,walking,assembly
    require(last==end,'window unavailable')
    def sec(counts):return sum(recipes[k]['time']*n for k,n in counts.items())
    return dict(startExclusive=start,endInclusive=end,lastStep=max(rec),lastQueueEntries=rec[max(rec)]['queue'],
                total=total,assemblerJobs=am,receipts=receipts,paid=feed,verifiedWithdrawals=taking,
                craftOrders=top,expanded=expanded,uncertain=uncertain,orderedSeconds=sec(top),
                queueMismatches=conflicts,modeledCommitment=sum(b-a for a,b in intervals),
                projectedRemaining=max(0,ends-end),
                expandedSeconds=sec(expanded) if not any(type(x[0])==int for x in uncertain)else None,
                longestWalk=[[i,n,p[i]['request']]for i,n in byStep.most_common(4)])
if __name__=='__main__':
    from next_selection import X,CONTROL,D,W,load,sys
    recipes=load(W/'recipes/recipes.json')
    ids=[CONTROL,*sys.argv[2:]];summary={}
    for tag in ids:
        a=audit(X/tag,recipes,int(sys.argv[1]))
        summary[tag]=a
        print(tag,a['total']['walking'],a['total']['tiles'],a['assemblerJobs'],a['orderedSeconds'],a['expandedSeconds'],a['uncertain'][:4],a['receipts'],a['longestWalk'][0])
    (D/('jobs-'+sys.argv[1]+'.json')).write_text(json.dumps(summary,indent=2)+'\n')
