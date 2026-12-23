-- Per-run localhost. The receiver can activate only a prechecked local action.
-- No commands, paths, world edits or arbitrary code are accepted over UDP.
local options=helpers.json_to_table(script.test_arg)
local source=options.source
local first,last=options.first,options.last
local inbox, prior={}, nil
local catalog={}
local stopped=false
local function send(t)
  t.session=options.session
  helpers.send_udp(options.port,helpers.table_to_json(t))
end
local function note(phase,step,reason,received)
  local row={phase=phase,step=step,tick=game.tick,reason=reason,received=received,source=options.peer}
  helpers.write_file('handoffs.jsonl',helpers.table_to_json(row)..'\n',true)
  send(row)
end
if not source then
  -- The ordinary active queue ends at the common prefix. Keep only legal
  -- alternatives indexed by the one step at which they may be selected.
  for idx=first+1,#route.moves do
    catalog[idx-1]=route.moves[idx]
    route.moves[idx]=nil
  end
  route.last=first-1
  script.on_event(defines.events.on_udp_packet_received,function(e)
    if stopped or e.source_port~=options.port or #e.payload>4096 then return end
    local ok,m=pcall(helpers.json_to_table,e.payload)
    if not ok or type(m)~='table' or m.session~=options.session or m.phase~='grant' then return end
    local n=m.step
    if type(n)~='number' or n<first or n>last or n<=route.last or inbox[n] then return end
    if catalog[n] and catalog[n].action==m.action and type(m.before)=='string' then
      m.received=game.tick
      inbox[n]=m
    end
  end)
end
local function pump()
  if source or stopped or route.last>=last then return end
  helpers.recv_udp()
  if game.tick%192==1 then send{phase='ready',tick=game.tick,step=route.last+1} end
end
local function handoff(p,fields)
  if fields.event~='done' or stopped then return end
  local n=fields.step
  if n<first-1 or n>last then return end
  local snapshot=helpers.table_to_json(fields)
  local settled=not p.walking_state.walking and fields.queue==0
  if source then
    if prior and n>=first then
      send{phase='done',step=n,tick=game.tick,before=prior,action=fields.action}
    end
    prior=settled and snapshot or nil
    return
  end
  if n>=first then note('executed',n) end
  local nextStep=n+1
  local grant=inbox[nextStep]
  local function stop(why)
    stopped=true
    note('rejected',nextStep,why)
  end
  if not settled then return stop('in flight') end
  if n==last then
    -- Continue with the locally validated follow-up only after the shared
    -- copper line is complete. Each next deposit still uses the normal actor.
    if (fields.inventory.coal or 0)<options.coal then return stop('insufficient coal') end
    for i=nextStep,options.finish do route.moves[i+1]=catalog[i] end
    route.last=options.finish
    note('chained',nextStep)
    return
  end
  if not grant then return stop('no timely offer') end
  if grant.before~=snapshot then return stop('different state or clock') end
  if catalog[nextStep].step~=nextStep then return stop('wrong order') end
  route.moves[nextStep+1]=catalog[nextStep]
  route.last=nextStep
  inbox[nextStep]=nil
  note('accepted',nextStep,nil,grant.received)
end
