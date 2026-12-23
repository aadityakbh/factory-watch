# Testing an opening before spending game time

Run `python3 -B training/opening.py` from the directory containing `lab.py`. It runs offline without Factorio or a model. It generates a report for each transfer allowance, including an example action log and runtime. Run `python3 -B -m unittest discover -s training` to check item accounting and event times.

Run `python3 -B training/report.py opening.html` to rebuild the interactive comparison. Open the resulting file locally. It has no network dependencies.

This is a small discrete-event model of the first electric drill order. The idea comes from [FactoryBench's use of shared observations, grouped actions and a separate simulation clock](https://github.com/sachinkesiraju/factorybench/blob/main/mechanics.html). Here the player has one character and one handcraft queue. A simulated batch can carry up to 50 typed orders. The model checks both stock and order validity before committing the batch. The clock advances only on request. No method controls a game, and the simulation cannot generate a timed result.

## What the test changes

The original order uses available gears, circuits and wire to queue drills. It leaves feeding red science until the engineer comes back from a fuel trip. Instead, [the planner](../agent/allocation.py) prices missing components in plates and handcraft time. It protects the original funded drill count, seeks up to three red packs per assembler, maximizes drills within a 30-second handcraft budget, then tries for six packs per assembler. It issues the drill order first only when the reserved ingredients will remain available. Otherwise it prices service time before handcrafting. The practice player reads inventory again before spending. It records measured service time, checks Logistics is underway, and checks for research progress while servicing the factory. If there is no visible research gain after 30 elapsed seconds at a service check, the same autonomous player is asked to inspect supply, power and delivery. Progress only confirms some lab work. It cannot identify which inserter supplied a pack.

The 20 distinct [item balances](bags.json) came from printed player inventories in attempt 1e4b5be7 showing iron plates and copper cable. They test funding scenarios. They do not imply the three machines were running, empty, or even built at each inventory reading. No on-map information is provided to the player through this file.

Each inventory is tested across four return deadlines (30, 45, 60, 90 seconds) and three assumed inserter delays (48, 72, 120 ticks). Each of these 240 cases compares three schedules.

* **Previous** uses the original component-only rule, without a refill before returning.
* **Delayed** holds the same ingredients as the proposed order aside and supplies the red machines at return. This isolates service order.
* **First** supplies all three red machines before departure. The transfer penalty includes travel, observation and API time.

## What changed after charging for movement

With instantaneous service, 144 of 240 cases completed more Logistics units by return, with no loss of ready drills. In the others no full additional unit finished. The no-walking result alone gives an optimistic recommendation.

| Actual transfer time | Cases with fewer drills than previous, zero allowance | Cases with fewer drills, five-second allowance | Research gains without fewer drills, five-second allowance |
|---|---:|---:|---:|
| 0 s | 0 | 0 | 144 |
| 1 s | 0 | 0 | 144 |
| 5 s | 9 | 0 | 108 |
| 15 s | 24 | 24 | 108 |
| 30 s | 48 | 48 | 72 |

The player uses a five-second allowance as an initial local test. At 15 seconds, reserving 15 instead eliminated the 24 drill losses, with 99 cases improving research. Terrain, real latency and power must be measured on the next attempts. Counts are scenario results, with repeated inventories. They cannot estimate a probability of winning.

In the included example the player holds 251 iron plates, 49 copper, 24 gears and 196 wire. The previous rule funds four drills. With a five-second allowance the player can instead allocate 12 gears and 12 copper to science, and 91 iron, 12 gears and 45 wire to five drills. The nominal queue takes 24 seconds. With five seconds spent loading, all five finish by 29 seconds. Six units of Logistics complete by 60 seconds at a 72-tick transfer delay.

## Limits

Powered empty machines, uninterrupted material transfers, three base-speed labs researching Logistics, no existing queue, one assembler per lab, sufficient output space and a constant transfer penalty are modeled assumptions. The model jumps between events. It does not calculate character paths, collision, power networks, interruptions or subsequent expansion. Actual gameplay must keep normal movement and reach, pay all costs, check every individual receipt and count startup and model latency. An actual failed batch can have partial results. The player must inspect it before another submission. No claim of faster launch follows from this test.
