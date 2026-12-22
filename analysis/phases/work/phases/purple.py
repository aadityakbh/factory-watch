"""Event schedule for the 600 purple packs needed before silo research.

Start with all steel, bricks, plates, circuits and stone available at the right
machine when required. Storage and transport have no capacity bound. Delays are
fixed ingredient transfer times. A machine can start its next craft immediately.
No productivity or speed modules, logistics, brownouts or actual player input.
"""
from math import ceil
from pathlib import Path
from next_phase import recipes, P, bill
import json
D=Path(__file__).resolve().parent
M=json.loads((D/'assembly_power.json').read_text())
AM='assembling-machine-'
RAIL='rail';ROD='iron-stick';FURN='electric-furnace';MOD='productivity-module'
def natural(k):
    if type(k)!=int or k<1: raise ValueError('Expected positive integers')
    return k
def cycle(name,tier):
    m=M[AM+str(tier)]
    r=recipes[name]
    if r['category'] not in m['allowed']:raise ValueError('Incompatible recipe')
    return r['time']/float(m['speed'])
def forecast(*,labs=8,lab_speed=1,tier=1,assemblers=2,modules=2,transfer=0,delivery=0,restart=0):
    """Time the last-stage additions to an already supplied factory.

    transfer applies at rod to rail and intermediate to pack boundaries.
    delivery applies at pack to lab. restart delays each purple assembler
    BETWEEN crafts even when it is fed. labs start in synchronized waves.
    Treat both 300-unit technologies as one uninterrupted 600-unit block.
    """
    for n in (labs,assemblers,modules):natural(n)
    from math import isfinite
    if type(tier)!=int or tier not in (1,2):raise ValueError('Unknown tier')
    if any(type(x) not in (int,float) or not isfinite(x) or x<0 for x in (transfer,delivery,lab_speed,restart)) or lab_speed<=0:
        raise ValueError('Bad time or speed')
    crafts=600//recipes[P]['count']
    rails=[];t=0
    for j in range(crafts*15):
        rod_ready=(j//2+1)*cycle(ROD,1)
        t=max(t,rod_ready+transfer)+cycle(RAIL,1)
        rails.append(t)
    available=[0]*assemblers
    finished=[]
    for j in range(crafts):
        furnace=(j+1)*cycle(FURN,1)
        module=(1+j//modules)*cycle(MOD,1)
        inputs=max(rails[15*j+14],furnace,module)+transfer
        k=j%assemblers
        end=max(inputs,available[k])+cycle(P,tier)
        available[k]=end+restart
        finished.extend([end+delivery]*recipes[P]['count'])
    assert finished==sorted(finished)
    starts=range(0,len(finished),labs)
    lead=max(finished[min(j+labs,len(finished))-1]-(j//labs)*60/lab_speed for j in starts)
    owed=0
    for j in starts:
        owed=max(owed,finished[min(j+labs,len(finished))-1]-(j//labs)*60/lab_speed-lead)
    assert owed<1e-7
    machines={AM+'1':3+modules}
    machines[AM+str(tier)]=machines.get(AM+str(tier),0)+assemblers
    return dict(first=finished[0],first_wave=finished[min(labs,600)-1],last=finished[-1],lead=lead,
      machines=machines,metal=bill(machines)['needs'],active_kw=sum(M[k]['kW']*n for k,n in machines.items()))
if __name__=='__main__':
    for design in ({},{'tier':2,'assemblers':1},{'modules':1},{'assemblers':1},{'restart':4},{'restart':5},{'labs':12},{'labs':16}):
        print(design,forecast(transfer=2,delivery=5,**design))

def six_wave(*,restart=0,outbound=50,back=20):
    """Independent fixed-load check of Watch's manual logistics proposal.

    Seven AM1 setup, 2s per intermediate link, first pair starts at 32/35s.
    Collect through two output buffers with no blockage. 76 waves of 8 include
    one partial wave on each 300-unit tech. Carry-over may serve silo research.
    """
    import math
    if any(type(n) not in (float,int) or not math.isfinite(n) or n<0 for n in [restart,outbound,back]):
        raise ValueError('Durations must be nonnegative')
    # Each pair of modules is ready every 30s. The two packs assemblers are
    # slower even with zero overhead, so only initial inlet timing differs.
    times=[initial+42+j*(42+restart)for j in range(102)for initial in (32,35) for _ in range(3)]
    trips=[]
    free=0
    for start in range(0,76,6):
        end=min(76,start+6)
        pickup=max(free,times[end*8-1])
        delivered=pickup+outbound
        trips.append(dict(wave=start+1,packs=(end-start)*8,pickup=pickup,delivered=delivered,
                          min_lead=delivered-start*60))
        free=delivered+back
    binding=max(trips,key=lambda t:t['min_lead'])
    return dict(lead=binding['min_lead'],wave=binding['wave'],trips=trips)
