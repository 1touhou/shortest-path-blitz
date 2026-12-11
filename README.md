# Shortest Path Blitz

[![make.fun · u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![rank](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/1touhou/shortest-path-blitz/rank.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)
[![reward](https://make.fun/badge/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6/1touhou/shortest-path-blitz/reward.svg)](https://make.fun/bounty/u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-shortest-path-blitz-fastest-solver-wins-2c8a95d6)

Fast exact shortest paths in pure Python 3.13 (standard library only).
`main.py` reads the single case file from `MAKEFUN_INPUT_DIR` (fallback
`/input`) and writes one exact integer answer per query to
`MAKEFUN_OUTPUT_DIR` (fallback `/output`), `-1` for unreachable targets.

Method:

- The whole input is parsed as one array of exact ints with the C JSON
  scanner (separators turned into commas), falling back to
  `map(int, data.split())`.
- Queries are grouped by source with repeated `(s, t)` pairs deduplicated;
  `s == t` answers 0 directly.
- Adjacency is stored as packed ints `(weight << 15) | target`; self-loops
  are dropped (they can never shorten a path). Heap keys are packed the
  same way, `(distance << 15) | node`, so the heap holds plain ints.
- One Dijkstra search per distinct source. With sparse targets it stops
  as soon as every target is settled; with dense targets it settles the
  whole reach and fills answers afterwards. When all weights are tiny
  (max ≤ 64) it switches to Dial's bucket queue — one list per distinct
  distance present, a small heap over those distances, 0-weight edges
  draining through the current bucket.
- Distance arrays are fresh per source when there are few sources, and
  reset via a touched-node list when there are many, avoiding
  O(sources × nodes) initialization.
- All arithmetic is exact Python integer arithmetic, so answers past
  2^53 stay exact.
