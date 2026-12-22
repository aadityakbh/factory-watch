"""Recipe arithmetic for funding initial chemical science, excluding all other uses."""
from pathlib import Path
from math import ceil
from collections import Counter
from fractions import Fraction as Q
import json,sys
H=Path(__file__).resolve().parent
base=H.parents[2]/'how-does-one-win-on-factorio/work/recipes'
C,E,A='chemical-science-pack','engine-unit','advanced-circuit'
P,S,G='plastic-bar','sulfur','petroleum-gas'
if '--capture' in sys.argv:
    table=json.loads((base/'recipes.json').read_text())
    names=(C,E,A,P,S,G,'iron-gear-wheel','pipe','electronic-circuit','copper-cable','steel-plate')
    rows={k:{f:table[k][f] for f in ['inputs','time','count','category']}for k in names}
    tech=json.loads((base/'technology.json').read_text())['advanced-oil-processing']
    import re
    src=(Path.home()/'Library/Application Support/Steam/steamapps/common/Factorio/factorio.app/Contents/data/base/prototypes/entity/entities.lua').read_text()
    machines={}
    for key in ['assembling-machine-1','assembling-machine-2','oil-refinery']:
        body=src.split('    name = "'+key+'"',1)[1].split('\n  },',1)[0]
        machines[key]={'speed':re.search(r'crafting_speed\s*=\s*([0-9.]+)',body)[1],
          'allowed':re.findall(r'"([a-z-]+)"',re.search(r'crafting_categories\s*=\s*\{([^}]+)\}',body)[1])}
    (H/'blue_recipes.json').write_text(json.dumps(dict(recipes=rows,advanced_oil=tech,machines=machines),indent=1)+'\n')
d=json.loads((H/'blue_recipes.json').read_text())
r=d['recipes']
def bill(packs):
    # Expand shared dependencies once, rounding crafts up by recipe yield.
    need=Counter({C:packs})
    for k in [C,E,A,P,S,G,'iron-gear-wheel','pipe','electronic-circuit','copper-cable','steel-plate']:
        batches=ceil(need[k]/r[k]['count'])
        for item,n in r[k]['inputs'].items():need[item]+=batches*n
    return need
def check():
    assert d['advanced_oil']['count']==75 and set(d['advanced_oil']['packs'])=={C,'automation-science-pack','logistic-science-pack'}
    for packs,cost in [(4,(4,6,2,12,150,6,400,30,48,30)),(76,(76,114,38,228,2850,114,6400,570,912,570))]:
        b=bill(packs)
        assert tuple(b[k] for k in [E,A,S,P,G,'coal','crude-oil','water','iron-plate','copper-plate'])==cost
        print(packs,'packs',dict(b))
    for name,rate in [('assembling-machine-1',Q(1,2)),('assembling-machine-2',Q(3,4))]:
        spec=d['machines'][name]
        assert Q(spec['speed'])==rate and all(r[k]['category'] in spec['allowed'] for k in [C,E,A])
    assert Q(d['machines']['oil-refinery']['speed'])==1
    gas_per_min=Q(60*r[G]['count'],r[G]['time'])
    assert gas_per_min==540 and gas_per_min/Q(2850,76)==Q(72,5)
    for speed,want in [(Q(1,2),10),(Q(3,4),15)]:
        def per_min(name,n):return 60*speed*r[name]['count']*n/r[name]['time']
        assert min(per_min(C,4),per_min(E,4),per_min(A,3)*2/3)==want
    assert bill(75)[G]==bill(76)[G]
    # Average requirements over a long window (whole batches may temporarily differ).
    b=bill(76)
    iron=Q(b['iron-plate'],76);copper=Q(b['copper-plate'],76)
    assert iron==12 and copper==Q(15,2)
    assert (iron+Q(15,2))*30==585 and (copper+Q(5,2))*30==300
    assert b[G]*Q(30,76)==1125 and 2*gas_per_min<1125<=3*gas_per_min
    # New drills required above 322.2/min without any other use or stock draw.
    assert ceil((585-322.2)/30)==9 and ceil((585-322.2)/18.75)==15
if __name__=='__main__':check()
