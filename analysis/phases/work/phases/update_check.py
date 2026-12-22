"""Check the revised plan from static inputs only. No game controls."""
from guard import S,HERE,check,json
from collections import Counter
V=json.loads((HERE/'v4.json').read_text())

def layout():
    e=V['builds']
    def xy(obj):
        return obj['anchor']['x'],obj['anchor']['y']
    def tiles(obj):
        x,y=xy(obj)
        return {(x+i,y+j) for i in range(3) for j in range(3)}
    arms=[e['762'][i] for i in V['slots']]
    labs=[e[str(k)][0] for k in (519,768,841)]
    machines=e['761']
    # In this plan a regular inserter picks from the direction it faces.
    delta={0:(0,-1),4:(1,0),8:(0,1),12:(-1,0)}
    poles={xy(p) for t in ('517','734','738','764','773') for p in e[t]}
    poles.add(xy(e['762'][8]))
    poles.remove((-12,21)) # moved to clear the belt route
    reachable={(-45,-28)}
    while True:
        more={p for p in poles if any((p[0]-q[0])**2+(p[1]-q[1])**2<=7.5**2 for q in reachable)}
        if more==reachable:break
        reachable=more
    def coverage(targets):
        return any(max(abs(x-u),abs(y-v))<=2 for x,y in targets for u,v in reachable)
    assert len(arms)==len(labs)==len(machines)==3
    for arm,lab,am in zip(arms,labs,machines):
        x,y=xy(arm);dx,dy=delta[arm['direction']]
        assert arm['name']=='inserter' and lab['name']=='lab' and am['name']=='assembling-machine-1'
        assert (x+dx,y+dy) in tiles(am) and (x-dx,y-dy) in tiles(lab)
        assert coverage({(x,y)}) and coverage(tiles(am)) and coverage(tiles(lab))
    print('Three arm paths and possible pole coverage checked. Power and consumption require receipts.')

def review():
    changed={k:(x,y) for k,x,y in V['changed']}
    assert set(changed)=={151,278,358,430}
    revised=[[k,*changed.get(k,(x,y)),ev] for k,x,y,ev in S['fuel']]
    errors,actual,target=check(S['footprints'],revised)
    assert not errors and actual==target
    order=[S['order'][i] for i in V['order']]
    totals={};t=w=0
    for key in order:
        row=S['tech'][key]
        t+=row['count'];w+=row['count']*row['time']
        totals[key]=(t,w)
    assert totals['steel-processing']==(105,900)
    assert totals['logistic-science-pack']==(180,1275)
    assert totals['fast-inserter']==(210,1725)
    assert totals['radar']==(230,1925)
    print('V4 matches all linked coordinates. Research milestones',totals)
    layout()
    rc=S['recipes']
    def bill(item,n):
        if item not in ('inserter','electronic-circuit','electric-mining-drill','automation-science-pack'):
            return Counter({item:n})
        recipe=rc[item]
        assert recipe['count']==1
        return sum((bill(key,count*n) for key,count in recipe['inputs'].items()),Counter())
    bag=Counter({'iron-plate':105,'copper-plate':24,'iron-gear-wheel':60,'copper-cable':208})
    def afford(n):return bill('inserter',3)+bill('electric-mining-drill',n)
    assert afford(7)<=bag and not afford(8)<=bag
    rest=bag-afford(7)
    assert rest==Counter({'iron-plate':8,'copper-plate':24,'iron-gear-wheel':22,'copper-cable':136})
    assert bill('automation-science-pack',18)<=rest
    print('Three inserters + seven drills leave',dict(rest),'before reloading red science.')
    print('Test 18 red inputs in three groups of six without shrinking the wave.')
if __name__=='__main__':review()
