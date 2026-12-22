"""Reconcile the last twelve-second rocket component windows to complete bins and final saves."""
from pathlib import Path
from collections import Counter,defaultdict
import json,csv,sys
from math import ceil
H=Path(__file__).resolve().parent
O=H.parents[1]/'outputs'
D=H.parents[2]/'from/work/record-flow'
goods=dict(fuel='rocket-fuel',structure='low-density-structure',processor='processing-unit',
           parts='rocket-part',silo='rocket-silo',prod3='productivity-module-3')
feeds=('fuel','structure','processor')
index={('produced',v):k for k,v in goods.items()}|{('consumed',goods[k]):k+'_spent' for k in feeds}
def capture():
    summaries={};samples=defaultdict(Counter)
    with (D/'partial.csv').open()as f:
        for r in csv.DictReader(f):
            name=index.get((r['flow'],r['item']))
            if not name:continue
            summaries.setdefault(r['player'],{})[name]=[int(r['total']),int(r['partial_count'])]
    with (D/'last-hour.csv').open()as f:
        for r in csv.DictReader(f):
            k=index.get((r['flow'],r['item']))
            if not k:continue
            t=int(r['end_sec']);v=int(r['count'])
            assert t-int(r['start_sec'])==12 and k not in samples[r['player'],t]
            samples[r['player'],t][k]=v
    totals=Counter()
    for (p,t),values in samples.items():
        for k,v in values.items():totals[p,ceil(t/120)*120,k]+=v
    # Check all regular bins, including earlier bins for which the short history has no samples.
    with (D/'items.csv').open()as f:
        for r in csv.DictReader(f):
            k=index.get((r['flow'],r['item']))
            if k:assert totals[r['player'],int(r['end_min'])*60,k]==int(r['count'])
    with (O/'Rocket inputs.csv').open('w',newline='')as f:
        fields=['player','game_seconds',*index.values()]
        w=csv.DictWriter(f,fields);w.writeheader()
        cumulative=defaultdict(Counter)
        for (p,t),v in sorted(samples.items()):
            cumulative[p].update(v)
            if t>=(4452 if p=='JeHor'else 5112):
                w.writerow(dict(player=p,game_seconds=t,**{k:cumulative[p][k]for k in index.values()}))
    (H/'finish_inputs.json').write_text(json.dumps(summaries,indent=1)+'\n')
def history():
    data=defaultdict(dict)
    with (O/'Rocket inputs.csv').open()as f:
        for r in csv.DictReader(f):
            d=data[r['player']];s=int(r['game_seconds'])
            if d:assert s==max(d)+12
            d[s]=Counter({k:int(r[k])for k in index.values()})
    return data
def balance(row):
    return tuple(row[key]-row[key+'_spent']for key in feeds)
def check():
    summaries=json.loads((H/'finish_inputs.json').read_text())
    for p,d in history().items():
        first=next(t for t in d if d[t]['fuel_spent']>0); base=first-12
        threshold=720
        begin=d[base]
        assert begin['parts']==0 and begin['prod3']==4
        for key in feeds:
            assert all(v[key+'_spent']-begin[key+'_spent']==v['fuel_spent'] for t,v in d.items() if t>=base)
        assert all(d[max(d)][k]<=n[0] and d[int(max(d)//120*120)][k]==n[0]-n[1]
                   for k,n in summaries[p].items())
        # All end-of-window counters happen to be final for the *consumed* inputs.
        # Outputs can still be made after the final full sample.
        assert all(d[max(d)][k+'_spent']==summaries[p][k+'_spent'][0] for k in feeds)
        first100=next(t for t in d if d[t]['parts']>=100)
        def budget(t):
            return tuple(d[t][k]-begin[k+'_spent'] for k in feeds)
        funded=next(t for t in d if t>=base and min(budget(t))>=threshold)
        print(p,base,balance(begin),'crossing bin end',funded,'100 parts bin end',first100)
        if p=='JeHor':
            assert base==6048 and balance(begin)==(888,932,971) and funded==6048
            assert first100==6132 and d[first100]['parts']==106 and d[first100]['fuel_spent']==760
        else:
            assert base==6888 and balance(begin)==(752,591,725)
            assert budget(7044)==(880,704,748) and budget(7056)==(892,724,748) and funded==7056
            assert first100==7080 and d[first100]['parts']==100 and d[first100]['fuel_spent']==720
            assert max(v['structure']-begin['structure_spent'] for t,v in d.items() if t<=7044)==704
            assert d[7044]['parts']==95 and (704//10)*14//10==98
            assert balance(d[7080])==(188,5,28)
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    check()
