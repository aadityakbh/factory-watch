import csv,json,unittest
from pathlib import Path
from parity import locations
ROOT=Path(__file__).resolve().parent
class Checkpoints(unittest.TestCase):
    def setUp(self):
        self.lanes={}
        for n in (105,106):
            with (ROOT/f'parity_{n}.csv').open() as f:
                self.lanes[n]={int(row['minute']):row for row in csv.DictReader(f)}
    def test_references(self):
        for n in self.lanes:
            for m,r in self.lanes[n].items():
                if r['sample_status']!='observed':continue
                self.assertLessEqual(float(r['game_seconds']),60*m)
                if m%2:self.assertEqual(r['record_made_iron-plate'],'')
                self.assertLessEqual(int(r['same_item_and_center']),min(int(r['requested_unique_sites']),int(r['estimated_standing'])))
        self.assertEqual(self.lanes[105][2]['estimated_standing'],'20')
        self.assertEqual(self.lanes[105][2]['same_item_and_center'],'18')
        self.assertEqual(self.lanes[105][3]['first_missing_request'],'1429')
        self.assertEqual(self.lanes[106][2]['same_item_and_center'],'6')
    def test_samples(self):
        for n in self.lanes:
            raw=json.loads((ROOT/f'test{n}_first_six.json').read_bytes())
            r=self.lanes[n][6]
            self.assertEqual(raw['reference_checks'][raw['reference']]['counts']['matched_sites'],int(r['same_item_and_center']))
            for expected in raw['checkpoints'][:3]:
                row=self.lanes[n][expected['minute']]
                self.assertEqual(expected['iron'],int(row['made_iron-plate']))
                self.assertEqual(expected['copper'],int(row['made_copper-plate']))
    def test_transition(self):
        for n,red,actual,human in ((105,27,3,23),(106,0,1,15)):
            r=self.lanes[n][12]
            self.assertEqual(int(r['used_automation-science-pack']),red)
            self.assertEqual(int(r['made_lab']),actual)
            self.assertEqual(int(r['made_electric-mining-drill']),0)
            self.assertEqual(int(r['record_made_electric-mining-drill']),human)
    def test_removal(self):
        ctx=dict(job_id='x',line_number=1,at='x',status='completed')
        site={'name':'stone-furnace','anchor':{'x':0,'y':0}}
        pos={'x':1,'y':1}
        a=dict(ctx,action='build',payload=dict(entities=[site]),results=[dict(ok=True,name=site['name'],requested_anchor=site['anchor'],actual_center=pos)])
        b=dict(ctx,action='mine',payload=dict(targets=[pos]),results=[dict(ok=True,name=site['name'],entity=dict(center=pos))])
        self.assertEqual(len(locations([a])[0]),1)
        self.assertEqual(len(locations([a,b])[0]),0)
if __name__=='__main__':unittest.main()
