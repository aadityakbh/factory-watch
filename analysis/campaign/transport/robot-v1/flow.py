"""Capacity and procurement preflight only. It never loads a game or emits player commands.
Rates in units per second. For actual credit require signed movement and production evidence.
"""
from math import ceil
def screen(*,ore_rate,ore_belt,plate_delivery,demand,stone=0,steel=0,coal_rate=0,
           fuel_stock=0,seconds=60,rate_per_drill=.5):
    if (any(v<0 for v in (ore_rate,ore_belt,plate_delivery,demand,stone,steel,coal_rate,fuel_stock))
        or seconds<=0 or rate_per_drill<=0):raise ValueError('invalid rate, duration or count')
    nominal=(stone+2*steel)/3.2
    # Assume 90kW per active fuel-burning furnace and 4MJ per coal.
    full_fuel=(stone+steel)*.09/4
    available=coal_rate+fuel_stock/seconds
    fuel_limit=nominal*(min(1,available/full_fuel)if full_fuel else 1)
    limits={'ore':ore_rate,'belt':ore_belt,'smelting':nominal,'fuel':fuel_limit,
            'plateDelivery':plate_delivery,'downstreamDemand':demand}
    best=min(limits.values())
    # Estimate assumes uniform furnace duty. Use homogeneous rows for sizing.
    return dict(nominal=nominal,limits=limits,matchedPerSecond=best,
      bottlenecks=[k for k,v in limits.items()if abs(v-best)<1e-8],
      oreDrillsAtNominal=ceil(nominal/rate_per_drill),
      coalAtFullDuty=ceil(full_fuel*seconds-1e-9),
      paidOutputCredit=0)
def manual_admission(held,*,mapped,clear,powered,ore_rate,demand,delivery,seconds=120):
    # Carry twelve poles including the connection to an existing powered grid.
    bill={'transport-belt':35,'electric-mining-drill':10,'stone-furnace':12,'small-electric-pole':12,'inserter':12,
      'coal':12*max(4,ceil(seconds*.09/4))}
    shortage={k:n-held.get(k,0)for k,n in bill.items()if held.get(k,0)<n}
    x=screen(ore_rate=ore_rate,ore_belt=15,plate_delivery=delivery,demand=demand,stone=12,
        fuel_stock=bill['coal'],seconds=seconds)
    issues=[k for k,v in [('not mapped',mapped),('placement or path',clear),('power',powered),
              ('unfunded stock',not shortage),('ore, delivery or demand',x['matchedPerSecond']>=x['nominal'])]if not v]
    return dict(bill=bill,missing=shortage,blockers=issues,priceForNativeReview=not issues,screen=x)
if __name__=='__main__':
    from pathlib import Path
    import json
    d=Path(__file__).resolve().parent
    line=json.loads((d/'manual-line.json').read_text())
    def rated(**kw):
        return screen(ore_rate=5,ore_belt=15,plate_delivery=15,demand=10,coal_rate=1,**kw)
    stone=rated(stone=12);steel=rated(steel=12)
    assert stone['matchedPerSecond']==3.75 and steel['matchedPerSecond']==5
    assert steel['oreDrillsAtNominal']==15
    # AM1 crafting speed 0.5. At one gear and one belt recipe per second
    # this pair consumes 3 iron plates/s, and produces up to 2 belt tiles/s.
    four_arm=min(4/3.2,3)
    assert four_arm==1.25
    args=dict(mapped=True,clear=True,powered=True,ore_rate=5,demand=4,delivery=4)
    assert manual_admission(line['bill'],**args)['priceForNativeReview']
    assert not manual_admission({},**args)['priceForNativeReview']
    for k,v in [('mapped',False),('clear',False),('powered',False),('ore_rate',3),('demand',1),('delivery',0)]:
        assert not manual_admission(line['bill'],**dict(args,**{k:v}))['priceForNativeReview']
    assert manual_admission(line['bill'],**args,seconds=240)['missing']=={'coal':24}
    print('Flow tests passed. Matched stone/steel rates',stone['matchedPerSecond'],steel['matchedPerSecond'])
