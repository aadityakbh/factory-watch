"""Small arithmetic tests. No Factorio installation or simulated player required."""
from itertools import product
from pathlib import Path
import json,unittest
from refinery import H,L,G,B,A,HC,LC,plan,fixed_line,reserve_basic

BASE=Path(__file__).resolve().parent
SOURCE=json.loads((BASE/'refinery_inputs.json').read_text())
TARGET=SOURCE['costs']['with_modules']
NONE={H:0,L:0,G:0}
def line(a,h,l,b=0):return {A:a,HC:h,LC:l,B:b}

class RefineryChecks(unittest.TestCase):
    def test_recipes(self):
        table=SOURCE['recipe']
        r={v['recipe']:v for item in [L,G] for v in [table[item],*table[item]['alternatives']]}
        for k,t,i,o in [(B,5,{'crude-oil':100},{G:45}),
                        (A,5,{'crude-oil':100,'water':50},{H:25,L:45,G:55}),
                        (HC,2,{'water':30,H:40},{L:30}),
                        (LC,2,{'water':30,L:30},{G:20})]:
            self.assertEqual((r[k]['time'],r[k]['inputs'],r[k]['outputs']),(t,i,o))

    def test_no_cracking(self):
        v=reserve_basic(TARGET)
        self.assertEqual(v['crafts'],line(1760,0,0,4550))
        self.assertEqual(v['crude'],631000)
        self.assertEqual(v['surplus'],{H:35990,L:0,G:30})
        self.assertEqual(v['process_water'],88000)
        self.assertIsNone(fixed_line(TARGET,{B:80}))

    def test_exact_proof(self):
        # Upper bound on gas for 3,675 refinery batches, even if ALL are advanced.
        n=3675
        h=(25*n-8010)//40
        l=(45*n+30*h-79200)//30
        self.assertEqual((h,l,55*n+20*l),(2096,4968,301485))
        self.assertIsNone(plan(TARGET,limits={A:n,B:0}))
        optimum=plan(TARGET,limits={B:0})
        self.assertEqual(optimum['crafts'],line(3676,2093,4967))
        self.assertEqual(optimum['crude'],367600)
        self.assertEqual(optimum['surplus'],{H:170,L:0,G:0})
        self.assertEqual(optimum['process_water'],395600)
        self.assertEqual(plan(TARGET)['crude'],367600)
        self.assertEqual(plan(SOURCE['costs']['without_modules'])['crude'],403200)

    def test_fixed_deadlines(self):
        for m,goal in [(line(1,0,0,2),10400),(line(3,0,0),9140),(line(3,1,1),7015),
                       (line(3,1,2),6130),(line(6,2,4),3065),(line(11,3,6),1675)]:
            out=fixed_line(TARGET,m)
            self.assertEqual(out['capacity_seconds'],goal)
            self.assertIsNone(plan(TARGET,limits={k:n*((goal-1)//(5 if k in [B,A] else 2)) for k,n in m.items()}))
            self.assertTrue(all(ct<=m[k]*(goal//(5 if k in [B,A] else 2)) for k,ct in out['crafts'].items()))

    def test_real_windows(self):
        # Reconstruct output-equivalent batches from the historical windows.
        for time,a,b,h,l,g in [(240,2,10,2400,4320,26880),(480,5,10,12000,21600,69600),
                               (120,5,45,3000,5400,55200)]:
            q=fixed_line({H:h,L:l,G:g},line(a,0,0,b))
            self.assertEqual(q['capacity_seconds'],time)
            self.assertEqual(q['surplus'],NONE)
        q=fixed_line({H:12000,L:14400,G:31200},line(10,0,2))
        self.assertEqual(q['crafts'],line(480,0,240))
        self.assertEqual(q['capacity_seconds'],240)

    def test_stock_and_blocks(self):
        self.assertEqual(fixed_line(NONE,{})['capacity_seconds'],0)
        self.assertEqual(fixed_line(TARGET,{},stock={k:TARGET[k] for k in NONE})['capacity_seconds'],0)
        self.assertEqual(fixed_line({H:0,L:0,G:2000},line(0,1,1),stock={H:4000})['capacity_seconds'],200)
        self.assertIsNone(fixed_line({H:0,L:0,G:2000},line(0,1,1),stock={H:3999}))
        self.assertIsNone(fixed_line({H:0,L:0,G:20},line(0,0,0),stock={L:30}))
        self.assertEqual(plan({H:0,L:0,G:1},limits={A:0})['crude'],100)
        for bad in [-1,True,1.0,None]:
            with self.assertRaises(ValueError):plan({H:bad,L:0,G:1})
        with self.assertRaises(ValueError):plan({H:0,G:0})
        with self.assertRaises(ValueError):plan(NONE,stock={'typo':1})
        with self.assertRaises(ValueError):fixed_line(NONE,{A:False})
        with self.assertRaises(ValueError):plan(NONE,limits={'unknown':2})

    def test_independent_finite_oracle(self):
        # Enumerate tiny static recipe ledgers, including binding resource and plant caps.
        for cap in (line(3,2,3,2),line(1,0,1,1),line(0,2,2,0)):
            possible=[]
            for a,b,h,l in product(*(range(cap[k]+1) for k in (A,B,HC,LC))):
                possible.append(((a+b,a,l,h),(25*a-40*h,45*a+30*h-30*l,55*a+45*b+20*l)))
            for stock in (NONE,{H:56,L:49,G:1}):
                for goal in product((0,1,26,76),(0,31,46,121),(0,19,56,113,160,311)):
                    demand=dict(zip((H,L,G),goal))
                    need=tuple(demand[k]-stock[k]for k in (H,L,G))
                    valid=[rank for rank,output in possible if all(x>=y for x,y in zip(output,need))]
                    v=plan(demand,stock=stock,limits=cap)
                    if not valid:
                        self.assertIsNone(v)
                    else:
                        c=v['crafts']
                        self.assertEqual((c[A]+c[B],c[A],c[LC],c[HC]),min(valid))

def check():
    result=unittest.TestResult()
    unittest.defaultTestLoader.loadTestsFromTestCase(RefineryChecks).run(result)
    if not result.wasSuccessful():raise AssertionError(result.failures+result.errors)
    print('Refinery tests passed',result.testsRun)
if __name__=='__main__':unittest.main()
