from pathlib import Path
from fractions import Fraction as Q
import json
from blue_path import H
def snapshot(name):
    return json.loads((H/name).read_text())
def check():
    start,last=[snapshot(f'oil_105_{m}.json') for m in (64,66)]
    assert start['runId']==last['runId'] and start['runId'].endswith('cb2f7bf3')
    s,t=start['matched'],last['matched']
    assert s['packs']==t['packs']==[948,717,0,0,0]
    assert tuple(t[k]-s[k] for k in ['iron','drills','furnaces'])==(4321,29,55)
    assert t['lag']==0.65 and s['lag']==0.05
    assert last['observation']=='Crude produced, no petroleum gas yet.'
    two,four=[snapshot(f'sample_test101_99079cac_{k}.json')for k in (2,4)]
    assert two['attempt']==four['attempt'] and two['attempt'].endswith('99079cac')
    assert [row['matched']['iron']for row in (two,four)]==[66,354]
    assert [row['matched']['lag']for row in (two,four)]==[1.02,.37]
    both=snapshot('progress_66_68.json')
    other=both['test102']; recent=both['test105']
    assert other['runId'].endswith('4dd7cda8') and recent['runId']==start['runId']
    assert other['blueMade']==48 and other['blueUsed']==0
    b=other['matched']; n=recent['matched']
    assert (b['minute'],b['lag'],b['iron'],b['drills'],b['labs'],b['packs'][1:3])==(66,.43,18474,5,8,[952,0])
    assert (t['iron'],t['drills'],t['labs'],t['packs'][1:3])==(58116,185,35,[717,0])
    assert (n['minute'],n['lag'],n['iron']-t['iron'])==(68,.23,4235)
    assert [n['packs'][i]-t['packs'][i]for i in [0,1]]==[25,25]
    v=snapshot('progress_68_68.json')
    w=snapshot('milestone_68_70.json')
    for k in ('test102','test105'):
        assert v[k]['runId']==w[k]['runId']==both[k]['runId']
        assert w[k]['practice']=='jehor'
    assert (v['test102']['blueMade'],v['test102']['blueUsed'])==(80,0)
    assert (w['test102']['blueMade'],w['test102']['blueUsed'])==(80,8)
    assert v['test102']['w']<w['test102']['w']
    req=v['test102']['settings']
    assert 0<req['recipe']['chemical-science-pack']-req['research']['advanced-oil-processing']<1
    q=w['test105']['matched']
    assert (q['minute'],q['lag'],q['iron'])==(70,1.62,66049)
    assert all(q['packs'][i]-n['packs'][i]==158 for i in [0,1])
    assert w['test105']['observation']=='Crude produced, no petroleum gas yet.'
    cap=snapshot('handoff_source.json')
    assert cap['costs']['iron_feed']['electric-mining-drill']==15 and cap['costs']['iron_feed']['stone-furnace']==24
    specs=snapshot('growth_inputs.json')
    m=specs['machines'];speed=Q('0.5');sec=Q('3.2')
    assert specs['recipes']['iron-plate']['time']==float(sec)
    assert 15*speed*60==24*m['stone-furnace']['speed']*60/sec==450
    assert 5*speed*60==8*(m['steel-furnace']['speed']-m['stone-furnace']['speed'])*60/sec==150
    rc=cap['recipes']
    assert rc['electric-mining-drill']['inputs']=={'iron-plate':10,'electronic-circuit':3,'iron-gear-wheel':5}
    assert rc['electronic-circuit']['inputs']=={'iron-plate':1,'copper-cable':3}
    assert rc['iron-gear-wheel']['inputs']=={'iron-plate':2}
    iron=8*6*5+5*(10+3+5*2)
    assert iron==355 and Q(iron*60,150)==142
    assert 76*3//2==114 and 38*2==76
    print('Verified growth versus use, opening samples and expansion kit.')
if __name__=='__main__':check()
