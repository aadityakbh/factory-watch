"""Check phase claims using saved public counters and the installed recipe table."""
from collections import Counter
from pathlib import Path
import json,sys,csv
from math import ceil
H=Path(__file__).resolve().parent
ROOT=H.parents[1]
O=ROOT/'outputs'
FILES=('Five phases.csv','Lab stock.csv')
def read(name):
    with (O/name).open(newline='')as f:return list(csv.DictReader(f))
def recipe_subset():
    base=ROOT.parent/'how-does-one-win-on-factorio/work/recipes'
    rec=json.loads((base/'recipes.json').read_bytes())
    tech=json.loads((base/'technology.json').read_bytes())
    data={'recipe':{i:rec[i]for i in ['lab','iron-gear-wheel','electronic-circuit','transport-belt','copper-cable','assembling-machine-1','assembling-machine-2','electric-mining-drill','inserter','logistic-science-pack','automation-science-pack','steel-plate']},
      'tech':{i:tech[i] for i in ['automation-2','engine','fluid-handling','oil-gathering','oil-processing','plastics','advanced-circuit','sulfur-processing','chemical-science-pack']}}
    (H/'recipes.json').write_text(json.dumps(data,indent=1))
def check():
    s=json.loads((H/'recipes.json').read_bytes())
    rc=s['recipe'];tech=s['tech']
    def cost(item,n):
        if item not in rc:return Counter({item:n})
        r=rc[item];batches=ceil(n/r['count'])
        v=Counter(seconds=r['time']*batches)
        for k,m in r['inputs'].items():v+=cost(k,batches*m)
        return v
    assert cost('lab',32)==Counter({'iron-plate':1152,'copper-plate':480,'seconds':688})
    bill=Counter({k:v*8 for k,v in rc['lab']['inputs'].items()})
    assert bill==Counter({'iron-gear-wheel':80,'electronic-circuit':80,'transport-belt':32})
    assert all(rc[x]['time']==.5 for x in bill)
    bound=(1440*60-79490-32*120)//30
    ops=sum(ceil(c*4/rc[x]['count'])for x,c in bill.items())
    assert (bound,ops,ops-bound)==(102,704,602)
    assert tech['oil-processing']['trigger']['target']=='crude-oil'
    def total(names):
        return sum(tech[n]['count']for n in names),sum(tech[n]['count']*tech[n]['time'] for n in names)
    before=['automation-2','engine','fluid-handling','oil-gathering']
    after=['plastics','advanced-circuit','sulfur-processing','chemical-science-pack']
    for name in before+after:assert tech[name]['packs']=={'automation-science-pack':1,'logistic-science-pack':1}
    assert total(before)==(290,5850)and total(after)==(625,14250)
    phases,stock=map(read,FILES)
    assert len(phases)==10 and len(stock)==15
    for player in ('JeHor','Zaspar'):
        rows=[r for r in phases if r['player']==player]
        assert [int(r['phase'])for r in rows]==[1,2,3,4,5]
        assert [int(r['request_tick'])for r in rows]==sorted(int(r['request_tick'])for r in rows)
        assert int(rows[1]['interval_end_s'])==next(int(r['game_s'])for r in stock if r['player']==player and int(r['labs_made'])==35)
        assert int(rows[2]['interval_end_s'])<int(rows[2]['first_pack_used_start_s'])
        assert int(rows[4]['iron_made'])=={'JeHor':570020,'Zaspar':489425}[player]
    for r in stock:
        for x in ('gears','circuits'):assert int(r['net_'+x])==int(r[x+'_made'])-int(r[x+'_consumed'])
    assert next(int(r['green_used'])for r in stock if r['player']=='JeHor'and r['game_s']=='1560')==54
    a=json.loads((H/'sample_test105_cb2f7bf3_44.json').read_bytes())
    assert a['attempt'].endswith('cb2f7bf3')and a['matched']['labs']==35 and a['matched']['packs'][1]==41
    b=json.loads((H/'sample_test105_cb2f7bf3_46.json').read_bytes())
    assert a['attempt']==b['attempt'] and b['matched']['labs']==35
    assert [j-i for i,j in zip(a['matched']['packs'][:2],b['matched']['packs'][:2])]==[62,62]
    assert b['matched']['iron']-a['matched']['iron']==1036
    assert [r['green_used']for r in stock if r['player']=='JeHor'and int(r['game_s'])in (1560,1680)]==['54','190']
    c=json.loads((H/'sample_test105_cb2f7bf3_48.json').read_bytes())
    assert b['attempt']==c['attempt']
    start,end=b['matched'],c['matched']
    assert start['lag']==end['lag'] and end['minute']-start['minute']==2
    assert [j-i for i,j in zip(start['packs'][:2],end['packs'][:2])]==[128,128]
    pairs=cost('automation-science-pack',128)+cost('logistic-science-pack',128)
    drills=cost('electric-mining-drill',end['drills']-start['drills'])
    assert pairs['iron-plate']==960 and pairs['copper-plate']==320 and drills['iron-plate']==805
    assert (pairs+drills)['iron-plate']-(end['iron']-start['iron'])==1028
    assert cost('assembling-machine-1',1)['iron-plate']==22
    assert cost('assembling-machine-2',2)['iron-plate']-cost('assembling-machine-1',2)['iron-plate']==46
    d=json.loads((H/'sample_test105_cb2f7bf3_50.json').read_bytes())
    assert d['attempt']==c['attempt'] and d['matched']['iron']-end['iron']==872
    assert d['matched']['packs'][1]-end['packs'][1]==95
    for m,iron in [(2,68),(4,364)]:
        t=json.loads((H/f'sample_test101_8e08490e_{m}.json').read_bytes())
        assert t['attempt'].endswith('8e08490e') and t['matched']['minute']==m
        assert t['matched']['iron']==iron and t['matched']['lag']==0.4
    t6=json.loads((H/'sample_test101_8e08490e_6.json').read_bytes())
    assert t6['attempt']==t['attempt'] and t6['matched']['iron']==635 and t6['matched']['lag']==1.38
    assert round((635-364)*60/(358.62-239.60))==137
    stop=json.loads((H/'101_result.json').read_bytes())
    assert stop['state']=='stopped'and not stop['last']['finished'] and stop['last']['rockets']==0
    assert stop['last']['tick']-stop['baseline_tick']==69236
    print('Verified',ops-bound,'pre-supplied operations under stated assumptions. Mandatory paired packs before/after crude',total(before),total(after))
if __name__=='__main__':
    if '--capture' in sys.argv:recipe_subset()
    check()
