# What happened when the players followed the records

**The corrected JeHor player matched all 59 opening resource sites by six minutes.** Two drills that had previously failed to go down supplied furnaces that returned 49 iron plates. Its tenth electric drill came about 112 game seconds earlier than in Run 105. By minute 16 that lead in drills had reversed. The new player still had 438 more iron plates. The next test is to sustain circuits and copper as the drills come online.

On the same migrated Zaspar map, the player following his recorded requests made 620 iron plates in the first six game minutes. The independent player made 254. Zaspar made 832. Iron production slowed when the player left to build coal mines. The receipts point to a fuel shortage on the iron line. Copper production also started late. None of these observations establishes an improvement in time to launch.

| Zaspar map | Iron at 2 min | 4 min | 6 min | Copper at 6 min |
|---|---:|---:|---:|---:|
| Zaspar, original | 54 | 356 | 832 | 72 |
| 106, following Zaspar | 41 | 241 | 620 | 0 |
| 103, first guided challenger | 52 | 214 | Ended | Ended |
| 104, independent player | 18 | 134 | 254 | 53 |

| JeHor map | Iron at 2 min | 4 min | 6 min | Copper at 6 min |
|---|---:|---:|---:|---:|
| JeHor, original | 61 | 361 | 777 | 175 |
| 105, following JeHor | 45 | 213 | 545 | 85 |
| Original 101, guided challenger | 48 | 269 | 666 | 51 |
| New 101, corrected sites | 50 | 253 | 656 | 121 |

These are cumulative production counters. The human figures come from the original saves at exact even minutes. For practice I used the last sample before each boundary, within two seconds. The attempts shown here used the ordinary player controls on starting maps migrated to version 2.1.28. Practice game time omits loading. The separate wall clock includes startup. These are different players and different versions of their instructions. The first 103 attempt failed when its agent exited at game time 4:40.7, with 354 iron and 12 copper. Its record ends in `dabf3fb8`. Its replacement in the same seat is a separate attempt.

## One correction we saw reach the game

The original player code tried to place a drill as soon as the game accepted the order to make it. The order arrived before the drill did. We sent the failed placement to Fable and the game owner. The owner changed the next player's code to check its inventory first. Both players had the same recorded instructions for these two drill placements.

| Wall time from order accepted to matching placement | 106, earlier helper | First 103, inventory check |
|---|---:|---:|
| Second drill, inputs 397 to 418 | 21.001 s, one failure | 2.717 s, first try |
| Third drill, inputs 623 to 673 | 4.685 s, one failure | 5.186 s, first try |

The checks avoided two failed attempts. Only the first interval was faster. The same three rocks returned 120 stone to 106 and 96 to 103. A player needs to track how much it actually picked up, how much it has already spent and which orders have finished. The [practice evidence](../work/practice/READ-EVIDENCE.md) includes the selected receipts and a small checker that recomputes both intervals.

## Why the iron lead faded

By minute six the game confirmed all 16 Zaspar iron drill and furnace pairs in 106, with 589 plates taken out. The human had already moved on to copper. The practice player was still building coal mines. A single inferred mining target at (24, −78) took 54.780 wall seconds before cancellation, with no returned items. The human held the mining control there for 1.2 seconds. Two nearby requests found nothing to mine. Check a target before committing time to it.

From 7:18.5 to 7:48.3, iron stayed at 719 while coal increased from 325 to 491. The player then delivered coal to an iron furnace and its drill. The next sample showed 720 plates. Eight furnaces on the east side had each received only three coal by minute six. That can smelt about 41 plates each. The player had already taken 41 from one. This timing and fuel budget point to a delivery problem. We did not measure the remaining fuel in every machine.

**The next rule to test is to budget fuel for the return trip.** Before leaving, check that each productive drill and its furnace can run until the next visit. A cold pair working at 15 plates a minute needs roughly five coal in the drill and three in the furnace to cover two minutes. Subtract usable fuel already there. Prioritize the pairs supplying the next build. A blocked output or a furnace with no incoming ore needs a different repair.

At ten minutes, 106 had made 991 iron, 120 copper and 60 burner drills. Zaspar had made 1,755 iron, 552 copper and 51 burner drills. Copying all 60 orders cost nine additional furnaces and 81 iron plates including the gears. Fable's updated reference guide caps the new drills at 51. The cap still needs a full practice test. At game time 10:09 the latest linked move was only 5:38 into the recording. Judge progress by the move actually reached.

## Two false placements in JeHor's opening

Run 105 matched 56 of 59 sites in the opening. JeHor marked two furnace plans at (−22, 45) and (−20, 45). The player built both as real furnaces. Later the game refused the two drills meant for those locations. This left 12 of the 14 iron pairs connected by minute six. The six copper pairs were connected. The missing stone chest went down later.

**The new player corrected both placements.** The game owner based the next JeHor challenger in seat 101 on 105's own action history. Attempt 1e4b5be7 skipped the two temporary plans, inputs 659 and 662. Both drills went down on the first try. The game confirmed both directions and fuel deliveries to both pairs. The player collected 31 iron plates from the west furnace and 18 from the east. The job logs show no manual ore deposits there. All 38 burner drills, 20 furnaces and the stone chest matched the 59 expected resource sites. This does not count the separate power installation. In minutes four to six the player made another 403 iron plates, compared with 416 for JeHor. The earlier 101 attempt made ten more iron by minute six but 70 less copper. The differences between these attempts include both worker decisions and resource yields. At full output the two pairs can supply up to 30 more iron plates per minute. This is a local correction. We have no measured launch benefit.

| JeHor input | Purpose | 105 | New 101 |
|---|---|---|---|
| 659 and 662 | Mark two possible furnace locations | Built two furnaces | Kept both locations clear |
| 1429 | Place a drill at (−22, 45), facing west | Blocked | Built and fueled |
| 2116 | Place a drill at (−20, 45), facing east | Blocked | Built and fueled |

This run also showed why the player must preserve the meaning of a command like “craft as many as possible.” At input 508 the earlier player had mined 182 stone. The new one had mined 162. Each had committed 130 stone to the first 26 furnaces. The new player copied the previous order for ten, saw it fail, and then successfully ordered the six it could afford.

## What the coach should check at the switch to electricity

| By 12 game minutes | JeHor | 105 | Zaspar | 106 |
|---|---:|---:|---:|---:|
| Iron plates made | 2,319 | 1,546 | 2,463 | 1,097 |
| Copper plates made | 715 | 625 | 792 | 328 |
| Electronic circuits made | 164 | 62 | 192 | 10 |
| Labs made | 3 | 3 | 3 | 1 |
| Red packs made | 65 | 28 | 66 | 5 |
| Red packs consumed | 54 | 27 | 52 | 0 |
| Electric drills made | 23 | 0 | 15 | 0 |

Run 105 had three labs. Its first direct delivery came by 8:42. The electric mining research request went in by 6:33. The first sample confirming the technology was at 12:34.9. Once a lab is available, the coach should watch whether red packs are being consumed and whether the right research is advancing.

Run 106 had produced 2,000 coal by minute 12. Its first confirmed boiler delivery came by 11:27, and the first direct lab delivery and electric mining request came by 12:23. Building another coal mine would not have fixed this delay. Prioritize carrying fuel to power, then supply the lab and prepare gears and circuits for the first electric drills.

Both humans ordered their first electric drills by hand. Test a small first batch as soon as the research completes and the materials are available. Count the time until three working drills actually supply furnaces, then until 15 do. Compare actual plate output alongside lab consumption.

### Work backward from the first electric drill

The Watch team checked the first set of attempts that got this far. With Automation first and electric mining second, the two technologies need 35 red packs and 350 seconds of work by a lab running at normal speed. Even a generous calculation that ignores power outages and transport delays found that none of the five had the necessary combination of labs and packs by the first recorded drill order.

* **Make the first 10 packs and feed them into Automation.** Start research as early as possible. A pack still in a backpack cannot advance research.
* **Power the second lab and supply the next 25 packs.** With no progress yet on electric mining, a conservative split of 13 and 12 gives the slower lab 130 seconds of work. To match JeHor's first drill order at 10:33.7, that batch should be running by 8:23.7. To match Zaspar at 10:25.5, aim for 8:15.5. Allow extra time for any interruption. If the first lab has already done some of the work, subtract completed research before calculating the remaining time.
* **Use research time for the next build.** Collect the iron, copper, circuits and gears. Check power and the intended route for ore. Compare the number of drills needed with those already placed, in inventory or funded in the queue. The same drill should enter that count only once.

In the first attempt in seat 101 (6dbbc8ef), the player had made 35 packs by 9:29, but only 31 reached the one lab before JeHor's first drill order. This player needed both another working lab and another delivery. In 105 only ten packs had been made by the target. In 106 a lab had yet to be made by Zaspar's target.

### A specific production order to test

The Watch team's candidate for that earlier 101 position is **six more red packs, a second lab, then 19 packs**. This gives the first lab work while the second is being made. The bill is 37 gears, 12 loose iron plates and 40 copper plates when starting without belts or circuits. With no gears, the iron cost rises to 86. I counted 84 copper taken and 35 consumed, leaving an estimated 49. Gears made minus gears consumed rose from 31 to 41 over the samples around the decision. Check the backpack before each order and preserve the parts needed to finish it.

In this example the first lab has a head start. Give it six packs after Automation. Supply the new lab with three, then split four groups of four evenly. This puts 14 into one and 11 into the other. It depends on the second lab being powered by 8:30 and the first already working on electric mining. With a ten-second delivery allowance the Watch team's model finished at 10:29.8, about four seconds before JeHor's first order. A 15-second allowance missed it. This timing is a proposal. No observed run has validated that exact sequence.

### What actually happened in the revised player

Run 105 used the prepared opening through input 237. The player then selected and grouped actions from JeHor’s plan. The new challenger 101 learned from 105’s own successful actions through the third lab, with corrections and local recovery. The runner owner confirmed that practice continues after the record target if the player remains healthy. Practice has a separate 16-hour limit.

| Measured result | Run 105 | New 101 | JeHor |
|---|---:|---:|---:|
| Electric mining research first observed | 12:34.9 | 11:44.3 | Unknown |
| First electric drill made by | 13:31.2 | 11:57.3 | 10–12 min |
| Tenth electric drill made by | 14:41.5 | 12:49.7 | 10–12 min |
| Iron at 12 min | 1,546 | 1,797 | 2,319 |
| Red packs consumed at 12 min | 27 | 40 | 54 |
| Iron at 14 min | 1,925 | 2,350 | 3,630 |
| Iron at 16 min | 2,632 | 3,070 | 4,941 |
| Copper at 16 min | 937 | 801 | 1,228 |
| Electric drills made at 16 min | 19 | 12 | 37 |

The first five drills went down by 12:07.1, the next five by 13:17.3. The next two were installed near the boilers. At minute 16 the new player had consumed 82 red packs, compared with 78 in Run 105 and 120 in the record. Reaching ten drills took 920.5 elapsed seconds in the new player and 1,054.5 in 105, counting startup. Multiple decisions and game conditions changed, so these differences do not isolate a coaching effect.

**The delay started before research.** In the new 101 the first lab went down by 6:48.4. Four packs were available by 6:50.4. The player waited until 7:20.9 to put in ten, without a change of position. By 7:34.3 it had ordered chests, poles, eight inserters, 25 circuits and 40 gears. It ordered nine more red packs by 7:58.5. At 8:59.5 the production counter was still ten. Reserving materials alone left the handcraft queue occupied.

By 6:23 the logs showed 708 net iron and 156 net copper picked up. Even after subtracting everything consumed up to the first ten packs, an estimated 204 iron and 121 copper remained. A second lab plus another 25 red packs from scratch costs 86 iron, 40 copper and 159 seconds of handcraft time. This is a different position from the earlier 101. The six-pack proposal above was never executed here.

**For the next attempt**, test an earlier second lab. Feed four packs into the first lab when available, four more on the next visit and keep two for the second lab. Check that the second lab is powered and working before leaving. With those first ten funded, queue the second lab directly behind them. Leave time to order three assemblers when Automation finishes. Supply them with 9, 8 and 8 gears and the same amounts of copper, then start lab three. Watch’s timing calculation puts electric research at 10:16.9 with a five-second allowance for each visit, or 10:31.9 with ten seconds. The latter leaves under two seconds before JeHor’s first drill request. It assumes successful pickups every 20 seconds, adequate power, and four more assemblers funded on the next trip. This is a proposed sequence. Judge it on working drills and later output, as well as unlock time.

### An earlier refill could replace 45 seconds of handcrafting

Run 101 put 50 copper plates into each of two cable assemblers by 9:52.1. The next four pickups returned 72, 74, 24 and 26 cable. That accounted for 196 of the 200 cable those plates could supply. By 10:42.2 the player had also added 40 copper to each of three red science assemblers already supplied with 45 apiece. The cable assemblers received no more copper until 15:13.9. By then the player had already ordered 90 cable crafts by hand. At minute 14 all 120 electronic circuits produced so far had been consumed.

At the last cable pickup, check the red machines first. If they have enough remaining copper to cover the next trip, **divide the next 120 plates differently**. Put 45 into each cable assembler and ten into each red assembler. Collect the cable on the next trip past the power plant and iron furnaces. The same 90 plates can yield 180 cable, enough for 60 circuits. At half a second per cable craft that could free 45 seconds of the handcraft queue. Check the actual output and subtract it from later orders. Time spent collecting cable and any delay to research count against the benefit. The effect on launch time is unknown.

### What happened when seven drills started

Run 105's first electric drill was made by 13:31.2. At 13:57.9 the receipts confirmed seven at their recorded sites. The player built the line in stages. Furnaces and belts were already going down before the drills. Twelve more inserters and five power poles followed.

| Whole factory | Before, 59.45 seconds | After, 61.2 seconds |
|---|---:|---:|
| Iron ore mined | 179 | 396 |
| Ore per minute | 181 | 388 |
| Iron plates made | 187 | 338 |
| Plates per minute | 189 | 331 |

Seven electric drills can add 210 ore per minute at full power. The measured increase was about 208. The whole factory also made 143 more plates per minute. This supports testing the earlier switch. Power, transport and inserter changes were happening at the same time. No launch-time gain is established.

### The next problem was copper

In 105 the copper plate counter stayed at 962 for at least 324 game seconds, from 17:06.0 to 22:30.5. Over the same interval the factory consumed 308 copper plates from earlier production. Iron went from 3,293 to 5,830. Copper mining picked up again before the smelters produced more plates. By 20 minutes the factory had made 216 circuits against JeHor's 954. Copper starvation alone cannot explain that gap, since the player still had copper to spend.

| By 20 game minutes | JeHor | 105 | Zaspar | 106 |
|---|---:|---:|---:|---:|
| Electric drills made | 86 | 22 | 56 | 15 |
| Iron plates made | 9,319 | 4,714 | 9,198 | 2,616 |
| Copper plates made | 2,512 | 962 | 2,503 | 1,004 |
| Circuits made | 954 | 216 | 1,080 | 122 |
| Red packs consumed | 192 | 156 | 173 | 76 |

The coach should check two things before switching attention away from copper. Is there enough accessible stock for the next circuit batch? Is the replacement line actually delivering plates? If the stock is adequate, work on turning it into circuits. If it is low and the next line is still idle, keep the original copper furnaces running until the new line delivers.

### A candidate improvement on the human route

Fable's notes on [JeHor's commentary around 18:57](https://www.youtube.com/watch?v=UYXo0P8adpE&t=1137s) suggest he realized he was about five drills short. The auto-captions and the video offset are approximate. Input 20139 requested the maximum craftable number of electric drills at 18:41.1 game time. Input 20480 requested exactly five more at 18:55.2. A player could count the next row's shortfall before placing the first order. This is a specific hypothesis to test. The inputs do not establish wasted seconds or a mistake in the human run.

Game time and elapsed time differ substantially. The samples just before game minute 12 arrived after 884.3 elapsed seconds for 105 and 894.1 for 106. A faster strategy still has to overcome that overhead to beat a real-time target.

### How closely the players followed the recordings

[JeHor comparison by game minute](../work/practice/parity_105.csv) · [Zaspar comparison by game minute](../work/practice/parity_106.csv)

Run 105 matched all seven initial locations at minute one. At minute two it covered all 18 expected locations and had the two extra furnaces. Run 106 matched the four expected locations at minute one and all six at minute two. At minute three it covered 11 of 29, with a placement near the boundary. Both players were already behind on iron at the first two-minute production check.

For each minute I compared successful placements, minus confirmed removals, with the item and center of recorded building requests. After the opening these comparisons also include buildings such as pipes and boilers. The 59-site JeHor check uses only the opening resource system. The all-building comparison includes nine more locations by minute six. Unobserved destruction, dragged placements and unavailable human state can affect these counts. The human save has production every two minutes. Blank reference cells mean no observation. Location overlap cannot establish identical play.

## Why the recording gets ahead of the player

Each agent starts on the original terrain migrated to the practice engine and issues ordinary commands. Walking, held items and machine inventories vary. If a request fails, the agent has to recover. JeHor and Zaspar could also start several things while moving. Copying the order of their clicks does not reproduce that timing.

| First 20 game minutes | 105 | 106 |
|---|---:|---:|
| Recording position reached at minute 10 | 7:32 | 5:31 |
| Recording position reached at minute 20 | 13:51 | 10:49 |
| Building jobs issued | 83 | 160 |
| Placements attempted within those jobs | 421 | 261 |
| Estimated share of building time spent walking | 84% | 84% |
| Recorded walking time across all jobs | 479 s | 394 s |
| Estimated time with no action request outstanding | 510 s | 559 s |

The position is the timestamp of the last successful linked action outside research. It can skip events, and missed or failed operations can put the factory behind even at a matching timestamp. Research orders are excluded because the player can queue them out of sequence. Time outside action requests may include observation, decisions, production and research. Short jobs fall between telemetry samples. The evidence archive includes timing bounds and exact wall durations.

**The next timing test** should group buildings reachable from one standing position and check the whole batch is funded. Use the walks to queue handcrafts. Compare walking distance, completed sites and production. Run 105 already averaged five placement attempts per building job and still spent 161 seconds walking during builds alone.

[Action durations](../work/practice/throughput.csv) · [Minute-by-minute progress](../work/practice/pace.csv)

[See the four-minute research gap and Zaspar’s copper problem](Where%20the%20records%20lost%20time.md)

## The 35-lab update

Run 105 reached 35 labs made with 41 green packs used by game minute 44. Two minutes later it had used 103. Run 106 reached seven green packs used by minute 46. [The five checkpoints](Five%20checkpoints.md) show the 32-lab handcraft order shared by both runners and the research throughput needed next. The game owner stopped the improved 101 attempt ending in 1e4b5be7 after 19:13.9 game time with zero rockets. It remains an unsuccessful attempt. A separate attempt ending in 8e08490e made 68 iron by 1:59.6 and 364 by 3:59.6, against JeHor’s 61 and 361 at the respective boundaries. That lead did not hold. By 5:58.62 it had made 635, versus 656 in the previous 101 and 777 for JeHor.

## Why a large factory can still miss the rocket

In an earlier check, both players following recorded inputs had unlocked green science and steel. Neither had produced a single green pack or steel plate. Two challengers had produced and used both with just five electric drills each.

| Practice player | Game clock | Electric drills made | Green made | Green used | Steel made | Steel used |
|---|---:|---:|---:|---:|---:|---:|
| 105, JeHor plan | 38:19 | 90 | 0 | 0 | 0 | 0 |
| 106, Zaspar plan | 39:04 | 55 | 0 | 0 | 0 | 0 |
| 102, JeHor challenger | 35:16 | 5 | 472 | 312 | 184 | 30 |
| 104, Zaspar challenger | 50:15 | 5 | 475 | 385 | 60 | 30 |

These are separate interim readings at different game times. Recent successful build requests in 105 and 106 corresponded to 21:49.6 and 18:42.3 on the human recordings. The first explicit green recipe settings were at 23:34.8 for JeHor and 30:47.1 for Zaspar. The recording can therefore postpone a useful action long after a technology becomes available to the player. The recent build markers do not prove that every earlier step was done or that the recording was the only cause.

**Use the actual unlock to start the next product.** For a challenger, start one powered assembler with five belts and five inserters when available. Check that a green pack reaches a lab with red packs and that research uses it. At the next funded opportunity, give a separate fueled furnace iron plates for steel. Watch verified that Run 102 used an automatic lab connection and Run 104 transferred its first green pack by hand. Both consumed steel. Then scale the supply while mining continues. Neither approach has yet demonstrated a launch.

## Earlier random-map evidence

The clearest missed opportunity is the decision to stop adding coal-powered drills. In Test 39, the player placed every building it attempted before six minutes. It stopped ordering burner drills by 2:51, then ordered gears, power equipment and a lab. Its factory used five red packs by six minutes and made 195 iron plates. Zaspar’s factory made 832. These were different maps. The evidence identifies where the opening diverged, without isolating a coaching effect.

| At or just before six game minutes | Test 30 | Test 39 | Zaspar |
|---|---:|---:|---:|
| New burner drills made | 9 | 6 | 51 |
| Burner drills placed, including starter | 10 | 7 | 52 inferred sites |
| Stone furnaces placed | 9 | 5 | 24 inferred sites |
| Iron plates made | 326 | 195 | 832 |
| Iron picked up from furnaces | 212 | 149 | Unknown |
| Iron taken from wreckage | 8 | 4 | Unknown |
| Reference opening reproduced | No | No | Human run |

Both tests used random Default maps. Test 30's last sample before six minutes was at 5:58.1 and Test 39's was at 5:59.6. I counted placements and pickups only if a later sample still preceded six minutes. Test 30 was stopped by the operator. Test 39 failed when the agent ended its turn before the game confirmed victory. Neither launched.

## The first live practice evidence

The race owner started Test 104 on the archived Zaspar start migrated to 2.1.28, with one engineer and the ordinary player controls. It is an independent challenger. The player mined a ship, three pieces of wreckage and a huge rock. The game returned eight magazines, five iron plates, 47 coal and 29 stone. The first drill faced south at (36, −65), feeding a furnace at (36, −63). They received nine and five coal. Zaspar’s opening drill faced west at (29, −74).

The game first reported fresh iron by 1:12.4 of active game time. By 1:39.3 it reported eight new plates, three gears and one new burner drill. These early receipts show ordinary production, without establishing a victory or a coaching benefit. The starting scene and loading time count separately toward total practice time.

### Where Test 104 lost pace

| Game minute | Test 104 iron | Zaspar iron | Test 104 new burner drills | Zaspar new burner drills |
|---|---:|---:|---:|---:|
| 2 | 18 | 54 | 2 | 2 |
| 4 | 134 | 356 | 7 | 28 |
| 6 | 254 | 832 | 9 | 51 |

The game confirmed all 20 early placements. Four drills fed four iron furnaces. The bot collected 58, 52, 45 and 42 iron plates from those furnaces. Its fifth furnace produced copper. From just before minute four to just before minute six, the iron counter increased by 120. This is consistent with the 60 plates per minute that four working burner drills can supply. Zaspar produced 476 in two minutes, consistent with 16 iron pairs. The immediate problem is how many working pairs the bot leaves behind when it moves on to power and science.

The matched samples are at 1:59.0, 3:59.7 and 5:59.4 for Test 104. The last was observed 430.2 seconds after practice startup. Human counters are at exact even minutes. The check counts a placement only if a later sample still precedes six minutes. New drills made, installed drills and iron-producing drills are different counts. The next check for the agent replaying Zaspar is whether it can place and fuel his 16 iron pairs, then sustain roughly 240 iron per minute without starving coal or stone. The independent challenger has a different policy.

## What made the human runs fast

The opening wrecks offered eight plates on each map. We checked the opening requests against the archived maps loaded on the practice engine. JeHor contacted five distinct wrecks holding eight plates. Zaspar's first contact was a ship with ammunition, the next was empty, and the next four distinct wrecks held 3, 2, 1 and 2 plates. Counting each repeated click as more iron would give 17 for Zaspar. The bot needs an actual inventory increase before it commits plates to gears.

Both players then turned their first 15 electric iron drills into the supply for 24 furnaces. Each drill can deliver half an ore per second. Each furnace consumes one every 3.2 seconds. The two sides balance at 7.5 items per second, enough for **450 more iron plates a minute**. JeHor’s original 14 coal-powered iron drills could contribute another 210 per minute. The resulting 660 prediction agrees closely with 655.5 actual plates per minute in both the 12–14 and 14–16 intervals. This is a whole-factory check. Each furnace's contribution was not separately measured.

JeHor requested the first output arm about 149 seconds after the last input arm. He made 148 transfer requests at the new furnaces before that first arm. Zaspar waited about 29 seconds, making 43 transfer requests at his old burner furnaces and none at his new row during that gap. This suggests a useful decision for the coach. Work out which plates the player can spend during the transition and whether any other machine is ready to use them automatically.

## Why a replay follower can get stuck

At 29.2 seconds Zaspar clicked to place his second burner drill. He had already used his starter, and he had yet to order another. A bot that stops here until a spare turns up will wait forever. The next five transfers target the first furnace. The first new drill order follows at 31.25 seconds. The same drill position appears again at 33.47 seconds.

Eight salvaged plates cover three gears with two plates left. The drill costs those gears, three loose plates and a furnace. Collecting one newly smelted plate closes that gap. A bot should check its actual inventory, keep trying the actions that supply the missing item, and return to the placement when funded. The replay alone cannot establish which click succeeded.

## One idea we ruled out

We tested five drills feeding eight furnaces in a simplified timing model. Each version began with the same stock and the same working downstream consumer. Over 180 seconds, immediately finishing the output line delivered 369 iron plates. Making a manual sweep before finishing it delivered 330. Postponing the same investment lost 39 plates in this case. The manual option improved as the downstream consumer slowed. The result depends on walking time, available power, balanced ore delivery and actual consumption. It gives no measured change in launch time.

## What would count as beating a time

The original Zaspar replay requested launch at tick 425557 and the native observer saw victory at 426719, 19.37 game seconds later. The bot gets credit only when the game reports a new launch after the baseline with victory and no continuation. Practice time includes startup. The 2.1.28 practice map uses the original starting world, with possible differences in later terrain, timing and simulation. It is a separate exercise from an official record attempt.

The finished-run checker reports unsuccessful actions and missing results. Skipped actions that never reached the game need the driver's own log. It compares the actual center and direction of each successful build, the order, fuel transfers and plate pickups. It separately reports smelting and science consumption. It can flag the first missing or reordered site. A shared site alone cannot prove the player followed a strategy. Compare the assigned plan, its recorded job identifiers and the successful actions before attributing a result. There is no credible estimate of attempts per record from this evidence.

[Open the six-minute maps](First%20six%20minutes.html) · [Read the source guide](../../../runtime/records/README.md) · [See the matched action checks and model assumptions](../work/practice/READ-EVIDENCE.md)
