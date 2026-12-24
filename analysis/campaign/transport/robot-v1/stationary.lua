-- Offline proposal. No event registration, controller or save modifications.
-- Future integration must call this inside the normal actions, timing and travel checks.
local M={version="stationary-construction-v1"}
local PORT,CHEST,BOT="roboport","passive-provider-chest","construction-robot"
local size={["steel-furnace"]=2,["stone-furnace"]=2,["transport-belt"]=1,
  ["inserter"]=1,["small-electric-pole"]=1,["assembling-machine-1"]=3,["electric-mining-drill"]=3}
local function same(a,b) return a.x==b.x and a.y==b.y end
local function close(a,b,r) return (a.x-b.x)^2+(a.y-b.y)^2<=r*r end
local function normal(obj) return obj.quality and obj.quality.name=="normal" end
local function item(k) return {name=k,quality="normal"} end
local function visible(p,pos)
  local chunk={x=math.floor(pos.x/32),y=math.floor(pos.y/32)}
  return p.force.is_chunk_charted(p.surface,chunk) and p.force.is_chunk_visible(p.surface,chunk)
end
local function ok(s,p)
  return not s.error and p and p.valid and p.connected and p.index==s.player and p.character
    and p.controller_type==defines.controllers.character and not p.cheat_mode
    and p.force==s.force and p.surface==s.surface and game.tick<=540000
    and p.force.technologies["construction-robotics"].researched
end
local function abort(s,k) s.error=k;return false,k end
function M.open(p)
  local s={version=M.version,player=p.index,force=p.force,surface=p.surface,
    sources={},loaded={},receipts={},reserved={},orders={},issueCount=0,paidBots=0}
  assert(ok(s,p),"no eligible engineer")
  return s
end
-- Only from on_built_entity. The item list exists during this callback.
function M.player_event(s,e)
  if e.player_index~=s.player or e.tick~=game.tick or s.error then return end
  local b=e.entity
  if not b or not b.valid or b.force~=s.force or b.surface~=s.surface then return end
  local k=b.name
  if k==PORT or k==CHEST then
    if s.sources[k] or not normal(b) or not b.unit_number or
      not e.consumed_items or e.consumed_items.get_item_count(item(k))~=1 then
      return abort(s,"unpaid_or_duplicate_infrastructure")
    end
    s.sources[k]=b
    s.receipts[#s.receipts+1]={event="manual",tick=e.tick,item=k,count=1,unit=b.unit_number}
  elseif s.issuing then
    local j=s.issuing
    if b.type~="entity-ghost" or b.ghost_name~=j.item or not same(b.position,j.pos)
      or b.direction~=j.direction or not normal(b) or j.ghost or not e.consumed_items
      or not e.consumed_items.is_empty() then return abort(s,"not_one_empty_ghost") end
    j.ghost=b
  end
end
local function network(s)
  local r,c=s.sources[PORT],s.sources[CHEST]
  if not r or not c or not r.valid or not c.valid or r.force~=s.force or c.force~=s.force
    or c.surface~=s.surface or r.surface~=s.surface or not r.is_connected_to_electric_network()
    or r.energy<40000000 then return nil end
  local cell=r.logistic_cell
  if not cell or not cell.valid or cell.mobile or not cell.transmitting then return nil end
  local net=r.logistic_network
  if not net or not net.valid or #net.cells~=1 or #net.providers~=1 or net.providers[1]~=c
    or not c.logistic_network or c.logistic_network.network_id~=net.network_id
    or net.all_logistic_robots~=0 or not close(c.position,r.position,cell.logistic_radius) then return nil end
  if s.network and s.network~=net.network_id then return nil end
  s.network=net.network_id
  return net
end
local function act_once(s,p)
  if not ok(s,p) or s.last==game.tick then return false end
  s.last=game.tick;return true
end
-- Pay the port and provider by moving a real stack from the main bag.
function M.load(s,p,k,n)
  if not act_once(s,p) or s.issueCount~=0 then return false,"not_loading" end
  local net=network(s)
  if not net or net.all_construction_robots~=s.paidBots then return false,"network_or_robot_count" end
  if type(n)~="number" or n<1 or n>50 or n%1~=0 or not (size[k] or k==BOT) then return false,"bill" end
  local robot=k==BOT
  local b=s.sources[robot and PORT or CHEST]
  if not visible(p,b.position) or not p.can_reach_entity(b) then return false,"out_of_reach" end
  local inv=b.get_inventory(robot and defines.inventory.roboport_robot or defines.inventory.chest)
  local bag=p.get_main_inventory()
  if not inv or not bag then return false,"no_inventory" end
  if not s.started then
    if not s.sources[CHEST].get_inventory(defines.inventory.chest).is_empty()
      or not s.sources[PORT].get_inventory(defines.inventory.roboport_robot).is_empty() then
      return abort(s,"preloaded")
    end
    s.started=true
  end
  local id=item(k)
  local a,z=bag.get_item_count(id),inv.get_item_count(id)
  if z~=(s.loaded[k] or 0) then return abort(s,"foreign_stock") end
  local stack=bag.find_item_stack(id)
  if not stack or not stack.valid_for_read or stack.count<n then return false,"one_paid_stack_required" end
  local dest
  for i=1,#inv do if not inv[i].valid_for_read then dest=inv[i];break end end
  if not dest then return false,"no_slot" end
  if not dest.transfer_stack(stack,n) or bag.get_item_count(id)~=a-n or inv.get_item_count(id)~=z+n then
    return abort(s,"unverified_transfer")
  end
  s.loaded[k]=z+n
  if robot then s.paidBots=s.paidBots+n end
  s.receipts[#s.receipts+1]={event="load",tick=game.tick,unit=b.unit_number,item=k,count=n,
    playerBefore=a,playerAfter=a-n,storeBefore=z,storeAfter=z+n}
  return true,"loaded"
end
local function key(pos) return string.format("%.0f/%.0f",2*pos.x,2*pos.y) end
-- Inputs are integer left/top map tile, exact item name and cardinal direction.
function M.order(s,p,k,x,y,dir)
  if not act_once(s,p) then return false,"no_action" end
  local w=size[k]
  if not w or type(x)~="number" or type(y)~="number" or x%1~=0 or y%1~=0 or math.abs(x)>1000000
    or math.abs(y)>1000000 or (dir~=0 and dir~=4 and dir~=8 and dir~=12) then return false,"target" end
  local net=network(s)
  if not net or s.paidBots<1 or net.all_construction_robots~=s.paidBots then return false,"no_paid_bots" end
  local pos={x=x+w/2,y=y+w/2};local id=key(pos)
  if s.orders[id] or not close(pos,p.position,p.build_distance)
    or not close(pos,s.sources[PORT].position,s.sources[PORT].logistic_cell.construction_radius)
    then return false,"duplicate_or_out_of_range" end
  for u=x,x+w-1 do for v=y,y+w-1 do
    if not visible(p,{x=u+.5,y=v+.5}) then return false,"not_visible" end
  end end
  local due=(s.loaded[k] or 0)-(s.reserved[k] or 0)
  if due<1 then return false,"payload_not_reserved" end
  if not p.is_cursor_empty() or p.cursor_stack.valid_for_read or p.cursor_ghost then return false,"cursor_busy" end
  if #p.surface.find_entities_filtered{type="entity-ghost",position=pos,radius=.1}>0 then return false,"prior_ghost" end
  local j={item=k,pos=pos,direction=dir,issue=game.tick}
  local params={position=pos,direction=dir,build_mode=defines.build_mode.normal,skip_fog_of_war=true}
  local success=pcall(function()
    p.cursor_ghost=item(k)
    if not p.cursor_ghost or p.cursor_stack.valid_for_read or not p.can_build_from_cursor(params) then return end
    s.issuing=j
    p.build_from_cursor(params)
  end)
  p.cursor_ghost=nil;s.issuing=nil
  if not success or not j.ghost or not j.ghost.valid or s.error then return abort(s,s.error or "ghost_not_observed") end
  s.orders[id]=j;s.issueCount=s.issueCount+1;s.reserved[k]=(s.reserved[k] or 0)+1
  s.receipts[#s.receipts+1]={event="ghost",item=k,tick=game.tick,pos=pos,direction=dir}
  return true,"ordered_only"
end
-- Only from the native on_robot_built_entity callback.
function M.robot_event(s,e)
  local b,r=e.entity,e.robot
  if s.error or not b or not b.valid or b.surface~=s.surface or b.force~=s.force then return end
  local j=s.orders[key(b.position)]
  if not j then return end
  if j.done or e.tick~=game.tick or e.tick<=j.issue or e.tick>540000 or b.name~=j.item or b.direction~=j.direction
    or not same(b.position,j.pos) or not normal(b) or not r or not r.valid or not r.unit_number
    or r.force~=s.force or r.surface~=s.surface or r.name~=BOT or not r.logistic_network
    or r.logistic_network.network_id~=s.network or not e.stack or not e.stack.valid_for_read
    or e.stack.name~=j.item or not normal(e.stack) then return abort(s,"bad_robot_event") end
  j.done=e.tick;j.result=b;j.bot=r.unit_number
end
-- Physical output plus provider depletion on a later tick are both mandatory.
function M.settle(s,p)
  if not ok(s,p) or s.issueCount==0 then return false,s.error or "ineligible" end
  if s.complete then return false,"already_settled" end
  local net=network(s)
  if not net or net.all_construction_robots~=s.paidBots then return false,"network" end
  local stock=s.sources[CHEST].get_inventory(defines.inventory.chest)
  for k,n in pairs(s.loaded) do
    if k~=BOT and (s.reserved[k]~=n or stock.get_item_count(item(k))~=0) then return false,"unsettled_provider" end
  end
  for _,j in pairs(s.orders) do
    if not j.done or j.done>=game.tick then return false,"awaiting_native_construction" end
    local b=j.result
    if j.ghost.valid or not b.valid or b.name~=j.item or not normal(b) or not same(b.position,j.pos)
      or b.direction~=j.direction or b.surface~=p.surface or b.force~=p.force or not visible(p,j.pos)
      then return abort(s,"physical_receipt_failed") end
  end
  local ordered={}
  for _,j in pairs(s.orders) do ordered[#ordered+1]=j end
  table.sort(ordered,function(a,b)return a.issue<b.issue end)
  for _,j in ipairs(ordered) do
    s.receipts[#s.receipts+1]={event="verified_build",item=j.item,pos=j.pos,direction=j.direction,
      issue=j.issue,construction=j.done,tick=game.tick,robot=j.bot,unit=j.result.unit_number}
  end
  s.complete=true;return true,"physical_receipts"
end
return M
