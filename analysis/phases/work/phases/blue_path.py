"""Compare requested research and measured counters, without assuming a request was completed."""
from pathlib import Path
from fractions import Fraction as Q
import re,json,csv,sys
H=Path(__file__).resolve().parent
B=H.parents[2]
SOURCE=H/'oil_105_64.json'
A=json.loads(SOURCE.read_text())
SPEED=['research-speed-1','research-speed-2']
G='logistic-science-pack'
C='chemical-science-pack'
P='plastics'
GREEN_TECHS=list(A['settings']['research'])[7:]+['advanced-circuit',C]
if '--capture' in sys.argv:
    exported=json.loads((B/'how-does-one-win-on-factorio/work/recipes/technology.json').read_text())
    path=Path.home()/'Library/Application Support/Steam/steamapps/common/Factorio/factorio.app/Contents/data/base/prototypes/technology.lua'
    src=path.read_text()
    for name in SPEED:
        b=src.split('name = "'+name+'"',1)[1].split('\n  },',1)[0]
        def get(key):
            return re.search(r'\b'+key+r'\s*=\s*([\d.]+)',b)[1]
        assert 'type = "laboratory-speed"' in b
        exported[name]={'count':int(get('count')),'time':int(get('time')),
             'modifier':get('modifier'),'packs':{k:int(v)for k,v in re.findall(r'\{"([a-z-]+-science-pack)", (\d+)\}',b)}}
    with (B/'from/work/record-flow/first.csv').open() as f:
        first=[r for r in csv.DictReader(f) if r['player']=='JeHor' and r['item'] in
              ('engine-unit','electric-engine-unit','chemical-science-pack','petroleum-gas','plastic-bar','advanced-circuit','sulfur')]
    (H/'blue_inputs.json').write_text(json.dumps({'tech':{n:exported[n] for n in GREEN_TECHS},'first':first},indent=1)+'\n')
def check():
    d=json.loads((H/'blue_inputs.json').read_text())
    t=d['tech']
    assert A['runId'].endswith('cb2f7bf3')
    assert A['matched']['minute']==64 and A['matched']['iron']==53795
    assert A['matched']['packs']==A['current']['packs']==[948,717,0,0,0]
    assert A['blueMade']==A['blueUsed']==0
    def total(omit,stop=None):
        speed=Q(1);work=Q(0);count=0
        for k in GREEN_TECHS:
            if k==stop:break
            if k in omit:continue
            r=t[k];assert r['packs']=={'automation-science-pack':1,G:1}
            count+=r['count']
            work+=r['count']*r['time']/speed
            speed+=Q(r.get('modifier','0'))
        return count,work
    assert total([],P)[0]==665 and total(SPEED,P)[0]==365
    assert total(SPEED+['advanced-material-processing'])==(915,20100)
    assert total(SPEED)==(990,22350)
    assert total([])==(1290,24475)
    print('Through the blue unlock with both speed techs',total([]),'without',total(SPEED))
    print('Nominal pairs left at 64 minutes',total([])[0]-A['matched']['packs'][1])
    first={(r['flow'],r['item']):int(r['end_sec']) for r in d['first']}
    assert [first['produced',k] for k in ('petroleum-gas','plastic-bar','advanced-circuit','sulfur','engine-unit',C,'electric-engine-unit')]==[2856,2868,2892,3012,3072,3120,3396]
    assert first['consumed','engine-unit']==3084 and first['consumed',C]==3276
    for path in sorted(H.glob('oil_105_*.json')):
        z=json.loads(path.read_text());r=z['matched']
        assert z['runId']==A['runId']
        print(r['minute'],r['iron'],r['packs'],z['observation'])
if __name__=='__main__':check()
