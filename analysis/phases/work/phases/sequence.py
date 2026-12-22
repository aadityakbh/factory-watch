"""Choose mandatory research to overlap with recovery of two plate supplies.

Post-Lubricant scenario derived from 102. No live player or game connection.
A necessary aggregate supply check, never a schedule feasibility guarantee.
"""
from itertools import combinations
from math import isfinite,ceil
from next_phase import bill,research,FRONT,PREFIX,PURPLE,PU,P,FE,CU
PREP=PREFIX+PURPLE[:-1]
BEFORE=PREP+[PU,P,'productivity-module-2']
AFTER=PREP+[P,PU,'productivity-module-2']
TIER3=['productivity-module-3','speed-module-3']
SPEED=['speed-module','speed-module-2']
FILL=['solar-energy','concrete','electric-energy-distribution-1','electric-energy-accumulators','flammables']
REST=['radar','robotics','low-density-structure','utility-science-pack','rocket-fuel','rocket-silo']

def order(extra):
    if not set(extra)<=set(FILL):raise ValueError('Unavailable research')
    return BEFORE+list(extra)+SPEED+TIER3
def aggregate(extra,*,labs=8,speed=1):
    if type(labs)!=int or labs<=0 or type(speed) not in (int,float) or not isfinite(speed) or speed<=0:raise ValueError('Lab inputs')
    workload=research(order(extra),FRONT)
    minutes=workload['lab_seconds']/(labs*speed*60)
    target={**workload['packs'],'assembling-machine-1':7}
    q=bill(target)
    return dict(extra=list(extra),minutes=minutes,**workload,needs=q['needs'],steel=q['total']['steel-plate'],
                per_min={k:v/minutes for k,v in q['needs'].items()})
def options(iron,copper,*,labs=8,speed=1,free_iron=0,free_copper=0):
    """Return feasible average metal budgets sorted by research time.

    Use sustained spare net rates for JUST this order, plus free plates after
    other commitments. A negative slack in either metal disqualifies a plan.
    Does not run, queue or alter any research. Assumes none of FILL done yet.
    """
    for value in [iron,copper,free_iron,free_copper]:
        if type(value) not in (int,float) or not isfinite(value) or value<0:
            raise ValueError('Check stock and rate')
    result=[]
    for n in range(len(FILL)+1):
        for extra in combinations(FILL,n):
            if FILL[3] in extra and FILL[2] not in extra:continue
            q=aggregate(extra,labs=labs,speed=speed)
            slack={k:rate*q['minutes']+stock-q['needs'][k]for k,rate,stock in ((FE,iron,free_iron),(CU,copper,free_copper))}
            if min(slack.values())>=0:result.append(dict(slack=slack,**q))
    return sorted(result,key=lambda x:x['minutes'])
def steel_screen(q,*,iron_rate,copper_rate,steel_rate,iron=0,copper=0,steel=0,reserve_minutes=0):
    """Necessary condition only. Iron rate is gross of iron used in these steel crafts.
    Give observed spare flow after other uses. Stock counts must be free. Reserve
    time shortens the available production window to expose fragile estimates.
    """
    for n in [iron_rate,copper_rate,steel_rate,reserve_minutes]:
        if type(n) not in (int,float) or not isfinite(n) or n<0:
            raise ValueError('Invalid rate or reserve')
    for n in [iron,copper,steel]:
        if type(n)!=int or n<0: raise ValueError('Check plate stock')
    minutes=q['minutes']-reserve_minutes
    if minutes<=0:raise ValueError('No production time')
    applied=min(steel,q['steel'])
    steel_left=q['steel']-applied
    fe=max(0,q['needs'][FE]-5*applied-iron)
    cu=max(0,q['needs'][CU]-copper)
    missing={k:max(0,ceil(n-rate*minutes)) for k,n,rate in [
        (FE,fe,iron_rate),(CU,cu,copper_rate),('steel-plate',steel_left,steel_rate)]}
    return dict(minutes=minutes,missing=missing,steel_furnaces=ceil(steel_left/(minutes*7.5)),
       passes=not any(missing.values()))

if __name__=='__main__':
    for rates in [(333.4,150),(350,160),(375,170),(405,175),(320,150)]:
        q=options(*rates)
        print(rates,'no aggregate fit' if not q else (q[0]['extra'],q[0]['minutes'],q[0]['slack']))
