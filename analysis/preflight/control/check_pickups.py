"""Portable validation for the five observed supply failures."""
import importlib.util
import json
from pathlib import Path
root=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location("cost",root.parent/"cost.py")
cost=importlib.util.module_from_spec(spec)
spec.loader.exec_module(cost)
cases=json.loads((root/"pickups.json").read_text())
cost.need([case['run']for case in cases]==['r177','r178','r179','r180','r181'],'missing samples')
for case in cases:
 order=case['order']
 prior=cost.unmet(order,case['records'][-1])
 window=cost.stock_window(order,prior,case['records'])
 if window:prior['observedStock']=window
 estimate=cost.refill(order,prior,case['records'][:-1])
 if estimate:prior['refillIfUnchanged']=estimate
 cost.need(json.loads(json.dumps(prior))==case['expected'],'unexpected draw')
 label=f"{case['run']} at {prior['source'][:2]} last measured {prior['available']} of {prior['request']}"
 if estimate:
  print(label, f"| {estimate['matchingIntervals']} consecutive intervals | {estimate['additionalTicks']/60:.2f}s more if unchanged")
 elif window:print(label, f"| {window['readings']} readings between {window['low']} and {window['high']} | no estimate")
 else:print(label,'| no estimate')
reviews=json.loads((root.parent/'outcomes.json').read_text())
pairs=[b for r in reviews if r['candidate']=='r179' for b in r['pickupBatches'] if b[0]['step']==7231]
cost.need(len(pairs)==2 and pairs[0]==pairs[1],'disagreement between controls')
rows=pairs[0]
cost.need([x['step']for x in rows]==[7231,7232,7237,7238] and all(x['observed']=='done' and x['moved']==82 for x in rows),'missing receipt')
print("r179 collected 328 circuits across four sources before the iron stall. No launch credit.")
