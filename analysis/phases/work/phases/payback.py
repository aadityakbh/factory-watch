"""Closed-form accounting of fixed batches, no game or scheduler interaction.
Only the extra iron reaching a separate set of existing stone furnaces is valued.
"""
from fractions import Fraction as Q
from growth import H, json
def slots(cap,invest):
    # Time each existing iron furnace outside the producer group gets a replacement.
    if type(cap) is not int or cap<0:raise ValueError('nonnegative whole slots required')
    if invest:return [16*i for i in range(1,cap+1)]
    return [max(0,32*(i-7)) for i in range(1,cap+1)]

def plates(cap,t):
    # Extra output of internal reinvestment over immediate external upgrades.
    def gain(invest):return Q(5,16)*sum(max(0,t-k) for k in slots(cap,invest))
    return gain(True)-gain(False)
def check():
    defs=json.loads((H/'growth_inputs.json').read_text())
    assert defs['machines']['steel-furnace']['speed']==2 and defs['machines']['stone-furnace']['speed']==1
    assert defs['recipes']['iron-plate']['time']==3.2
    assert defs['recipes']['stone-brick']['time']==3.2
    assert defs['recipes']['steel-furnace']['inputs']=={'steel-plate':6,'stone-brick':10}
    for n in (7,12,18,23,24,25,26,27,28,32,48):
        end=max(slots(n,False)[-1],slots(n,True)[-1])
        total=plates(n,end)
        assert total==Q(5,16)*(16*(n-7)*(n-6)-8*n*(n+1))
        assert (total>0)==(n>=24)
        print(n,'positions. Difference after 4, 8, 10 min and full deployment',*[float(plates(n,t)) for t in (240,480,600,end)])
    assert plates(23,368+200)==-20
    assert plates(24,480)==0 and plates(24,479)<0 and plates(24,481)>0 and plates(24,544)==30
    assert plates(32,448)==0 and plates(32,447)<0 and plates(32,449)>0
    assert plates(48,448)==0 and plates(48,600)>0
if __name__=='__main__':check()
