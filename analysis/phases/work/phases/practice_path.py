"""Read a small projection of shared observer samples. No player logs or connections."""
from pathlib import Path
import csv,sys,json
from decimal import Decimal
H=Path(__file__).resolve().parent
O=H.parents[1]/'outputs'
fields='observed_utc practice_slot attempt elapsed_seconds game_seconds game_ticks engine-unit_made advanced-circuit_made chemical-science-pack_made chemical-science-pack_used automation-science-pack_used logistic-science-pack_used advanced-material-processing_researched chemical-science-pack_researched advanced-oil-processing_researched advanced-oil-processing_first_confirmed_recipe_request_elapsed_s crude-oil_consumed heavy-oil_produced light-oil_produced lubricant_produced petroleum-gas_produced petroleum-gas_consumed rocket_count game_finished'.split()
def capture():
    f=H.parents[2]/'from/outputs/Factorio blue science observations.csv'
    with f.open() as file:rows=list(csv.DictReader(file))
    with (O/'Practice oil and science.csv').open('w',newline='')as file:
        w=csv.DictWriter(file,fields);w.writeheader()
        for r in rows:
            t=float(r['game_seconds'])
            if ((r['attempt'].endswith('4dd7cda8') and (3880<=t<=3950 or 4080<=t<=4120 or 4380<=t<=4551)) or
                (r['attempt'].endswith('cb2f7bf3') and (3735<=t<=4050 or 4410<=t<=4632))):
                w.writerow({k:r[k]for k in fields})
def check():
    with (O/'Practice oil and science.csv').open() as file:r=list(csv.DictReader(file))
    assert all(v['rocket_count']=='0' and v['game_finished']=='False' for v in r)
    rows={v['game_seconds']:v for v in r if v['attempt'].endswith('4dd7cda8')}
    a,b,c,d=[rows[t]for t in ('3893.017','3922.067','4091.5','4108.817')]
    assert [(int(v['chemical-science-pack_made']),int(v['chemical-science-pack_used']))for v in [a,b,c,d]]==[(0,0),(16,0),(64,0),(80,8)]
    assert c['advanced-material-processing_researched']=='False' and d['advanced-material-processing_researched']=='True'
    def elapsed(x,y):return Decimal(y['game_seconds'])-Decimal(x['game_seconds'])
    assert elapsed(b,c)==Decimal('169.433') and elapsed(a,d)==Decimal('215.800')
    start=rows['4381.083'];end=rows['4502.483']
    assert start['advanced-oil-processing_researched']=='False' and end['advanced-oil-processing_researched']=='True'
    delta=lambda k:int(end[k])-int(start[k])
    assert (delta('heavy-oil_produced'),delta('light-oil_produced'),delta('petroleum-gas_produced'),delta('crude-oil_consumed'))==(300,540,2820,6100)
    assert 12*55+48*45==2820 and 12*25==300 and 12*45==540
    assert end['lubricant_produced']=='0' and end['chemical-science-pack_used']=='80'
    print('102 first output to first reported use, game seconds',elapsed(b,c),elapsed(a,d))
    print('102 oil output versus crude consumed, equivalent basic/advanced crafts and unmatched crude',48,12,delta('crude-oil_consumed')-(48+12)*100)
    q=next(v for v in r if v['attempt'].endswith('cb2f7bf3') and v['game_seconds']=='4607.567')
    assert q['chemical-science-pack_researched']=='True'
    assert all(q[k]=='0' for k in ['crude-oil_consumed','petroleum-gas_produced','engine-unit_made','chemical-science-pack_made'])
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    check()
