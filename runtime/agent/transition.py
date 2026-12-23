"""One-shot JeHor practice transition. All measurements are from this player's API."""

import json
import time
from collections import Counter
from pathlib import Path

import route
import allocation
from factorio import inventory_counts
from execute import await_stock, entities, visible_stock

FE, CU, GEAR = "iron-plate", "copper-plate", "iron-gear-wheel"
RED, WIRE, CIRCUIT = "automation-science-pack", "copper-cable", "electronic-circuit"
DRILL, POLE, AM = "electric-mining-drill", "small-electric-pole", "assembling-machine-1"
FURNACE, BURNER = "stone-furnace", "burner-mining-drill"
LABS = [(-14, 24), (-14, 27), (-9, 33)]
GEARS = [(-5, 23), (-5, 26)]
CABLE = [(-20, 20), (-24, 20)]
SCIENCE = [(-11, 23), (-11, 26), (-8, 28)]


class Review(Exception):
    """Hand control to the same autonomous player without repeating completed jobs."""


def pos(point):
    return dict(x=point[0], y=point[1])


def unit_loads(available, stored):
    """Water-fill the least stocked labs first, using only packs in hand."""
    result = [0] * len(stored)
    for _ in range(available):
        i = min(range(len(stored)), key=lambda j: stored[j] + result[j])
        result[i] += 1
    return result


def funded_drills(stock, cap, keep_iron=0):
    """Require gears and at least the wire for remaining circuits."""
    for n in range(cap, 0, -1):
        circuits = max(0, 3 * n - stock.get(CIRCUIT, 0))
        if (
            stock.get(FE, 0) >= 10 * n + circuits + keep_iron
            and stock.get(GEAR, 0) >= 5 * n
            and stock.get(WIRE, 0) >= 3 * circuits
        ):
            return n
    return 0


class Transition:
    def __init__(self, c, rows):
        self.c = c
        self.rows = {r["step"]: r for r in rows}
        self.serial = 0
        self.stage = "second lab"
        self.iron = [(-25, y) for y in range(28, 45, 2)] + [
            (-19, y) for y in range(36, 45, 2)
        ]
        self.copper = [(-27, y) for y in range(28, 39, 2)]
        self.coal = [(x, y) for y in (11, 13) for x in range(-30, -17, 2)]
        self.labs = 1
        self.red_delivery = 0
        self.direct_feed = False
        self.feed_check = None
        self.research_advanced = False
        self.drills = 0
        self.committed = []
        self.completed_slots = {}
        self.next_input = 5488

    def stock(self):
        return inventory_counts(self.c.observe_player())

    def tech(self, name):
        return any(
            r.get("name") == name
            for r in self.c.observe_research()["data"]["completed"]
        )

    def call(self, a, p, reason, ids=()):
        self.serial += 1
        job = route.act(self.c, list(ids), a, p, reason, attempt=800000 + self.serial)
        if not route.confirmed(job, p):
            raise Review(f"{a} requires inspection, job {job['job_id']} in links.jsonl")
        return job["results"]

    def craft(self, item, n, why):
        if n > 0:
            self.call("craft", dict(item=item, count=n), why)

    def wait(self, items, limit=45):
        missing = await_stock(self.c, items, limit)
        if missing:
            raise Review(f"Check stock and pending queue for {missing}")

    def put(self, xy, item, n, why):
        if n > 0:
            self.call("insert", dict(entity=pos(xy), item=item, count=n), why)

    def take(self, xy, item, n, why):
        if n <= 0:
            return 0
        done = self.call("extract", dict(entity=pos(xy), item=item, count=n), why)
        return sum(x["inserted"] for x in done)

    def inspect(self, points, name):
        found = entities(self.c, [pos(xy) for xy in points])
        for xy, e in zip(points, found):
            if not e.get("ok") or e.get("name") != name:
                raise Review(f"Check {name} at {xy} before transfer")
        return found

    def pickup(self, points, kind, item, minimum=1, leave=0):
        total = 0
        # Take only production already present. Leave starting coal in each miner.
        for xy, e in zip(points, self.inspect(points, kind)):
            n = visible_stock(e, item, kind) - leave
            if n >= minimum:
                total += self.take(
                    xy, item, n, "Gather finished stock for research and expansion"
                )
        return total

    def install(self, step, *, slots=None):
        r = self.rows[step]
        p, ids = r["payload"], r["inputs"]
        if slots is not None:
            p = dict(entities=[p["entities"][i] for i in slots])
            ids = [ids[i] for i in slots]
        if r["action"] == "build":
            self.wait(Counter(e["name"] for e in p["entities"]))
        self.call(r["action"], p, self.stage, ids)
        if slots is None:
            self.committed.append(step)
        else:
            self.completed_slots.setdefault(step, []).extend(slots)

    def fuel_and_plates(self, *, refuel=False):
        if refuel:
            self.pickup(self.coal, BURNER, "coal", minimum=2, leave=2)
        for points, item in [(self.iron, FE), (self.copper, CU)]:
            self.pickup(points, FURNACE, item, minimum=5)
            if not refuel:
                continue
            drills = [(x + 2 if x == -25 else x - 2, y) for x, y in points]
            for group, kind, low in [(drills, BURNER, 5), (points, FURNACE, 3)]:
                fuel = self.stock().get("coal", 0)
                for xy, e in zip(group, self.inspect(group, kind)):
                    need = min(low - visible_stock(e, "coal", kind), fuel - 40)
                    if need > 0:
                        self.put(
                            xy,
                            "coal",
                            need,
                            "Protect funded iron and copper production",
                        )
                        fuel -= need

    def deliver(self, limit=35):
        count = min(limit - self.red_delivery, self.stock().get(RED, 0))
        if count <= 0:
            return
        labs = LABS[: self.labs]
        packs = [visible_stock(e, RED, "lab") for e in self.inspect(labs, "lab")]
        for xy, n in zip(labs, unit_loads(count, packs)):
            if n:
                self.put(xy, RED, n, "Spread ready research across installed labs")
                self.red_delivery += n

    def bootstrap(self):
        # First ten were queued at 467. Start the first lab now; reserve two for B.
        self.wait({RED: 4})
        self.put(
            LABS[0], RED, 4, "Start Automation before the rest of the queue finishes"
        )
        self.red_delivery = 4
        self.craft("lab", 1, "Finish lab B directly after the first ten red packs")
        self.install(773)
        self.wait({RED: 4})
        self.put(LABS[0], RED, 4, "Keep lab A working while lab B finishes")
        self.red_delivery += 4
        self.wait({"lab": 1, RED: 2}, limit=75)
        self.install(768)
        self.labs = 2
        self.put(LABS[1], RED, 2, "Finish Automation in parallel")
        self.red_delivery += 2
        self.stage = "red production"
        # Make 15 gears for assemblers and reserve 25 to start red production.
        self.craft(GEAR, 40, "Fund three assemblers and 25 red packs")
        self.craft(
            CIRCUIT, 9, "Finish red science machinery as soon as research permits"
        )
        self.fuel_and_plates(refuel=True)
        self.wait({GEAR: 40, CIRCUIT: 9})
        end = time.monotonic() + 55
        while not self.tech("automation"):
            if time.monotonic() > end:
                raise Review("Verify both labs have power and research is active")
            time.sleep(0.65)
        self.craft(AM, 3, "Produce the next 25 red packs by machine")
        self.install(764)
        self.install(762, slots=[8])
        self.install(761)
        self.install(763)
        for xy, n in zip(SCIENCE, [9, 8, 8]):
            self.put(
                xy, GEAR, n, "Prime red assemblers before spending gears elsewhere"
            )
            self.put(xy, CU, n, "Supply copper to match the reserved gears")
        self.craft("lab", 1, "Use three labs for electric mining")
        self.craft(AM, 4, "Prepare the first gear and cable feeds")
        self.install(841)
        self.labs = 3
        self.red_pass()
        self.stage = "drill components"
        self.install(734)
        self.install(733)
        self.install(735)
        for xy in GEARS:
            self.put(xy, FE, 60, "Make 30 gears for mining equipment")
        self.red_pass()
        self.craft(POLE, 4, "Join the cable line to the main grid")
        self.install(738)
        self.install(739)
        self.install(740)
        for xy in CABLE:
            self.put(xy, CU, 52, "Make cable for electronic circuits")
        self.red_pass()

    def red_pass(self):
        self.pickup(SCIENCE, AM, RED)
        self.deliver()

    def parts(self):
        self.pickup(GEARS, AM, GEAR)
        self.pickup(CABLE, AM, WIRE)

    def research(self):
        self.stage = "electric mining unlock"
        end = time.monotonic() + 165
        visit = 0
        while not self.tech(DRILL):
            self.red_pass()
            self.parts()
            if visit in (0, 6):
                self.fuel_and_plates(refuel=visit == 0)
            visit += 1
            if time.monotonic() > end:
                raise Review("Check electric mining research, lab feed and power")
            time.sleep(1.25)
        self.next_input = 8206
        route.log(
            dict(
                stage="unlock",
                why="Observed electric mining research completed",
                red_delivered=self.red_delivery,
            )
        )

    def fill(self, points, item, n):
        left = self.stock().get(item, 0)
        for xy, e in zip(points, self.inspect(points, AM)):
            wanted = max(0, n - visible_stock(e, item, AM))
            if wanted > left:
                raise Review(f"Refill {item} for components")
            self.put(xy, item, wanted, "Supply the next batch while the engineer works")
            left -= wanted

    def connect_labs(self):
        """Give the three red assemblers direct outputs while we build the iron line."""
        self.craft(
            "inserter", 3, "Feed labs during the expansion without manual pickups"
        )
        self.install(762, slots=[2, 3, 7])
        self.direct_feed = True
        route.log(
            dict(
                stage="red-arms-placed",
                inputs=[7415, 7419, 7435],
                why="Verify pack delivery and consumption after placement",
            )
        )

    def check_research(self, *, start=False):
        """Compare player-visible research during the first trip, without idling.

        A placement receipt cannot prove an inserter is supplying a lab. A
        research increase confirms some work, not which arm supplied it.
        """
        if not start and self.feed_check is None:
            return
        data = self.c.observe_research()["data"]
        current = data.get("current") or {}
        name = current.get("name")
        progress = current.get("progress")
        if not name or not isinstance(progress, (int, float)):
            raise Review("Check the research queue before leaving the lab block")
        now = time.monotonic()
        if start:
            if name != "logistics":
                raise Review(
                    f"Expected Logistics after electric mining. Check the active research: {name}"
                )
            self.feed_check = (name, progress, now)
            return
        previous, before, when = self.feed_check
        finished = any(r.get("name") == previous for r in data["completed"])
        advanced = finished or (name == previous and progress > before)
        elapsed = round(now - when, 3)
        route.log(
            dict(
                stage="red-research-check",
                technology=previous,
                initial=before,
                current=name,
                progress=progress,
                completed=finished,
                advanced=advanced,
                elapsed_wall_s=elapsed,
            )
        )
        if advanced:
            self.research_advanced = True
            self.feed_check = None
        elif name != previous or elapsed >= 30:
            raise Review(
                "No confirmed research gain. Check power, red supply, inserter direction and the active technology"
            )

    def service(self):
        self.check_research()
        self.parts()
        # Never race a moving inserter for the same pack.
        if not self.direct_feed:
            self.red_pass()
        bag = self.stock()
        packs = min(12, (bag.get(GEAR, 0) - 3) // 3, bag.get(CU, 0) // 3)
        if packs > 0:
            self.fill(SCIENCE, GEAR, packs)
            self.fill(SCIENCE, CU, packs)
        if self.stock().get(FE, 0) >= 180:
            self.fill(GEARS, FE, 60)
        if self.stock().get(CU, 0) >= 64:
            self.fill(CABLE, CU, 30)

    def reserve(self, iron, copper=0):
        for n in range(4):
            bag = self.stock()
            if bag.get(FE, 0) >= iron and bag.get(CU, 0) >= copper:
                return
            self.fuel_and_plates(refuel=(n == 0))
            self.parts()
            if not self.direct_feed:
                self.red_pass()
        bag = self.stock()
        if bag.get(FE, 0) < iron or bag.get(CU, 0) < copper:
            raise Review(
                f"Check furnace supply before spending {iron} iron and {copper} copper"
            )

    def order_wave(self, cap):
        self.parts()
        n = funded_drills(self.stock(), cap)
        if not n:
            return 0
        self.craft(
            DRILL, n, "Queue funded drills while assembling the rest of the iron row"
        )
        self.drills += n
        return n

    def plan_departure(self):
        """Fund the red labs before leaving and queue work for the trip."""
        self.parts()
        self.check_research(start=True)
        proposed = allocation.plan(self.stock())
        route.log(
            dict(
                stage="departure-plan",
                proposal=proposed,
                why="Reserve red inputs and craft electric drills on the same budget",
            )
        )
        packs = proposed["red_per_machine"]
        n = proposed["drills"]

        def order():
            if not n:
                return
            held = self.stock()
            if proposed["queue_first"] and packs:
                actual, _ = allocation.drill_cost(allocation.snapshot(held), n)
                if (
                    actual
                    + Counter(proposed["reserve_for_red"])
                    - allocation.snapshot(held)
                ):
                    raise Review(
                        "Check the reserved gears and copper before handcrafting"
                    )
            if not allocation.affordable(held, n):
                raise Review(
                    "Stock changed after serving labs. Check the drill order again"
                )
            self.craft(
                DRILL, n, "Handcraft funded drills during the fuel and metal trip"
            )
            self.drills += n

        if proposed["queue_first"]:
            order()
        began = time.monotonic()
        if packs:
            self.fill(SCIENCE, GEAR, packs)
            self.fill(SCIENCE, CU, packs)
        service_wall_s = time.monotonic() - began
        if not proposed["queue_first"]:
            order()
        route.log(
            dict(
                stage="departure-issued",
                refill_target_each=packs,
                service_wall_s=round(service_wall_s, 3),
                drills_ordered=n,
            )
        )

    def supply_line(self, blocks):
        self.stage = "industrial iron and power"
        self.reserve(105, 24)
        self.connect_labs()
        self.plan_departure()
        self.fuel_and_plates(refuel=True)
        self.service()
        self.reserve(125, 20)
        self.craft("boiler", 1, "Add thermal capacity before exceeding one steam pair")
        self.craft("steam-engine", 2, "Power the full iron line")
        self.craft("pipe", 1, "Connect the second pair of engines")
        self.service()
        self.reserve(120, 20)
        self.craft(
            "transport-belt", 34, "Produce 68 belts to distribute ore to 24 furnaces"
        )
        if self.stock().get("wood", 0) < 6:
            self.call(
                "mine", self.rows[694]["payload"], "Gather wood for the smelter poles"
            )
        self.craft(POLE, 6, "Wire the ore and iron lines")
        self.fuel_and_plates(refuel=False)
        self.service()
        self.install_block(blocks["steam_start"])
        self.next_input = 9723
        # All future smelter actions require stock, including furnaces consumed
        # by boilers. The stone chest belongs to our four original stone drills.
        self.pickup(self.coal, BURNER, "coal", minimum=3, leave=2)
        bag = self.stock()
        need = max(0, 24 - bag.get(FURNACE, 0))
        if need * 5 > bag.get("stone", 0):
            self.pickup([(17, 6)], "iron-chest", "stone")
        if self.stock().get("stone", 0) < need * 5:
            raise Review("Supply the stone chest before adding more furnaces")
        self.craft(FURNACE, need, "Complete the 24 furnace kit with observed stone")
        self.fuel_and_plates(refuel=True)
        self.service()
        left = 15 - self.drills
        if left:
            self.reserve(23 * left, 5 * left)
            self.order_wave(left)
            left = 15 - self.drills
            if left:
                self.craft(
                    DRILL,
                    left,
                    "Finish the funded iron mining wave from plates and parts",
                )
                self.drills += left
        for n in (8, 8, 8):
            self.reserve(40, 12)
            self.craft("inserter", n, "Feed eight furnaces at a time")
            self.service()
        self.wait(blocks["iron_feed"]["cost"], limit=100)
        if self.stock().get("coal", 0) < 100:
            self.pickup(self.coal, BURNER, "coal", minimum=2, leave=2)
        self.install_block(blocks["iron_feed"])
        self.next_input = 10829
        self.service()
        furnaces = [
            (r["entity"]["x"], r["entity"]["y"]) for r in blocks["iron_feed"]["prime"]
        ]
        taken = self.pickup(furnaces, FURNACE, FE)
        route.log(
            dict(
                stage="metal-output",
                item=FE,
                received=taken,
                why="Only plates actually taken from the new row count here",
            )
        )
        return taken

    def install_block(self, block):
        self.stage = block["phase"]
        self.wait(block["cost"], limit=90)
        required = sum(r["count"] for r in block["prime"])
        if self.stock().get("coal", 0) < required:
            raise Review(f"Need {required} coal before commissioning {self.stage}")
        for r in block["clear"]:
            if (self.stage, r["x"], r["y"], r["name"]) != ("iron_feed", -12, 21, POLE):
                raise Review("Unrecognized clearance")
            # Only the pole we built in this run can be moved. Preserve the
            # alternative power route via 738 and 773 before removing it.
            if 738 not in self.committed or 773 not in self.committed:
                raise Review("Verify replacement power route before moving pole")
            self.inspect([(-14, 15), (-14, 18), (-12, 24), (-5, 22), (-12, 21)], POLE)
            out = self.call(
                "mine",
                dict(targets=[pos((-12, 21))]),
                "Recover our pole from the ore belt path",
            )
            if out[0].get("items", {}).get(POLE) != 1:
                raise Review("Verify pole recovery")
        pending = {(p["entity"]["x"], p["entity"]["y"]): p for p in block["prime"]}
        for j in block["jobs"]:
            if j["action"] != "build":
                raise Review("Check unexpected recipe in construction batch")
            self.call("build", j["payload"], self.stage, j["inputs"])
            self.committed.append(j["step"])
            for e in j["payload"]["entities"]:
                if e["name"] not in ("boiler", FURNACE):
                    continue
                xy = (e["anchor"]["x"], e["anchor"]["y"])
                p = pending.pop(xy, None)
                if p:
                    self.call(
                        "insert", p, "Start the new producer before leaving the row"
                    )
        if pending:
            raise Review("Check missing fuel targets before continuing")

    def run(self):
        try:
            self.bootstrap()
            self.research()
            blocks = {
                b["phase"]: b
                for b in map(
                    json.loads, Path("scale_jehor.jsonl").read_text().splitlines()
                )
            }
            count = self.supply_line(blocks)
            result = f"Collected {count} iron from the new row. Verify power, remaining furnaces and research. Start green and steel immediately on unlock."
        except Review as e:
            result = str(e)
        summary = dict(
            stage=self.stage,
            review=result,
            executed=self.committed,
            partial_build_slots=self.completed_slots,
            red_delivered=self.red_delivery,
            red_arms_placed=self.direct_feed,
            research_advanced_after_setup=self.research_advanced,
            drills_ordered=self.drills,
        )
        route.log(dict(stage="transition-result", result=summary))
        return self.next_input, summary
