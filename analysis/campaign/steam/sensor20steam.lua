-- Passive Link20 observation only, after all paid orders. This does not influence play or cutoff.
local function sampleSteam20(p)
  if index~=5951 or game.tick<=328740 or game.tick%60~=0 then return end
  local surface=p.surface
  local stats=p.force.get_fluid_production_statistics(surface)
  local a={tick=game.tick,completed=index-1,units={},shore={},belts={},
    waterMade=stats.get_input_count('water'),waterUsed=stats.get_output_count('water'),
    steamMade=stats.get_input_count('steam'),steamUsed=stats.get_output_count('steam')}
  for x=11,13 do
    for y=55,57 do
      local v={x=x,y=y}
      if visible(p,v) then
        v.name=surface.get_tile(x,y).name
        a.shore[#a.shore+1]=v
      end
    end
  end
  local names={'boiler','offshore-pump','steam-engine','burner-inserter','pipe','splitter'}
  for _,e in ipairs(surface.find_entities_filtered{force=p.force,name=names}) do
    local k=e.name
    local x,y=e.position.x,e.position.y
    if k=='steam-engine' or k=='boiler' or k=='offshore-pump'
        or (k=='pipe' and y==63.5) or (k=='burner-inserter' and y==55.5)
        or (k=='splitter' and x==-42.5 and y==52) then
      local v={unit=e.unit_number,name=k,x=x,y=y,dir=e.direction,
        status=labels10[e.status] or 'unlisted',working=e.status==defines.entity_status.working}
      if k=='burner-inserter' then
        v.pickup=e.pickup_position
        v.drop=e.drop_position
        v.held=e.held_stack.valid_for_read and e.held_stack.name or '-'
      elseif k~='splitter' then
        local ok,liquid=pcall(function() return e.get_fluid_contents() end)
        if ok and liquid then v.water=liquid.water or 0 v.steam=liquid.steam or 0 end
        if k=='boiler' then v.coal=e.get_fuel_inventory().get_item_count('coal') end
        if k=='steam-engine' then
          v.network=e.electric_network_id
          local measured,joules=pcall(function() return e.energy_generated_last_tick end)
          if measured and type(joules)=='number' then v.joules=joules end
        end
      end
      a.units[#a.units+1]=v
    end
  end
  for _,pt in ipairs({{-44,51},{-42,51},{-42,52},{-48,54},{-15,54},{-14,54},{9,54}}) do
    local e=surface.find_entity('transport-belt',{pt[1]+.5,pt[2]+.5})
    if e and e.valid and e.force==p.force then
      a.belts[#a.belts+1]={unit=e.unit_number,name=e.name,x=e.position.x,y=e.position.y,dir=e.direction,
        one=e.get_transport_line(1).get_contents(),two=e.get_transport_line(2).get_contents()}
    end
  end
  helpers.write_file('steam20.jsonl',helpers.table_to_json(a)..'\n',true)
end
