"""Contract tests on disposable files. Optional archived receipts and mock Lua, no game."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import finish_window as fw

HERE = Path(__file__).resolve().parent
ARCHIVE = Path(os.environ.get("SPRINT_ARCHIVE", HERE))
WIN = ARCHIVE / "experiments/checkpoint-ajiv92mv"
MOD = Path("mods/one-engineer_1.0.0")
TEMPLATE = ARCHIVE / "experiments/checkpoint-15h1x5cm" / MOD
LAUNCH = dict(action="launch-rocket", accepted=True, step=10)
if (ARCHIVE.parent / "lua-test").is_dir():
    sys.path.insert(0, str(ARCHIVE.parent / "lua-test"))
try:
    from lupa.lua52 import LuaRuntime
except ImportError:
    LuaRuntime = None


def write(file, *rows):
    file.write_text("".join(json.dumps(row) + "\n" for row in rows))


class Finish(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.out = self.d / "profile/script-output"
        self.out.mkdir(parents=True)
        write(self.d / "plan.jsonl", LAUNCH)

    def test_horizon(self):
        for minute in [118, 120, 140, 178, 179]:
            self.assertEqual(fw.horizon({"trial": [LAUNCH]}, minute), 179)
        for minute in [12, 117, 180, 240]:
            self.assertEqual(fw.horizon({"trial": [LAUNCH]}, minute), minute)
        for rows in (
            [],
            [dict(LAUNCH, accepted=False)],
            [LAUNCH, dict(action="craft")],
        ):
            self.assertEqual(fw.horizon({"test": rows}, 140), 140)
        write(self.d / "plan.jsonl", dict(action="craft"))
        self.assertFalse(fw.install(self.d))

    def evidence(self, tick, delay=88):
        info = dict(order_tick=tick - 1162, launch_tick=tick, silo=50, finished=True)
        event = dict(info, rockets=0, step=10, player=1)
        wait = dict(
            step=10,
            raw_tick=info["order_tick"],
            action=fw.LAUNCH,
            event="wait",
            why="awaiting_ascent",
        )
        done = dict(
            step=10,
            raw_tick=tick + delay,
            action=fw.LAUNCH,
            event="done",
            launch=dict(
                info, rockets=1, finished_now=False, continuing=True, rocket_parts=100
            ),
        )
        write(self.out / "ascent.jsonl", event)
        write(self.out / "route.jsonl", wait, done)
        return event, wait, done

    def test_boundary(self):
        for tick in (fw.REFERENCE - 1, fw.REFERENCE, fw.DEADLINE):
            self.evidence(tick)
            v = fw.audit(self.d)
            self.assertEqual(v["seconds"], tick / 60)
            self.assertEqual(v["behind_record_ticks"], tick - fw.REFERENCE)
            self.assertTrue(v["won"])
        self.evidence(fw.DEADLINE + 1)
        with self.assertRaisesRegex(ValueError, "sprint window"):
            fw.audit(self.d)

    def test_bad_evidence(self):
        event, wait, done = self.evidence(fw.DEADLINE)
        for k, v in [
            ("finished", False),
            ("silo", 12),
            ("player", 2),
            ("launch_tick", fw.DEADLINE + 1),
        ]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                write(self.out / "ascent.jsonl", dict(event, **{k: v}))
                fw.audit(self.d)
        write(self.out / "ascent.jsonl", event, event)
        with self.assertRaises(ValueError):
            fw.audit(self.d)
        write(self.out / "ascent.jsonl", event)
        for k, v in [("continuing", False), ("rockets", 0), ("rocket_parts", 99)]:
            with self.subTest(k=k), self.assertRaises(ValueError):
                write(
                    self.out / "route.jsonl",
                    wait,
                    dict(done, launch=dict(done["launch"], **{k: v})),
                )
                fw.audit(self.d)
        write(self.out / "route.jsonl", done)
        with self.assertRaisesRegex(ValueError, "request"):
            fw.audit(self.d)
        write(self.out / "route.jsonl", wait, done)
        write(
            self.out / "flows.jsonl",
            dict(
                event="done",
                raw_tick=done["raw_tick"],
                step=10,
                launched=0,
                rocket_parts=100,
            ),
        )
        with self.assertRaisesRegex(ValueError, "flow"):
            fw.audit(self.d)

    @unittest.skipUnless(WIN.is_dir(), "original finish archive unavailable")
    def test_historical_native_ascent_is_real_but_late(self):
        result = fw._native(WIN)
        self.assertEqual(
            (result["launch_tick"], result["finished_tick"]), (18295630, 18295718)
        )
        with self.assertRaisesRegex(ValueError, "outside sprint window"):
            fw.audit(WIN)

    @unittest.skipUnless(
        TEMPLATE.is_dir() and LuaRuntime, "optional original controller and Lua 5.2"
    )
    def test_lua_on_synthetic_ticks(self):
        mod = self.d / MOD
        mod.mkdir(parents=True)
        for name in ("control.lua", "curriculum.lua"):
            (mod / name).write_text(
                (TEMPLATE / name)
                .read_text()
                .replace("game.tick==432000", "game.tick==644400")
            )
        self.assertTrue(fw.install(self.d))
        control = (
            (mod / "control.lua")
            .read_text()
            .replace("=1,nil,nil,nil", "=1,751,642717,nil", 1)
        )
        for at, won in [(642719, True), (642720, False), (0, False)]:
            with self.subTest(ascent=at):
                lua = LuaRuntime()
                lua.execute(MOCK)
                g = lua.globals()
                g.actor = lua.execute((mod / "curriculum.lua").read_text())
                lua.execute(control)
                g.ascent = at
                lua.execute(TICKS)
                self.assertEqual(g.passed, won)
                self.assertEqual(g.count, 644400 - 642718)
                self.assertEqual(g.sample, 644400)
                self.assertEqual(g.orders, 1 if at else 0)
                self.assertEqual(g.outcome, "done" if won else "cut")


# A mock interface for the archived controller. Only dispatch and bookkeeping run.
MOCK = """
events={} orders=0 count=0
defines={events={on_tick=1,on_rocket_launched=2,on_script_path_request_finished=3},
  controllers={character=1},rocket_silo_status={rocket_ready=1},inventory={},entity_status={}}
script={on_event=function(k,f)events[k]=f end, finish_test=function(ok) passed=ok end}
helpers={table_to_json=function(v)
    if v.event then outcome=v.event end
    if v.tick==644400 and v.iron then sample=v.tick end
    return "" end,
  write_file=function(name,data)
    if name=='decision.txt' then
      for line in data:gmatch("[^\\n]+") do
        assert(tonumber(line:match("^%d+"))==642718-751+count)
        count=count+1
      end
    end
  end}
function log(msg) if msg:find('ROUTE_ERROR') then error(msg) end end
local yes=function()return true end
local no=function()return 0 end
local stats=function()return {get_input_count=function(item)return item=='rocket-part' and 100 or 0 end,get_output_count=no}end
force={is_chunk_charted=yes,is_chunk_visible=yes,character_running_speed_modifier=0,
  manual_mining_speed_modifier=0,manual_crafting_speed_modifier=0,rockets_launched=0,
  get_item_production_statistics=stats,get_fluid_production_statistics=stats,
  technologies=setmetatable({['rocket-silo']={researched=true}},{__index=function()return {researched=false}end})}
silo={unit_number=23,position={x=4.5,y=4.5},force=force,valid=true,type='rocket-silo',
      launch_rocket=function()orders=orders+1 return true end}
p={force=force,connected=true,character={},valid=true,index=1,controller_type=1,
  character_running_speed_modifier=0,character_mining_speed_modifier=0,character_crafting_speed_modifier=0,
  position={x=4,y=4},walking_state={walking=false},mining_state={mining=false},can_reach_entity=yes,
  crafting_queue_size=0,get_main_inventory=function()return {get_contents=function()return {}end}end,
  get_inventory=function()return {get_item_count=no}end,
  surface={find_entities_filtered=function(q) if q.name=='rocket-silo' then return {silo} end return {} end}}
game={speed=1,get_player=function()return p end,finished=false,finished_but_continuing=false}
function require(name)
 if name=='curriculum' then return actor end
 return {moves={{action='launch-rocket',request={entity={x=4,y=4}},observed={},accepted=true,step=0}},
         limit=644400,last=0}
end
"""
TICKS = """
for t=642718,644400 do
 game.tick=t
 if ascent>0 or t>642719 then silo.rocket_silo_status=1 end
 events[1]()
 if t==ascent then
   game.finished=true
   events[2]({tick=t,rocket_silo=silo,rocket={force=force,valid=true}})
   game.finished=false game.finished_but_continuing=true
 end
 if t==ascent+87 then force.rockets_launched=1 end
end
"""

if __name__ == "__main__":
    unittest.main()
