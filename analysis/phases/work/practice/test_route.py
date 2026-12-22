import unittest
from evidence import slot_rows,receipt_pairs
from route_receipts import key,join

class Joined(unittest.TestCase):
    def case(self, ids, action, plan, payload, result, change=None, route=None):
        guide=[dict(input_no=i,record_tick=i+1,action=action,payload=q) for i,q in zip(ids,plan)]
        route=route or {i:dict(input_no=i,tick=i+1) for i in ids}
        link=dict(job_id='receipt',inputs=ids,action=action,attempt=1,stage='submitted')
        j=dict(phase='submitted',job_id='receipt',action=action,payload=payload,
            idempotency_key=key(ids,action,payload,1))
        f=dict(j,phase='finished',status='completed',at='2026-12-22T00:00:00Z',results=result)
        finished=dict(link,stage='finished',results=result,ok=True,status=f['status'])
        if change:change(j,f,finished,guide)
        jobs,_=receipt_pairs([j,f])
        return join(guide,route,[link,finished],jobs,slot_rows)
    def test_group(self):
        p=dict(item='coal',entity=dict(x=0,y=0),count=1)
        def run(n,change=None):
            return self.case([7,8],'insert',[p,p],dict(p,count=2),[dict(ok=True,inserted=n,removed=n)],change)
        self.assertEqual(run(2)[0]['distinct_confirmed_inputs'],2)
        for n in (0,1,3):
            self.assertEqual(run(n)[0]['distinct_confirmed_inputs'],0)
        def mutate(j,f,l,g):l['results']=[]
        self.assertTrue(run(2,mutate)[0]['issues'])
        def changed_key(j,f,l,g):j['idempotency_key']=f['idempotency_key']='changed'
        self.assertTrue(run(2,changed_key)[0]['issues'])
        def changed_count(j,f,l,g):g[0]['payload']=dict(p,count=23)
        self.assertEqual(run(2,changed_count)[0]['distinct_confirmed_inputs'],0)
    def test_build(self):
        q=[dict(name='burner-mining-drill',anchor=dict(x=1,y=y),direction=12) for y in (3,5)]
        position={n:dict(action='build',subject=q[0]['name'],tick=n+1,x=2,y=y,direction='12') for n,y in ((17,4),(21,6))}
        result=[dict(ok=True,name=p['name'],requested_anchor=p['anchor'],actual_center=dict(x=2,y=p['anchor']['y']+1),direction=12) for p in q]
        def run():
            return self.case([17,21],'build',[dict(entities=[p]) for p in q],dict(entities=q),result,route=position)
        stats,d=run()
        self.assertEqual(stats['distinct_confirmed_inputs'],2)
        self.assertEqual(d[1]['inputs'],[21])
        result[1]['direction']=0
        self.assertEqual(run()[0]['distinct_confirmed_inputs'],1)
        self.assertTrue(run()[1][1]['site_confirmed'])
        result[0]['actual_center']['x']=3
        self.assertFalse(run()[1][0]['site_confirmed'])
        result[1]=dict(ok=False,error='missing_item')
        self.assertEqual(run()[1][1]['error'],'missing_item')
    def test_missing_and_recovery(self):
        stats,out=join([dict(input_no=1,record_tick=0)],{},[dict(inputs=[1],stage='unissued')],[],slot_rows)
        self.assertEqual(stats['guide_inputs_outside_route'],[1])
        self.assertEqual(stats['distinct_confirmed_inputs'],0)
        self.assertEqual(out[0]['match'],'unissued')
        s,d=self.case([],'extract',[],dict(count='all',item='iron-plate'),[dict(ok=True,inserted=1,removed=1)])
        self.assertEqual(d[0]['match'],'recovery')
        self.assertEqual(s['distinct_confirmed_inputs'],0)
    def test_quantity(self):
        q={'item':'stone-furnace','count':'max'}
        def mode(j,f,l,g):g[0].update(confidence='hole',driver_can_resolve='craft-max')
        def run(n):return self.case([155],'craft',[q],dict(q,count=6),[dict(ok=True,recipe=q['item'],queued=n)],mode)
        self.assertEqual(run(6)[1][0]['match'],'variable quantity')
        self.assertFalse(run(2)[1][0]['guide_confirmed'])
if __name__=='__main__':unittest.main()
