"""Growth thresholds and a steel furnace material balance. No game is run."""
from pathlib import Path
from fractions import Fraction as F
import csv,json,re,sys
from collections import defaultdict,Counter
H=Path(__file__).resolve().parent
O=H.parents[1]/'outputs'
names=('JeHor','Zaspar')
fields={'plates':'iron-plate','ore':'iron-ore','used_ore':'-iron-ore','used_iron':'-iron-plate',
        'steel':'steel-plate','used_steel':'-steel-plate','furnaces':'steel-furnace',
        'brick':'stone-brick','used_brick':'-stone-brick','drills':'electric-mining-drill',
        'green_used':'-logistic-science-pack','blue_used':'-chemical-science-pack'}
def capture():
    # Only the archived per-item flow file and the installed base definitions.
    shared=H.parents[2]
    source=shared/'from/work/record-flow/items.csv'
    index={('consumed' if s.startswith('-') else 'produced',s.lstrip('-')):k for k,s in fields.items()}
    data=defaultdict(dict); sums=Counter()
    for r in csv.DictReader(source.open()):
        key=index.get((r['flow'],r['item']))
        if not key:continue
        p=r['player'];m=int(r['end_min'])
        assert int(r['start_min'])==m-2 and key not in data[p,m]
        n=int(r['count']);sums[p,key]+=n
        assert sums[p,key]==int(r['cumulative'])
        data[p,m][key]=n
    with (O/'Iron growth.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,['player','end_min','per_min',*fields]);w.writeheader()
        for (p,m),row in sorted(data.items()):
            assert row.keys()==fields.keys(),(p,m,fields.keys()-row.keys())
            w.writerow(dict(player=p,end_min=m,per_min=row['plates']/2,**row))
    root=Path.home()/'Library/Application Support/Steam/steamapps/common/Factorio/factorio.app/Contents/data/base'
    v=json.loads((root/'info.json').read_bytes())['version']
    text=(root/'prototypes/entity/entities.lua').read_text()
    specs={}
    for n in ['stone-furnace','steel-furnace','assembling-machine-1']:
        block=text.split('    name = "'+n+'"',1)[1].split('\n  },',1)[0]
        specs[n]=dict(speed=float(re.search(r'crafting_speed\s*=\s*([\d.]+)',block)[1]),
                      power_kw=int(re.search(r'energy_usage\s*=\s*"(\d+)kW"',block)[1]))
    r=json.loads((shared/'how-does-one-win-on-factorio/work/recipes/recipes.json').read_text())
    subset={n:r[n] for n in ['iron-plate','steel-plate','stone-brick','steel-furnace']}
    (H/'growth_inputs.json').write_text(json.dumps(dict(version=v,machines=specs,recipes=subset),indent=1)+'\n')
def review():
    d=json.loads((H/'growth_inputs.json').read_text())
    assert d['version']=='2.1.28'
    rec=d['recipes'];spec=d['machines']
    assert all(r['count']==1 for r in rec.values())
    assert rec['steel-furnace']['inputs']=={'steel-plate':6,'stone-brick':10}
    assert rec['steel-plate']['inputs']=={'iron-plate':5}
    assert rec['stone-brick']['inputs']=={'stone':2}
    assert rec['iron-plate']['inputs']=={'iron-ore':1}
    assert rec['steel-furnace']['tech']=='advanced-material-processing'
    data={p:{} for p in names}
    for r in csv.DictReader((O/'Iron growth.csv').open()):
        p=r['player'];m=int(r['end_min'])
        assert m==2+2*len(data[p]) and int(r['plates'])==2*float(r['per_min'])
        data[p][m]=Counter({k:int(r[k]) for k in fields})
    for p,end,expected,used,tot in zip(names,[102,118],[[6,14,18,24,40,74],[6,14,18,26,46,94]],[(342,2211),(110,718)],[562402,485143]):
        v=data[p]
        assert max(v)==end and sum(r['plates']for r in v.values())==tot
        crossings=[]
        for target in (200,400,800,1600,3200,6400):
            t=next(m for m in v if m+2 in v and min(v[m]['plates'],v[m+2]['plates'])>=target*2)
            assert all(v[m]['plates']>=target*2 for m in v if m>=t)
            crossings.append(t)
        assert crossings==expected
        def period(a,b):return sum((v[m]for m in range(a+2,b+1,2)),Counter())
        c=period(32,44);q=period(40,44)
        assert (c['furnaces'],c['used_steel'])==used
        print(p,'doubling ends',crossings,'32-44',dict(c),'40-44 ore less use',q['ore']-q['used_ore'])
        print('steel equivalent fraction',round(6*c['furnaces']/c['used_steel'],4))
        assert q['ore']-q['used_ore']==(1061 if p=='JeHor' else 6182)
    for name in ['stone-furnace','steel-furnace']:
        unit=F(spec[name]['speed'])*60
        iron=3*unit/F(str(rec['iron-plate']['time']))
        steel=3*unit/F(str(rec['steel-plate']['time']))
        brick=unit/F(str(rec['stone-brick']['time']))
        assert iron==5*steel and steel/6==brick/10
        assert unit and spec[name]['power_kw']==90
        am=F(spec['assembling-machine-1']['speed'])*60/rec['steel-furnace']['time']
        assert am>=steel/6
        print(name,'per minute',dict(iron_ore=float(iron),stone=float(brick*2),steel=float(steel),brick=float(brick),upgrades=float(steel/6)), 'per 7 in steady state',float(7*60*6/steel),'s')
    gain=(spec['steel-furnace']['speed']-spec['stone-furnace']['speed'])/rec['iron-plate']['time']
    assert 6*5/gain==96
    assert 8*6==48 and 8*10==80 and 8*6*5==240
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    review()
