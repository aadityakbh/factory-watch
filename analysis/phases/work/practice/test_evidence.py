import unittest
from evidence import before,outcome,receipt_pairs,slot_rows,summarize
class Proof(unittest.TestCase):
 def setUp(self):
  self.run=dict(state='completed',baseline=dict(rockets=0,tick=751,finished=False,continued=False),practice_started_at='2026-12-22T01:00:00Z')
  self.s=dict(tick=811,game_ticks=60,launch_tick=810,rockets=1,finished=True,continued=False,cheat_mode=False,connected=1,speed=1,
              observed_at='2026-12-22T01:00:04Z',wall_seconds=1,practice_wall_seconds=3)
 def test_clock(self):
  x=outcome(self.run,[self.s],4)
  self.assertTrue(x['verified_victory']);self.assertFalse(x['record_eligible'])
  self.assertEqual(x['first_victory_sample_wall'],4);self.assertFalse(x['practice_before_target'])
  self.assertTrue(outcome(self.run,[self.s],5)['practice_before_target'])
  self.assertIsNone(outcome(self.run,[dict(self.s,practice_wall_seconds=None)],5)['practice_before_target'])
 def test_event(self):
  for kwargs in [dict(rockets=0),dict(finished=False),dict(continued=True),dict(launch_tick=751),dict(launch_tick=812),dict(launch_tick=None)]:
   self.assertFalse(outcome(self.run,[dict(self.s,**kwargs)],5)['verified_victory'])
  with self.assertRaises(ValueError):outcome(self.run,[dict(self.s,game_ticks=0)],5)
 def test_pairs(self):
  x=dict(job_id='x',phase='submitted',action='extract',payload=dict(item='iron-plate'))
  f=dict(x,phase='finished',at=self.s['observed_at'],status='completed',results=[dict(ok=True,removed=1,inserted=2,entity='stone-furnace')])
  jobs,meta=receipt_pairs([x,dict(x,job_id='y'),f,f])
  self.assertEqual(len(jobs),1);self.assertEqual(meta['unmatched_submissions'],1)
  self.assertFalse(list(slot_rows(jobs[0]))[0]['ok'])
  self.assertEqual(before(jobs,[self.s],6),[])
  with self.assertRaises(ValueError):receipt_pairs([x,f,dict(f,results=[])])
 def test_mining_salvage(self):
  j=dict(job_id='x',line_number=1,action='mine',payload={'targets':[{}, {},{}]},at='00',status='completed',results=[dict(ok=True,name='crash-site-spaceship-wreck-big-1',items={'iron-plate':3}),dict(ok=True,name='crash-site-spaceship-wreck-medium-3',items={}),dict(ok=True,name='huge-rock',items={'stone':29,'coal':47})])
  z=summarize([j]);self.assertEqual(z['salvaged_iron'],3);self.assertEqual(z['mined']['other_coal'],47);self.assertEqual(z['withdrawals'],{})
 def test_batch(self):
  q=dict(name='stone-furnace',anchor=dict(x=2,y=-1),direction=4)
  ok=dict(ok=True,name='stone-furnace',requested_anchor=q['anchor'],actual_center=dict(x=3,y=0),direction=12)
  j=dict(job_id='x',line_number=1,action='build',payload={'entities':[q,q,q]},at='00',status='completed',results=[ok,dict(ok=False)])
  z=summarize([j]);self.assertEqual(z['requested']['build'],3);self.assertEqual(z['successful_slots']['build'],1);self.assertEqual(z['directions_differ'],1)
if __name__=='__main__':unittest.main()
