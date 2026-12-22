"""Extract the small portion of version four needed to verify plan changes."""
from freeze_opening import GAME,HERE,sha256,json,ast
from guard import audit_version,S
AGENT=GAME/'learning-v4'/'agent'
def project():
    path=AGENT/'jehor_opening.jsonl'
    assert not audit_version(path)
    files=[path,AGENT/'execute.py',AGENT/'transition.py']
    rows={r['step']:r for r in map(json.loads,path.read_text().splitlines())}
    digests={f.name:sha256(f.read_bytes()).hexdigest() for f in files}
    # A footprint and target projection only. No route code is run.
    changed=[]
    for k,x,y,ev in S['fuel']:
        row=rows[k];p=row['payload']
        assert [i[0] for i in ev]==row['inputs'] and len(ev)==p['count']
        if [x,y]!=[p['entity']['x'],p['entity']['y']]:
            changed.append([k,p['entity']['x'],p['entity']['y']])
    builds={str(k):rows[k]['payload']['entities'] for k in [517,519,733,734,738,739,761,762,764,768,773,841]}
    exe=ast.parse(files[1].read_text())
    f=next(n for n in exe.body if isinstance(n,ast.FunctionDef) and n.name=='expansion_order')
    order=next(ast.literal_eval(n.iter.args[1]) for n in ast.walk(f) if isinstance(n,ast.For) and isinstance(n.iter,ast.Call) and isinstance(n.iter.func,ast.Name) and n.iter.func.id=='zip')
    code=ast.parse(files[2].read_text())
    connect=next(n for n in ast.walk(code) if isinstance(n,ast.FunctionDef) and n.name=='connect_labs')
    slots=next(ast.literal_eval(v.value) for v in ast.walk(connect) if isinstance(v,ast.keyword) and v.arg=='slots')
    result=dict(digests=digests,changed=changed,order=order,builds=builds,slots=slots)
    (HERE/'v4.json').write_text(json.dumps(result,indent=1)+'\n')
    print(changed,order,slots)
if __name__=='__main__':project()
