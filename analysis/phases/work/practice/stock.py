"""Reconstruct the first 101 lab opportunity from completed actions and observed counts."""
from evidence import load,lines,receipt_pairs,stamp,slot_rows
from pathlib import Path
import sys,json
from bisect import bisect_left
from collections import Counter

def capture(run):
    if run.name!='2026-12-21_21-00-34_PST-6dbbc8ef':raise ValueError('wrong run')
    jobs,_=receipt_pairs(lines(run/'jobs.jsonl'))
    tel=lines(run/'telemetry.jsonl')
    order=next(j for j in jobs if j['action']=='craft' and j['payload']==dict(item='automation-science-pack',count=25) and j['results'][0].get('queued')==25)
    before=[j for j in jobs if j['at']<order['at']]
    c=Counter()
    copper=[]
    for j in before:
        if j['action'] not in ('extract','insert'):continue
        for z in slot_rows(j):
            if not z['ok']:continue
            item=z['request']['item']
            c[j['action']+'_'+item]+=z['amount']
            if j['action']=='extract' and item=='copper-plate':
                copper.append([j['at'],z['amount']])
    t=[s['observed_at'] for s in tel]
    k=bisect_left(t,order['at'])
    fields=('iron-plate','copper-plate','iron-gear-wheel')
    def point(s):
        return dict(tick=s['game_ticks'],utc=s['observed_at'],used={i:s['consumption'].get(i,0) for i in fields},made={i:s['production'].get(i,0) for i in fields})
    batch=[point(s) for s in tel[k-1:k+4]]
    labs=[]
    for j in jobs:
        if j['action']!='insert' or j['payload'].get('item')!='automation-science-pack':continue
        for row in slot_rows(j):
            if row['ok'] and row['result'].get('entity')=='lab':
                idx=bisect_left(t,j['at'])
                if idx<len(tel) and tel[idx]['game_ticks']<=41000:labs.append([tel[idx]['game_ticks'],row['amount']])
    return dict(attempt=run.name,job=order['job_id'],order_utc=order['at'],transfers=dict(c),copper=copper,batch=batch,labs=labs)
def check(d):
    earlier,after,*tail=d['batch']
    stock=d['transfers']
    assert earlier['utc']<d['order_utc']<=after['utc']
    copper=sum(q for t,q in d['copper'])-earlier['used']['copper-plate']
    assert copper==49 and not stock.get('insert_copper-plate')
    assert earlier['used']['copper-plate']==after['used']['copper-plate']
    gears=[s['made']['iron-gear-wheel']-s['used']['iron-gear-wheel'] for s in d['batch']]
    red=sum(q for tick,q in d['labs'] if tick<=38021)
    assert red==31 and gears==[31,34,36,39,41]
    return dict(estimated_copper=copper,net_gears=gears,confirmed_red_delivered_before_order_target=red,scope='Aggregate reconstruction. Missing a direct inventory snapshot. The alternate sequence was not run.')
if __name__=='__main__':
    p=Path(__file__).with_name('stock101.json')
    if len(sys.argv)>1:
        d=capture(Path(sys.argv[1]))
        d['derived']=check(d)
        p.write_text(json.dumps(d,indent=2))
    else:d=load(p)
    assert check(d)==d['derived']
    print(d['derived'])
