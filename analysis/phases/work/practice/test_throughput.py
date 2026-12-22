"""Validate the delivered tables without a running engine or the source attempts."""
import csv, unittest
from pathlib import Path
from throughput import interpolate, span, merged

def read(table):
    with Path(__file__).with_name(table+'.csv').open(newline='') as f:
        return list(csv.DictReader(f))

class Timing(unittest.TestCase):
    def test_bounds(self):
        t,g=[0,5,10],[0,300,600]
        self.assertEqual(interpolate(t,g,10),600)
        self.assertEqual(span(t,g,0,10)[:2],(0,600))
        self.assertEqual(span(t,g,2,6),(120,360,0,600))
        for x in (-1,11):
            with self.assertRaises(ValueError):
                interpolate(t,g,x)
    def test_overlaps(self):
        self.assertEqual(merged([(8,10),(0,4),(1,5),(1,3)]),7)
        self.assertEqual(merged([]),0)
    def test_jobs(self):
        all_jobs,totals=read('durations'),read('throughput')
        for lane,count,builds,slots in [('105',1416,83,421),('106',1773,160,261)]:
            rows=[r for r in all_jobs if r['lane']==lane]
            self.assertEqual(len(rows),count)
            self.assertEqual(len(set(r['job'] for r in rows)),count)
            for r in rows:
                duration=float(r['elapsed_ticks_est'])
                self.assertLessEqual(float(r['elapsed_ticks_lower'])-.0001,duration)
                self.assertLessEqual(duration,float(r['elapsed_ticks_upper'])+.0001)
                self.assertAlmostEqual(float(r['finished_tick_est'])-float(r['issued_tick_est']),duration,delta=.0002)
                if not int(r['record_input_count']):
                    self.assertEqual(r['record_prior_gap_ticks'],'')
            for row in (r for r in totals if r['lane']==lane):
                jobs=[r for r in rows if r['action']==row['action']]
                self.assertEqual(len(jobs),int(row['finished_by_cutoff']))
                self.assertEqual(sum(int(r['results']) for r in jobs),int(row['result_slots']))
                self.assertEqual(sum(int(r['failed_slots']) for r in jobs),int(row['failed_slots']))
                self.assertAlmostEqual(sum(int(r['walk_ticks']) for r in jobs)/60,float(row['walk_s_reported']),delta=.006)
                if row['action']=='build':
                    self.assertEqual((len(jobs),int(row['result_slots'])),(builds,slots))
    def test_progress(self):
        data=read('pace')
        for lane,count,last,seconds in [('105',1416,'14096',831.283),('106',1773,'9245',649.417)]:
            rows=[r for r in data if r['lane']==lane]
            self.assertEqual([int(r['minute']) for r in rows],list(range(1,21)))
            self.assertEqual(sum(int(r['jobs_finished']) for r in rows),count)
            for r in rows:
                self.assertAlmostEqual(float(r['estimated_seconds_with_jobs'])+float(r['estimated_seconds_without_jobs']),60,delta=.0011)
                self.assertAlmostEqual(float(r['record_position_s'])/(60*int(r['minute'])),float(r['record_seconds_per_game_second_cumulative']),delta=.00006)
            self.assertEqual((rows[-1]['last_confirmed_nonresearch_inputs'],float(rows[-1]['record_position_s'])),(last,seconds))

if __name__=='__main__':
    unittest.main()
