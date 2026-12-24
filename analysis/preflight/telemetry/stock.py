"""Exact observations from one completed Guide attempt. No interpolation or forecasts.
Keys are request x, y, entity, item. Missing key = unavailable, never zero.
"""
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

ACTOR='9ddf8ef9d2ea7410aac66824a45ba9d7cf2dbc5bf94f445f68afcff071385aa3'
START='22f2086b5d601eaec14195372d45922cfb199f8db8c60c9b54a6d7b99ba98c94'
DRIVERS={'88e7eb5483916eed239c7bc7d673a63c6cbfe5a273a25f51d013b96f90350ba3',
         '1443199caf8ab8b65e38029ceb87941eaee1e6a69cf4d9c82d0e3f8774fb5123'}
MOD='mods/one-engineer_1.0.0/'
ERR=(OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, OverflowError)
def require(v):
    if not v:raise ValueError("unverified observation")
def integer(n):
    return type(n) is int and n>=0
def blob(p,cap=1048576):
    require(p.resolve()==p and p.is_file() and 0<p.stat().st_size<=cap)
    return p.read_bytes()
def stamp(p):
    return sha256(blob(p)).hexdigest()
def frames(path,cap):
    require(path.resolve()==path and path.is_file() and path.stat().st_size<=cap)
    with path.open('rb') as fp:
        for line in fp:
            require(line.endswith(b'\n') and len(line)<262144)
            yield line

def contents(items):
    if items=={}:return {}
    require(type(items) is list and items)
    got={}
    for slot in items:
        name,n=slot['name'],slot['count']
        require(isinstance(name,str) and name and name not in got and integer(n) and n>0 and slot['quality']=='normal')
        got[name]=n
    return got

def wait_count(row,request):
    """The blocked event repeats oldwhy without resampling. Only wait is fresh."""
    if row['event']!='wait' or row['action']!='extract':return None
    item=request['item']; why=row.get('why','')
    if why=='source_empty:'+item:return 0
    m=re.fullmatch('short:'+re.escape(item)+r':(\d+)/(\d+)',why)
    if not m:return None
    have,due=map(int,m.groups())
    if 0<have<due and integer(request['count']) and due==request['count'] and not row.get('moved'):return have
    return None

def samples(path,kind,stop,targets):
    last=0
    for line in frames(path,8<<20):
        row=json.loads(line)
        tick=row['tick']
        require(integer(tick) and last<tick<=stop and tick%(3600 if kind=='machines' else 120)==0)
        last=tick
        if kind=='stock22':require(tick>=144000)
        for obj in row['machines' if kind=='machines' else 'chests']:
            name=obj['name'] if kind=='machines' else 'wooden-chest'
            if name not in ('stone-furnace','assembling-machine-1','wooden-chest'):continue
            # Each furnace request here addresses its integer centre. The one-
            # and three-tile entities have centres half a tile above the key.
            offset=0 if name=='stone-furnace' else .5
            x,y=obj['x']-offset,obj['y']-offset
            if x!=int(x) or y!=int(y):continue
            pos=(int(x),int(y),name)
            if pos not in targets:continue
            if kind=='stock22':
                require(30<=x<55 and -60<=y<-22)
                counts=contents(obj['stock'])
                require(integer(obj['count']) and sum(counts.values())==obj['count'])
            else:
                counts=contents(obj['output'])
            for item in targets[pos]:
                if item=='coal' and kind=='machines':
                    n=obj.get('coal')
                    if not integer(n):continue
                else:n=counts.get(item,0)
                yield (*pos,item),tick,n,path.name

def collect(d):
    require(re.fullmatch('r[0-9]{3,6}',d.name))
    audit,result,decl,runner=[json.loads(blob(d/(name+'.json'))) for name in ('audit','result','declaration','runner')]
    require(audit['checkedOpening'] is True and audit['run']==d.name and audit['actorSha']==ACTOR)
    require(decl['seed']==4226423258 and decl['save']==START and stamp(d/'start.zip')==START)
    for f,pins in [('control.lua',DRIVERS),('curriculum.lua',{ACTOR})]:
        digest=runner['hashes'][MOD+f]
        require(digest in pins and stamp(d/(MOD+f))==digest)
    end=result['last']; stop=end['raw_tick']; done=result['done']
    require(result['state']=='exited' and integer(done) and audit['commandsCompleted']==done and
            audit['terminal']==end['event'] and integer(stop) and 751<stop<=540000 and
            integer(end['tick']) and end['tick']==audit['decisions']==stop-751)
    plan=blob(d/'plan.jsonl',12<<20)
    require(sha256(plan).hexdigest()==decl['plan'] and plan.endswith(b'\n'))
    targets=defaultdict(set); orders={}
    for i,line in enumerate(plan.splitlines()):
        if b'"extract"' not in line:continue
        t=json.loads(line)
        if t['action']!='extract':continue
        require(t['accepted'] is True and t['step']==i)
        req=t['request']; pos=req['entity']; name=t['observed']['entity']; item=req['item']
        if type(pos['x']) is not int or type(pos['y']) is not int or type(name) is not str or type(item) is not str:continue
        key=(pos['x'],pos['y'],name)
        targets[key].add(item);orders[i]=((*key,item),req)
    root=d/'profile/script-output'
    results=defaultdict(dict); conflict=set()
    def add(key,tick,count,source):
        v=results[key].get(tick)
        if v and v['count']!=count:conflict.add((key,tick))
        if not v:results[key][tick]={'rawTick':tick,'count':count,'source':source}
    last=None
    for line in frames(root/'route.jsonl',20<<20):
        last=line
        if not (b'short:' in line or b'source_empty:' in line):continue
        row=json.loads(line)
        if row.get('event')!='wait' or row.get('action')!='extract':continue
        step=row['step']; tick=row['raw_tick']
        require(integer(step) and step<=done and integer(tick) and 751<tick<stop and
                row['source_step']==step and integer(row['tick']) and row['tick']+751==tick)
        if step not in orders:continue
        key,req=orders[step]
        n=wait_count(row,req)
        if n is not None:add(key,tick,n,'route.jsonl')
    require(last and json.loads(last)==end)
    for kind in ('machines','stock22'):
        try:
            batch=list(samples(root/(kind+'.jsonl'),kind,stop,targets))
        except ERR:continue
        for sample in batch:add(*sample)
    out={}
    for key,series in results.items():
        values=[series[t] for t in sorted(series) if (key,t) not in conflict]
        if values:out[key]=values
    return out

def read(folder):
    """Return source snapshots for extract keys in this plan, or {} when unverifiable."""
    try:
        path=Path(folder)
        if path.is_symlink():return {}
        return collect(path.resolve(strict=True))
    except ERR:return {}
