"""Audit the distinction between the saved research-unit counter and reported items."""
from pathlib import Path
import csv,json,sys
H=Path(__file__).resolve().parent
B=H.parents[2]
D=B/'from/work/record-flow'
O=H.parents[1]/'outputs'
items=['science','automation-science-pack','logistic-science-pack','chemical-science-pack','production-science-pack','utility-science-pack']
cols=['science_produced','red_consumed','green_consumed','blue_consumed','purple_consumed','yellow_consumed']
def capture():
    # Validate the record windows against the second chat's decoded raw flow table.
    with (O/'record_windows.csv').open()as f:
        rows={(r['player'],int(r['end_seconds'])):[int(r[k]) for k in cols] for r in csv.DictReader(f)}
    with (D/'last-hour.csv').open()as f:
        for r in csv.DictReader(f):
            if r['item'] not in items or r['flow']!=('produced' if r['item']=='science' else 'consumed'):continue
            key=r['player'],int(r['end_sec']);i=items.index(r['item'])
            assert int(r['count'])==rows[key][i]
    with (D/'partial.csv').open()as f:
        final=[r for r in csv.DictReader(f) if r['item']in ('science','utility-science-pack')]
    with (O/'Research counters.csv').open('w',newline='') as out:
        w=csv.writer(out);w.writerow(['player','end_seconds',*cols])
        for k,v in sorted(rows.items()):w.writerow([*k,*v])
    tech=json.loads((B/'how-does-one-win-on-factorio/work/recipes/technology.json').read_text())
    (H/'research_counts.json').write_text(json.dumps(dict(end=final,rocket_silo=tech['rocket-silo']),indent=1)+'\n')
def check():
    summary=json.loads((H/'research_counts.json').read_text())
    tech=summary['rocket_silo']
    assert tech['count']==1000 and tech['packs']==dict.fromkeys(items[1:],1)
    final={(r['player'],r['flow'],r['item']):int(r['total']) for r in summary['end']}
    with (O/'Research counters.csv').open()as file:
        data=list(csv.DictReader(file))
    for p,start,total,rep,expected,zero in [
         ('JeHor',5580,6640,613,[990,584,638,596,609,613],29),
         ('Zaspar',6336,7400,660,[998,686,671,680,674,660],27)]:
        r=[v for v in data if v['player']==p]
        sub=[v for v in r if int(v['end_seconds'])>start]
        assert all(int(v['end_seconds'])==start+12*(i+1) for i,v in enumerate(sub))
        assert [sum(int(v[k])for v in sub)for k in cols]==expected
        assert int(sub[0]['science_produced'])==zero and int(sub[0]['yellow_consumed'])==0
        assert sum(int(v['yellow_consumed'])for v in r)==rep==final[p,'consumed','utility-science-pack']
        assert final[p,'produced','science']==total
        # Independent of the technology label, the recorded quantities are unequal.
        print(p,'research and consumption increments after',start,expected)
        if p=='JeHor':
            gap=[v for v in r if 4908<int(v['end_seconds'])<=5148]
            assert len(gap)==20 and all(int(v[k])==0 for v in gap for k in cols)
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    check()
