"""Check the Watch team's predeclared technology windows and boundary observations."""
import csv,json,sys
from datetime import datetime
from pathlib import Path
from math import isclose
D=Path(__file__).resolve().parent
O=D.parents[1]/'outputs'/'Practice deadlines.csv'
F=D.parents[2]/'from'
FORECAST=D/'watch_predictions.json'
FIELDS='observed_utc practice_slot attempt elapsed_seconds game_ticks game_seconds lab_made science_units iron-plate_made copper-plate_made steel-plate_made automation-science-pack_used logistic-science-pack_used chemical-science-pack_made chemical-science-pack_used production-science-pack_made utility-science-pack_made petroleum-gas_produced battery_researched battery_made lubricant_researched lubricant_produced lubricant_consumed electric-engine-unit_made rocket-silo_researched rocket-part_made rocket_count game_finished'.split()
LIMITS={'4dd7cda8':6161,'cb2f7bf3':6161,'765bfecf':7141}

def capture():
    with (F/'outputs/Factorio blue science observations.csv').open() as f:
        allrows=list(csv.DictReader(f))
    forecasts=[json.loads((F/'work/growth'/(k+'_102_prediction.json')).read_text()) for k in ['battery','lubricant']]
    with O.open('w',newline='') as f:
        w=csv.DictWriter(f,FIELDS);w.writeheader()
        for v in allrows:
            a=v['attempt'][-8:]
            if a not in LIMITS or not v['science_units']:continue
            if float(v['elapsed_seconds'])>LIMITS[a]+4:continue
            if a=='765bfecf' and float(v['elapsed_seconds'])<7130:continue
            w.writerow({k:v[k]for k in FIELDS})
    FORECAST.write_text(json.dumps(forecasts,indent=1)+'\n')

def rows():
    with O.open() as f:sample=list(csv.DictReader(f))
    return {a:[v for v in sample if v['attempt'].endswith(a)] for a in LIMITS}

def check():
    groups=rows()
    for a,bound in LIMITS.items():
        data=groups[a]
        assert len({v['attempt'] for v in data})==1
        assert all(abs(float(v['game_seconds'])-int(v['game_ticks'])/60)<0.0006 for v in data)
        assert all(float(x['elapsed_seconds'])<=float(y['elapsed_seconds']) for x,y in zip(data,data[1:]))
        x,y=data[-2:]
        assert float(x['elapsed_seconds'])<bound<=float(y['elapsed_seconds'])
        for v in [x,y]:
            assert v['game_finished']==v['rocket-silo_researched']=='False'
            assert all(v[q]=='0' for q in ('rocket_count','rocket-part_made','production-science-pack_made','utility-science-pack_made'))
            assert (int(v['chemical-science-pack_made']),int(v['chemical-science-pack_used']))=={'4dd7cda8':(368,128),'cb2f7bf3':(0,0),'765bfecf':(96,0)}[a]
            if a=='cb2f7bf3':assert v['petroleum-gas_produced']=='0'
        print(a,bound,x['elapsed_seconds'],y['elapsed_seconds'])
    data=groups['4dd7cda8']
    for pred in json.loads(FORECAST.read_text()):
        field=pred['next']+'_researched'
        idx=next(i for i,v in enumerate(data) if v[field]=='True')
        x,y=data[idx-1],data[idx]
        z=next(v for v in data if v['observed_utc']==pred.get('based_on',pred.get('observed')))
        assert z['attempt']==pred['attempt']==x['attempt']==y['attempt']
        tick=int(z['game_ticks'])
        assert pred.get('game_tick',pred.get('at_tick'))==tick
        assert int(z['science_units'])==pred['science'] and z['lab_made']=='8'
        assert datetime.fromisoformat(z['observed_utc'])<datetime.fromisoformat(x['observed_utc'])
        assert x[field]=='False' and int(x['science_units'])<int(y['science_units'])==pred['expected_science']
        start,end=pred.get('bracket',pred.get('interval_game_s'))
        center=tick/60+(pred['expected_science']-pred['science'])*30/8
        assert isclose(center,pred.get('center_game_s',pred.get('center_game_seconds')),abs_tol=0.001)
        assert start<=int(x['game_ticks'])/60<int(y['game_ticks'])/60<=end
        if pred['next']=='battery':
            assert all(x[k]==y[k]for k in ['automation-science-pack_used','logistic-science-pack_used','chemical-science-pack_used'])
        else:
            assert y['lubricant_produced']=='0' and y['battery_made']=='25'
            assert data[idx+1]['battery_made']=='26' and data[idx+1]['lubricant_produced']=='220' and data[idx+1]['lubricant_consumed']=='0'
        print(pred['next'],center,'bracket',x['game_seconds'],y['game_seconds'])
    for a,last,delta in [('4dd7cda8','5140.317',(2825,1271)),('cb2f7bf3','5189.483',(25249,4119))]:
        series=groups[a];x=series[0];y=next(v for v in series if v['game_seconds']==last)
        assert x['observed_utc'][11:19]=='06:32:50'
        assert tuple(int(y[q])-int(x[q]) for q in ('iron-plate_made','copper-plate_made'))==delta
        assert int(y['steel-plate_made'])-int(x['steel-plate_made'])=={'4dd7cda8':50,'cb2f7bf3':1915}[a]
        dt=(int(y['game_ticks'])-int(x['game_ticks']))/3600
        print(a,'plates per game minute',*[round(n/dt,2) for n in delta])
if __name__=='__main__':
    if '--capture' in sys.argv:capture()
    check()
