# Opening salvage reconciliation

Both records target wrecks that collectively hold **eight distinct iron plates** in the archived 2.1.28 practice observations. The original records come from different versions. These counts describe practice stock at matched sites. They establish neither historical inventory nor successful collection.

| Recording | Transfer requests | Plate sites | First plate contacts by tick and stock | Repeats | Other contacts |
|---|---:|---:|---|---:|---|
| JeHor 2.0.28 | 6 | 5 | 149 × 2, 168 × 1, 181 × 1, 197 × 2, 209 × 2 | 1 | None |
| Zaspar 2.0.77 | 13 | 4 | 129 × 3, 149 × 2, 177 × 1, 210 × 2 | 7 | Ship with 8 magazines at tick 40, empty wreck at 126 |

JeHor's tick 192 repeats the tick 168 site. Zaspar repeats the tick 177 site at 183, 193, 207, 216 and 227, and the tick 210 site at 221 and 234. Summing every transfer against unchanged stock would overstate the plate totals as 9 and 17. All 19 transfers have a unique point containment match against a recorded wreck container, with top and left edges included and opposite edges excluded. No nearest-neighbor substitution was used. At Zaspar tick 149 the recorded point is inside the two-plate box, but rounding it to the center of its containing tile puts it outside. The tile still intersects the box.

The practice logs show unchanged positions, boxes and stock for all 12 wreck pieces per map at ticks 0, 40, 353 and 751. Without manual cutscene cancellation, tick 751 was the first character observation. Both players then had zero iron and none of the plate wrecks was reachable from spawn. An earlier historical transfer does not establish that a practice character could act on that same tick.

## First mining request

| Recording | Tick and byte | Selection point | Floored selection | Observed huge-rock center | Floored center | Center distance | Selection point in box |
|---|---|---|---|---|---|---:|---|
| JeHor | 339 / 56141 | (−32.5, 6.5) | (−33, 6) | (−31.375, 6.9375) | (−32, 6) | 1.207075 | Yes |
| Zaspar | 390 / 32534 | (−36.5, −19.5) | (−37, −20) | (−35.6875, −18.3125) | (−36, −19) | 1.438858 | No |

Zaspar's selected point lies 0.08984375 tile above the box. Both floored selection tiles intersect exactly one observed rock box. Both rock centers fall outside a one-tile radius and inside 1.5 tiles of the historical point. The Zaspar rock remains an area candidate only. Both probe prototypes list 24–50 stone and 24–50 coal per huge rock. Realized amounts are unknown. The next recorded stop-mining ticks are 711 and 767 respectively. A stop does not prove the result.

## Why lookup differs

The public wrapper in `autorio/factorio.py` exposes `observe_entities`, `mine` and `extract` at lines 368, 420 and 448. In the inspected source, `src/server.ts` around 2098 passes numeric mining coordinates on without rounding. `factorio-mod/autorio-control/control.lua` lines 46–61 and 239–245 query a 1×1 area beginning at the submitted coordinates. Mining filters valid minable targets by optional kind and name, scores nonresources ahead of resources with squared distance to the square center, and breaks ties deterministically. Native reach is a separate check. Observation uses a similar area at `server.ts` line 1107. Extraction around lines 1066–1085 and 2412–2427 approaches an entity, resolves the closest eligible nonresource to the square center, and checks reach and contents. A requested tile and an entity's floored center can differ. Python floor also differs from truncation toward zero for negative coordinates.

The CSV compares the actual replay point, a 1×1 square at its floor, and a 1×1 square at the raw coordinates. The square tests use positive overlap of archived boxes. They cannot reproduce an engine lookup with unrecorded competing entities. Inventory columns refer only to observed stock. Use the unique capacity columns for sums.

## Reproduction

Run `python3 -B salvage_match.py` from this directory. It reads both historical `work/tracks/*_targets.json` files and the sibling `work/initial-practice/wreck-evidence.json`, verifies the two recorded log hashes, cross-checks the static pieces and rocks, and rewrites only `salvage_match.csv`. Coverage ends at the first mining request per recording. No engine, API request or player communication is involved.
