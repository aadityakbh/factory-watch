"""Offline tests. Run python3 -B -m unittest -v test_opening_validator from this folder."""
from copy import deepcopy
from pathlib import Path
import unittest, json, bisect
from opening_validator import check_opening
D=Path(__file__).resolve().parent
records={r['player'].lower():r for r in json.loads((D.parents[1]/'outputs/Burner evidence.json').read_text())['runs']}
B='burner-mining-drill'
F='stone-furnace'

def job(idx,action,*results,payload=None,**extra):
    j=dict(job_id=str(idx),phase='finished',status='completed',action=action,results=list(results),payload=payload or {})
    j.update(extra)
    return j

def build(kind,x,y,direction):
    w=1 if 'chest' in kind else 2
    u=x-w/2;v=y-w/2
    return dict(ok=True,name=kind,actual_center=dict(x=x,y=y),direction=direction,placed_with_item=kind,
        occupied_tiles=dict(min_x=u,min_y=v,max_x=u+w-1,max_y=v+w-1,width=w,height=w))

def inputs(name,final=False):
    jobs=[]
    for i,s in enumerate(records[name]['structures']):
        x,y,k=s['x'],s['y'],s['name'];requests=s['requests']
        t,d,p=requests[0]
        if final:d=requests[-1][1]
        jobs.append(job(i,'build',build(k,x,y,d if k==B else 0),opening_tick=t))
        if not final and d!=requests[-1][1]:
            for q,new in enumerate([8,12,0]):
                jobs.append(job('turn'+str(q),'rotate',dict(ok=True,x=x-1,y=y-1,name=B,direction=new),
                                opening_tick=requests[-1][0]+q))
    return sorted(jobs,key=lambda j:j['opening_tick'])

def transfer(idx,kind,item,count,entity,x,y):
    return job(idx,kind,dict(ok=True,inserted=count,removed=count,entity=entity),
               payload=dict(item=item,count='all' if kind=='extract' else count,entity=dict(x=x,y=y)))

def old_pair():
    return job(1,'build',build(F,-24,29,0),build(B,-22,29,12))

class ReceiptTests(unittest.TestCase):
    def test_complete_requests(self):
        for name,sites,drills,iron_cu,coal in [('jehor',59,38,20,14),('zaspar',77,52,24,24)]:
            jobs=inputs(name);before=deepcopy(jobs)
            out=check_opening(name,jobs);c=out['counts'];json.dumps(out,allow_nan=False)
            self.assertEqual(jobs,before)
            self.assertEqual(out,check_opening(name,jobs))
            for k in ('matched_sites','present_sites'):self.assertEqual(c[k],sites)
            for k in ('matched_drills','initial_facing','final_facing'):self.assertEqual(c[k],drills)
            self.assertEqual(c['connected_pairs'],iron_cu)
            self.assertEqual(c['stone_links'],4)
            self.assertEqual(c['coal_links'],coal)
            self.assertEqual(out['order']['matching_prefix'],sites)
            self.assertEqual(out['order']['inversions'],0)
            self.assertTrue(all(x['order_matches'] for x in out['pairs']))
            self.assertEqual(c['plate_items'],0)
            self.assertEqual(c['fuel_items'],0)
            for s,ref in zip(out['sites'],records[name]['structures']):
                for key in ('x','y','name','target','role','requests'):self.assertEqual(s[key],ref[key])
            if name=='zaspar':
                turn=out['turns'][0]
                self.assertTrue(turn['observed'])
                self.assertEqual(turn['via'],'rotate')
                self.assertEqual([d['direction'] for d in turn['changes']],[4,8,12,0])

    def test_direct_final_not_turn(self):
        out=check_opening('zaspar',inputs('zaspar',final=True))
        self.assertEqual((out['counts']['initial_facing'],out['counts']['final_facing']),(51,52))
        self.assertFalse(out['turns'][0]['observed'])
        a=check_opening('zaspar',[job(1,'build',build(B,-63,-84,4)),job(2,'build',build(B,-63,-84,0))])
        self.assertEqual(a['turns'][0]['via'],'build')
        self.assertEqual(a['counts']['matched_sites'],1)

    def test_order_and_direction(self):
        j=old_pair();j['results'].reverse();j['results'][0]['direction']=4
        a=check_opening('jehor',[j])
        self.assertEqual(a['order']['inversions'],1)
        self.assertEqual(a['order']['matching_prefix'],0)
        self.assertEqual(a['counts']['connected_pairs'],0)
        self.assertFalse(a['pairs'][0]['order_matches'])
        rotated=job(2,'rotate',dict(ok=True,name=B,x=-23,y=28,direction=12))
        a=check_opening('jehor',[j,rotated])
        self.assertEqual(a['counts']['connected_pairs'],1)
        self.assertEqual(a['counts']['initial_facing'],0)
        self.assertEqual(a['counts']['final_facing'],1)

    def test_receipt_quality(self):
        for j in [dict(old_pair(),phase='submitted'),dict(old_pair(),status='cancelled'),
                  dict(old_pair(),job_id=None),dict(old_pair(),error='timeout'),dict(old_pair(),status=None),
                  dict(old_pair(),opening_tick=21600)]:
            self.assertEqual(check_opening('jehor',[j])['counts']['matched_sites'],0)
        unconfirmed=job(1,'build',None,{},dict(ok=False,name=F,actual_center=dict(x=-24,y=29)),
                     dict(ok=True,name=B,requested_anchor=dict(x=-23,y=28),direction=12),
                     build(B,-23,28,12),dict(build(B,-22,29,12),occupied_tiles={}),
                     dict(build(F,-24,29,0),ok=1),build('steel-furnace',-24,29,0))
        self.assertEqual(check_opening('jehor',[unconfirmed])['counts']['matched_sites'],0)
        partial=old_pair();partial['results'][0]['ok']=False
        a=check_opening('jehor',[partial])
        self.assertEqual(a['counts']['matched_sites'],1)
        self.assertEqual(a['counts']['connected_pairs'],0)
        u=old_pair();del u['results'][1]['direction']
        self.assertEqual(check_opening('jehor',[u])['counts']['connected_pairs'],0)
        self.assertEqual(check_opening('jehor',[old_pair(),dict(old_pair(),opening_tick=25000)])['counts']['matched_sites'],0)

    def test_live_membership_and_transfers(self):
        j=old_pair()
        fuel=transfer(2,'insert','coal',4,B,-23,28)
        fuel2=transfer(3,'insert','wood',2,F,-24,29)
        plate=transfer(4,'extract','iron-plate',7,F,-25,28)
        bad=transfer(5,'extract','iron-plate',8,F,-24,28)
        bad['results'][0]['removed']=12
        cancelled=transfer(6,'insert','coal',12,F,-24,28)
        cancelled['results'][0]['ok']=False
        inconsistent=transfer(12,'insert','coal',5,F,-24,28)
        inconsistent['payload']['count']=8
        rows=[j,fuel,fuel2,plate,plate,bad,cancelled,inconsistent,transfer(7,'extract','iron-plate',5,B,-22,29),
              transfer(8,'extract','copper-plate',10,F,-24,28),transfer(9,'extract','iron-plate',5,F,-24.3,28)]
        a=check_opening('jehor',rows)
        self.assertEqual(a['counts']['fuel_items'],6)
        self.assertEqual(a['counts']['connected_plate_items'],7)
        self.assertEqual(a['counts']['plate_items'],7)
        self.assertEqual(len(a['transfers']),3)
        self.assertEqual(a['scope']['ignored']['repeated_job'],1)
        for remove in (job(10,'mine',dict(ok=True,name=F,entity=dict(name=F,center=dict(x=-24,y=29)))),
                       job(10,'build',build('steel-furnace',-24,29,0))):
            out=check_opening('jehor',rows+[remove,transfer(11,'extract','iron-plate',9,F,-25,29)])
            self.assertEqual(out['counts']['matched_sites'],2)
            self.assertEqual(out['counts']['present_sites'],1)
            self.assertEqual(out['counts']['connected_pairs'],0)
            self.assertEqual(out['counts']['plate_items'],7)

    def test_test30_different_map(self):
        paths=list((D.parents[2]/'how-does-one-win-on-factorio/work/race/test30/runs').glob('*/jobs.jsonl'))
        if not paths: self.skipTest('The separate Test 30 archive is absent')
        p,=paths
        with p.open()as f:jobs=[j for j in map(json.loads,f) if j['phase']=='finished']
        with (p.parent/'telemetry.jsonl').open() as f:samples=list(map(json.loads,f))
        stamps=[q['observed_at']for q in samples]
        timed=[]
        for j in jobs:
            i=bisect.bisect_left(stamps,j['at'])
            if i<len(samples):timed.append(dict(j,opening_tick=samples[i]['game_ticks']))
        early=[j for j in timed if j['opening_tick']<21600]
        builds=[r for j in early if j['action']=='build'for r in j['results']if r.get('ok')is True]
        self.assertGreater(len(builds),0)
        for name in ('jehor','zaspar'):
            a=check_opening(name,timed)
            self.assertEqual(a['counts']['matched_sites'],0)
            self.assertEqual(a['counts']['connected_pairs'],0)
            self.assertEqual(a['transfers'],[])
            print(name,'Test30 finished, bounded, built, matched, unbounded matches',len(jobs),len(early),
                  len(builds),a['counts']['matched_sites'],check_opening(name,jobs)['counts']['matched_sites'])

if __name__=='__main__':unittest.main(verbosity=2)
