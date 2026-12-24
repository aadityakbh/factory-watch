-- Standalone Lua 5.2 fixtures. No native engine or event registration.
local M=dofile('stationary.lua')
defines={controllers={character=1},inventory={roboport_robot=2,chest=3},build_mode={normal=0}}
game={tick=1}
local bot,kit="construction-robot","steel-furnace"
local norm={name="normal"}
local function inv()
  local a={}
  a.get_item_count=function(n)
    local tot=0
    for _,v in ipairs(a) do if v.name==n.name then tot=tot+v.count end end
    return tot
  end
  a.is_empty=function()
    for _,v in ipairs(a) do if v.valid_for_read then return false end end
    return true
  end
  a.find_item_stack=function(id)
    for i,v in ipairs(a) do if v.name==id.name then return v,i end end
  end
  for i=1,4 do
    local u={count=0,valid_for_read=false,quality=norm}
    u.transfer_stack=function(from,n)
      if from.count<n then return false end
      u.name=from.name;u.count=n;u.valid_for_read=true
      from.count=from.count-n;from.valid_for_read=from.count>0
      return true
    end
    a[i]=u
  end
  return a
end
local function setup()
  game.tick=1
  local f={is_chunk_charted=function()return true end,is_chunk_visible=function()return true end,
    technologies={["construction-robotics"]={researched=true}}}
  local surface={find_entities_filtered=function()return {} end}
  local bag,provider,port=inv(),inv(),inv()
  bag[1].name=bot;bag[2].name=kit
  for i=1,2 do bag[i].valid_for_read=true;bag[i].count=1 end
  local p={valid=true,index=1,force=f,surface=surface,character=true,connected=true,controller_type=1,
    position={x=1,y=1},build_distance=10,cursor_stack={valid_for_read=false},
    can_reach_entity=function()return true end,get_main_inventory=function()return bag end,
    can_build_from_cursor=function()return true end,is_cursor_empty=function()return true end}
  local s=M.open(p)
  local function entity(k,id,x,y)
    return {valid=true,unit_number=id,name=k,quality=norm,position={x=x,y=y},force=f,surface=surface,direction=0}
  end
  local r=entity('roboport',1,0,0)
  local c=entity('passive-provider-chest',2,3.5,.5)
  local net={valid=true,cells={{}},providers={c},all_logistic_robots=0,all_construction_robots=0,network_id=1}
  r.logistic_cell={valid=true,transmitting=true,construction_radius=55,logistic_radius=25}
  r.energy=90000000;r.is_connected_to_electric_network=function()return true end
  r.logistic_network=net;c.logistic_network=net
  r.get_inventory=function(n)assert(n==2);return port end
  c.get_inventory=function(n)assert(n==3);return provider end
  for _,v in ipairs({r,c}) do
    game.tick=game.tick+1
    M.player_event(s,{entity=v,tick=game.tick,player_index=1,
      consumed_items={get_item_count=function(k)return k.name==v.name and 1 or 0 end}})
  end
  local obj={p=p,s=s,net=net,r=r,bag=bag,provider=provider}
  p.build_from_cursor=function(params)
    assert(p.cursor_ghost.name==kit and params.build_mode==0 and params.skip_fog_of_war)
    local g=entity("entity-ghost",5,params.position.x,params.position.y)
    g.type='entity-ghost';g.ghost_name=kit;g.direction=params.direction;obj.ghost=g
    M.player_event(s,{tick=game.tick,player_index=1,entity=g,consumed_items=inv()})
  end
  obj.load=function()
    game.tick=10;assert(M.load(s,p,bot,1));net.all_construction_robots=1
    game.tick=11;assert(M.load(s,p,kit,1))
  end
  obj.issue=function()
    game.tick=12;return M.order(s,p,kit,3,3,0)
  end
  obj.event=function(mode)
    game.tick=20
    if mode~="debit" then provider[1].count=0;provider[1].valid_for_read=false end
    if mode~="ghost" then obj.ghost.valid=false end
    local u=entity(kit,8,4,4);local b=entity(bot,7,4,4);b.logistic_network=net
    if mode=="network"then b.logistic_network={network_id=22}end
    if mode=="direction"then u.direction=4 end
    local e={tick=game.tick,robot=b,entity=u,stack={name=mode=="stack"and bot or kit,valid_for_read=true,quality=norm}}
    M.robot_event(s,e)
    if mode=="duplicate" then M.robot_event(s,e) end
    if mode=="removed" then u.valid=false end
    game.tick=21
  end
  return obj
end
local passed=0
local function test(name,fn)
  local t=setup();local yes,err=pcall(fn,t);assert(yes,name..": "..tostring(err));passed=passed+1
end
test("paid build",function(t)
  t.load();local good,reason=t.issue();assert(good and reason=="ordered_only")
  assert(not M.settle(t.s,t.p));assert(t.p.cursor_ghost==nil and t.s.issueCount==1)
  t.event();assert(M.settle(t.s,t.p));assert(not M.settle(t.s,t.p))
  assert(t.s.receipts[6].event=="verified_build"and t.s.receipts[6].robot==7)
end)
for _,mode in ipairs({"network","direction","stack","removed","debit","ghost","duplicate"})do
 test(mode,function(t)t.load();assert(t.issue());t.event(mode);assert(not M.settle(t.s,t.p))end)
end
test("unresearched",function(t)t.p.force.technologies["construction-robotics"].researched=false;assert(not pcall(M.open,t.p))end)
test("no inventory",function(t)t.bag[1].count=0;assert(not M.load(t.s,t.p,bot,1))end)
test("out of range",function(t)t.load();t.p.position.x=90;assert(not t.issue())end)
test("off map",function(t)t.load();t.p.force.is_chunk_visible=function()return false end;assert(not t.issue())end)
test("no energy",function(t)t.load();t.r.energy=0;assert(not t.issue())end)
test("preloaded",function(t)t.provider[1].valid_for_read=true;assert(not M.load(t.s,t.p,bot,1))end)
test("foreign robot",function(t)t.net.all_construction_robots=1;assert(not M.load(t.s,t.p,bot,1))end)
test("missing event",function(t)t.load();t.p.build_from_cursor=function()end;assert(not t.issue())end)
test("occupied cursor",function(t)t.load();t.p.cursor_stack.valid_for_read=true;assert(not t.issue())end)
test("reservation",function(t)t.load();assert(t.issue());game.tick=16;assert(not M.order(t.s,t.p,kit,5,5,0))end)
test("old ghost",function(t)t.load();t.p.surface.find_entities_filtered=function()return {true}end;assert(not t.issue())end)
test("deadline",function(t)t.load();assert(t.issue());t.event();game.tick=540001;assert(not M.settle(t.s,t.p))end)
test("manual credit",function(t)t.load();assert(t.issue());t.ghost.valid=false;t.provider[1].count=0;game.tick=20;assert(not M.settle(t.s,t.p))end)
print(passed.." offline Lua tests passed. No game evidence.")
