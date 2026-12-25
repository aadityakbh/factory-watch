"""Offline evidence only. Run python3 -IB verify.py after extracting this archive."""
import hashlib,json,runpy,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
AUDIT='58c23599c09810c258151be1d286db5b7099276c20a7608b6be39c4375044832'
PRIOR='112d9e489dec11c37c1a41a30a6b4f3f5cc0c3de0a8f54e3ae2bce3bd1d362b9'
PROOF='6d32f7ef3d3c26d178aa562c37fc5b401a39afd8fd60b93d39085eddf1b5173f'
PINS='07838cc80b2437b46560df7c281e910920eb5071efd2e4d7626a2db984772e50'
ROUTE='7e72778b90fbd5268339ba6ccf348b82d02573e3ed9df6d4db9ddc791fb8d35f'
OLDER='c6a58d325d48eeac046f8b1e495fef3628577ea2a1ecb810d3a8d1796d75d2ca'
WORLD='22f2086b5d601eaec14195372d45922cfb199f8db8c60c9b54a6d7b99ba98c94'
N=5604;M=5692;LAST=313521;HOLD=319560;O='profile/script-output/'
EVIDENCE=('plan.jsonl','before.json','exit.json')
LOGS=('decision.txt','route.jsonl','orders12.jsonl','paid12.jsonl','tech11.jsonl','mined16.jsonl',
      'priority20.jsonl','proof20.jsonl','proof19.jsonl','slide20.json','checkpointCoal.json')
PREFIX=('plan.jsonl','decision.txt','route.jsonl','orders12.jsonl','paid12.jsonl','tech11.jsonl','proof19.jsonl')
def need(v,msg):
    if not v:raise ValueError(str(msg))
def read(f):return json.loads(f.read_bytes())
def sha(f):
    h=hashlib.sha256()
    with f.open('rb')as stream:
        for block in iter(lambda:stream.read(1048576),b''):h.update(block)
    return h.hexdigest()
def prefix(f,count):
    h=hashlib.sha256()
    with f.open('rb')as stream:
        for _ in range(count):
            line=stream.readline()
            need(line.endswith(b'\n'),'short prefix '+f.name)
            h.update(line)
        more=stream.readline()
    return h.hexdigest(),more
def original(a,prior):
    need(prior['verified']is True and prior['prefixVerified']is True and prior['orders']==N and prior['rawTick']==HOLD
        and prior['observationTicks']==HOLD-LAST and prior['plan']==OLDER and prior['newChecks']==['s20.01','s20.02','s20.03'],'prior identity')
    need(a['verified']is True and a['prefixVerified']is True and a['orders']==M and a['plan']==ROUTE and
        a['prior']=='link18' and a['priorSHA']==PRIOR and a['prefixSHA']==OLDER and a['prefix']==prior['prefix']
        and a['coal20']==prior['coal20']and a['receiptReview']==prior['receiptReview'],'continuity')
    for v in (a,prior):
        need(v['seed']==4226423258 and v['slide']==20 and v['credit']is False and v['win']is False and v['mode']=='test'
            and v['hashes']['copy.zip']==WORLD and v['hashes']['plan.jsonl']==v['plan'],'map or scope')
    hand=a['handoff']
    need((hand['steps'],hand['throughTick'],hand['hold'],hand['heldTicks'],hand['decisions'])==
         (N,LAST,HOLD,HOLD-LAST,LAST-750),'boundary')
def match(f,count,digest,fallback=None):
    got,more=prefix(f,count)
    if got!=digest:
        need(fallback is not None and sha(fallback)==digest,'prefix hash '+f.name)
        with f.open('rb')as b,fallback.open('rb')as a:
            for _ in range(count):
                left=a.readline();right=b.readline()
                need(left.endswith(b'\n')and json.loads(left)==json.loads(right),'changed prefix '+f.name)
            need(not a.read(1),'missed prefix rows')
    if more and f.name not in ('plan.jsonl','decision.txt'):
        row=json.loads(more);need(row.get('raw_tick',row.get('tick'))>HOLD,'record during hold '+f.name)
def decisions(path,done,pos):
    seq=0;count=0
    with path.open('rb')as f:
        for t,line in enumerate(f,751):
            v=line.split();need(line.endswith(b'\n')and len(v)==7 and int(v[0])==t-751 and int(v[1])==seq and seq<M,('decision',t))
            x,y=float(v[4]),float(v[5]);amount=int(v[6])
            if LAST<t<=HOLD:
                need(v[2]==b'prior_coal_wait' and int(v[3])==-1 and amount==0 and seq==N and
                    (x,y)==(pos['x']*256,pos['y']*256),('hold',t))
            end=done[seq];need(t<=end['raw_tick'],('missed action',seq))
            if t==end['raw_tick']:
                p=end['position']
                need((x,y)==(p['x']*256,p['y']*256)and amount==end.get('moved',0)
                    and v[2].decode()==(end.get('why')or 'done'),('action receipt',seq))
                seq+=1
            count+=1
    need(seq==M and count==done[-1]['raw_tick']-750,'incomplete decision sequence')
def verify(files,expected):
    need(__debug__ and len(expected)==64 and sha(files['audit.json'])==expected,'audit pin')
    need(sha(files['prior.json'])==PRIOR and sha(files['grenade_proof.py'])==PROOF and sha(files['verified.json'])==PINS,'frozen inputs')
    a=read(files['audit.json']);prior=read(files['prior.json']);original(a,prior)
    manifest=read(files['verified.json']);fixed=dict(manifest)
    fixed['resume/capture/grenade20/verified.json']=PINS
    need(fixed==a['readers'] and fixed['resume/s20next/grenade_proof.py']==PROOF and fixed['live/link18-audit.json']==PRIOR,'reader pins')
    for k in EVIDENCE+LOGS:
        need(sha(files[k])==a['hashes'][(''if k in EVIDENCE else O)+k],k)
    for k in ('mined16.jsonl','priority20.jsonl','proof20.jsonl'):
        need(sha(files[k])==prior['hashes'][O+k],'old stream '+k)
    for k in PREFIX:
        count=N if k=='plan.jsonl'else LAST-750 if k=='decision.txt'else a['handoff']['matchedRows'][k]
        priorhash=prior['hashes'][(''if k=='plan.jsonl'else O)+k]
        match(files[k],count,priorhash,files.get('prior/'+k)if k in ('paid12.jsonl','orders12.jsonl','proof19.jsonl','tech11.jsonl')else None)
    before=read(files['before.json']);rc=read(files['exit.json'])
    need(rc['exit']==0 and rc['reason']=='exit' and before['credit']is False and before['mode']=='test'
        and before['target']==350000 and before['seed']==4226423258 and before['source']==WORLD
        and before['sha']==ROUTE and before['orders']==M and before['last']==M-1 and before['prefix']==OLDER and before['prior']==PRIOR
        and before['grenadeReader']==PROOF and before['stage']==fixed['resume/capture/grenade20/grenade_stage.py'],'native close')
    need(sha(files['prior/slide20.json'])==prior['hashes'][O+'slide20.json'],'old state')
    old=read(files['prior/slide20.json']);handoff=read(files['checkpointCoal.json'])
    need(handoff=={k:v for k,v in old.items()if k not in ('plan','slide','state','reason','inert')} and
        (handoff['step'],handoff['completed'],handoff['lastOrder'],handoff['tick'])==(N-1,N,LAST,HOLD),'state mismatch')
    z=read(files['slide20.json'])
    need(z['tick']==a['rawTick']and z['step']==M-1 and z['slide']==20 and z['reason']=='grenade observation complete'
         and z['tick']-z['lastOrder']==a['observationTicks'] and z['tick']%60==0 and z['second']['finished']==48,'terminal')
    reader=runpy.run_path(str(files['grenade_proof.py']))
    q=list(reader['rows'](files['plan.jsonl']));done=[]
    for d in reader['rows'](files['route.jsonl']):
        i=len(done)
        need(i<M and d['event']in ('done','wait') and d['step']==d['source_step']==q[i]['step']==i and q[i]['accepted']is True and
            q[i]['action']==d['action'] and d['raw_tick']==d['tick']+751,'order '+str(i))
        if d['event']=='done':done.append(d)
    need(len(done)==len(q)==M,'incomplete route')
    decisions(files['decision.txt'],done,handoff['position'])
    facts=reader['verify'](q,done,files['route.jsonl'].parent,z)
    need(json.loads(json.dumps(facts))==a['grenade20'] and facts['newChecks']==a['newChecks'] and len(facts['newChecks'])>0
        and set(facts['newChecks'])<=set('s20.%02d'%i for i in range(4,8)),'physical observations disagree')
    print('Verified 5,604 prior orders and 6,039 waiting ticks. All 5,692 orders completed. Practice only.')
    for i in range(4,8):
        key='s20.%02d'%i
        print(key,facts['messages'].get(key,'Open. No credit.'))
    return facts
if __name__=='__main__':
    verify({str(f.relative_to(HERE)):f for f in HERE.rglob('*')if f.is_file()},AUDIT)
