"""Project static inputs for the JeHor handoff audit. Never opens a player or any telemetry."""
from pathlib import Path
from hashlib import sha256
import ast, csv, json
HERE=Path(__file__).resolve().parent
GAME=HERE.parents[2]/'how-does-one-win-on-factorio'/'work'
AGENT=GAME/'learning-v3'/'agent'
def freeze():
    files=[AGENT/f for f in ['jehor_opening.jsonl','transition.py','scale_jehor.jsonl']]+[GAME/'recipes'/f for f in ['recipes.json','technology.json']]
    opening,code,scale,recipes,tech=[f.read_bytes() for f in files]
    plan=[json.loads(x) for x in opening.splitlines() if json.loads(x)['step']<520]
    footprint=[[-23,28,'burner-mining-drill'],[-25,28,'stone-furnace']]
    drops={}
    with (HERE.parent/'fable'/'wr_jehor_actions.csv').open() as f:
        for h in csv.DictReader(f):
            i=int(h['input_no'])
            if i>5488:break
            if h['action']=='drop_item':
                drops[i]=[i,int(h['tick']),float(h['x']),float(h['y'])]
    fuel=[]; orders=[]; excluded=[]
    for r in plan:
        p=r['payload']
        if r['action']=='build':
            for e in p['entities']:
                if e['name'] in ('burner-mining-drill','stone-furnace'):
                    footprint.append([e['anchor']['x'],e['anchor']['y'],e['name']])
        if r['action']=='insert' and p['item']=='coal':
            points=[drops[i] for i in r['inputs'] if i in drops]
            if not points:excluded.append([r['step'],r['inputs']]);continue
            assert len(points)==len(r['inputs'])==p['count']
            fuel.append([r['step'],p['entity']['x'],p['entity']['y'],points])
        if r['action']=='research':orders.append(p['technology'])
    roots=['engine','fast-inserter','logistics','logistic-science-pack','steel-processing','automation','electric-mining-drill','radar']
    recipes=json.loads(recipes);tech=json.loads(tech)
    costs={b['phase']:b['cost'] for b in map(json.loads,scale.splitlines())}
    items=set().union(*[set(c) for c in costs.values()])|{'automation-science-pack','logistic-science-pack','steel-plate','engine-unit','underground-belt','splitter','iron-gear-wheel','copper-cable','electronic-circuit'}
    caps=[n.value.value for n in ast.walk(ast.parse(code)) if isinstance(n,ast.keyword) and n.arg=='limit' and isinstance(n.value,ast.Constant) and n.value.value==135]
    history=json.loads((HERE.parent/'practice'/'test101_first_six.json').read_text())
    h=history['reference_checks']['jehor']
    receipts=[[v['job_index'],v['opening_tick'],v['x'],v['y'],v['count']] for v in h['transfers'] if v['item']=='coal' and v['action']=='insert' and v['x']in (-22,-24) and v['y']in (43,45)]
    result=dict(digests={f.name:sha256(b).hexdigest() for f,b in zip(files,[opening,code,scale,files[3].read_bytes(),files[4].read_bytes()])},footprints=footprint,fuel=fuel,excluded=excluded,order=orders,limits=caps,tech={k:tech[k] for k in roots},costs=costs,recipes={k:recipes[k] for k in sorted(items)},history=history['run'],receipts=receipts)
    (HERE/'handoff_source.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(len(footprint),len(fuel),sum(len(f[3]) for f in fuel),excluded,caps)
if __name__=='__main__':freeze()
