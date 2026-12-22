"""Base 2.1.28 crude, water and refinery budget. No game connection.

Pass finish_materials(... )['inputs'], or another aggregate three-fluid bill.
Supply only immediately usable uncommitted fluid stock, rounded down. Floor times
assume clean powered machines on fixed recipes. Travel, startup, piping, buffers,
power, unrelated consumers and sequence constraints can make real delivery later.
No productivity, coal liquefaction, recycling or alternative solid fuel recipes.
"""
from collections.abc import Mapping

H,L,G='heavy-oil','light-oil','petroleum-gas'
FLUIDS=(H,L,G)
B,A,HC,LC='basic-oil-processing','advanced-oil-processing','heavy-oil-cracking','light-oil-cracking'
SECONDS={B:5,A:5,HC:2,LC:2}

def _nat(x):
    if type(x) is not int or x<0:
        raise ValueError('Need a nonnegative whole count')
    return x

def _validated(source,keys,*,complete=False,extra=False):
    if not isinstance(source,Mapping):raise ValueError('A mapping is required')
    if complete and set(keys)-set(source):raise ValueError('Incomplete request')
    if not extra and set(source)-set(keys):raise ValueError('Unexpected key')
    return {i:_nat(source.get(i,0)) for i in keys}

def _ceil(n,d):
    return max(0,-(-n//d))

def _need(bill,free):
    costs=_validated(bill,FLUIDS,complete=True,extra=True)
    ready=_validated({} if free is None else free,FLUIDS)
    return {k:costs[k]-ready[k] for k in FLUIDS}

def _result(n,a,b,hc,lc):
    made={H:25*a-40*hc,L:45*a+30*hc-30*lc,G:55*a+45*b+20*lc}
    spill={k:made[k]-n[k] for k in FLUIDS}
    if min(spill.values())<0:raise ArithmeticError('Insufficient flow')
    return dict(net_need=n,crafts={B:b,A:a,HC:hc,LC:lc},net_output=made,surplus=spill,
                crude=100*(a+b),process_water=50*a+30*(hc+lc))

def _least(upper,predicate):
    if not predicate(upper):return None
    lo,hi=0,upper
    while lo<hi:
        mid=(lo+hi)//2
        if predicate(mid):hi=mid
        else:lo=mid+1
    return lo

def _candidate(n,cap,count):
    # At a fixed refinery budget every additional advanced batch displaces
    # at most one basic one, so gas rises by at least 10. Both oil yields
    # increase too. Use just enough cracking and leave the required oil intact.
    def split(a):
        b=min(cap[B],count-a)
        lc=_ceil(n[G]-55*a-45*b,20)
        hc=_ceil(n[L]+30*lc-45*a,30)
        if lc>cap[LC] or hc>cap[HC] or 25*a-40*hc<n[H]:return None
        b=_ceil(n[G]-55*a-20*lc,45)
        return a,b,hc,lc
    a=_least(min(cap[A],count),lambda x:split(x) is not None)
    return None if a is None else split(a)

def plan(bill,*,stock=None,limits=None):
    """Minimize crude, then advanced cycles at that cost, within craft limits.

    limits is an optional map of recipe IDs to maximum whole crafts. An omitted
    recipe has no cap. Return None if infeasible. Water and sink capacity are
    reported separately, not minimized. Extra input keys such as iron are
    ignored. Stock must be dedicated to this bill, without double counting.
    Surplus stock can be cracked. Negative net output means stock drawn down.
    """
    n=_need(bill,stock)
    # A conservative finite bound even if all gas must come from light cracking.
    j=_ceil(n[G],20)
    bound=_ceil(n[H],25)+_ceil(n[L]+30*j,45)+_ceil(n[G],45)+2
    cap={B:bound,A:bound,HC:_ceil(n[L]+30*j,30),LC:j}
    if limits is not None:
        if not isinstance(limits,Mapping) or set(limits)-set(SECONDS):raise ValueError('Bad recipe cap')
        for item,c in limits.items():cap[item]=min(_nat(c),cap[item])
    upper=cap[A]+cap[B]
    count=_least(upper,lambda x:_candidate(n,cap,x) is not None)
    if count is None:return None
    return _result(n,*_candidate(n,cap,count))

def reserve_basic(bill,*,stock=None):
    """Use the fewest advanced cycles that meet heavy and light demand without cracking."""
    n=_need(bill,stock)
    a=max(_ceil(n[H],25),_ceil(n[L],45))
    return _result(n,a,_ceil(n[G]-55*a,45),0,0)

def fixed_line(bill,machines,*,stock=None):
    """Return the earliest whole second of aggregate capacity on fixed recipes.

    Counts must describe distinct machines. No upstream/downstream ordering,
    fluid delivery or backpressure is simulated. None means no finite solution
    using these recipes. For practical routing inspect actual saturation.
    """
    m=_validated(machines,SECONDS)
    disabled={k:0 for k in SECONDS if not m[k]}
    unrestricted=plan(bill,stock=stock,limits=disabled)
    if unrestricted is None:return None
    def limits(t):return {k:m[k]*(t//s) for k,s in SECONDS.items()}
    def feasible(t):
        c=limits(t)
        return _candidate(unrestricted['net_need'],c,c[B]+c[A]) is not None
    bound=max(SECONDS[k]*_ceil(q,m[k]) for k,q in unrestricted['crafts'].items() if m[k]) if any(m.values()) else 0
    t=_least(bound,feasible)
    if t is None:raise ArithmeticError('Inconsistent capacity bound')
    return dict(plan(bill,stock=stock,limits=limits(t)),capacity_seconds=t)
