# Skyscrapers Blitz solver — descending-height bitboard

[![make.fun · u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3](https://make.fun/badge/u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3.svg)](https://make.fun/bounty/u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3?utm_source=github&utm_medium=readme&utm_campaign=u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3)
[![rank](https://make.fun/badge/u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3/dwikabimantara99/skyscrapers-blitz-solver/rank.svg)](https://make.fun/bounty/u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3)
[![reward](https://make.fun/badge/u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3/dwikabimantara99/skyscrapers-blitz-solver/reward.svg)](https://make.fun/bounty/u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3)

Bounty: https://make.fun/bounty/u-namduong-dev1809-skyscrapers-blitz-fastest-python-d43d9ff3

Python 3.13 stdlib-only program. Reads one input file from
`MAKEFUN_INPUT_DIR` (default `/input`), writes the solved grids to
`MAKEFUN_OUTPUT_DIR` (default `/output`).

Algorithm: place heights h=N..1 layer by layer, each layer a rook
placement (one cell per row/column). Within a layer the line states
of unused rows/columns are frozen, so each row's effective mask
(row visibility mask filtered by the column masks) is built lazily
inside the MRV scan and cached for the layer; MRV counts are then
exact and candidates need no column check. At N=8, MRV ties follow
the attempt's value order: the smallest candidate mask on
least-significant-bit attempts, the largest (via xor with the
reversed-order mask) on most-significant-bit attempts. Row/column
line state is packed as
`occ|cntA<<8|cntB<<12`, snapshotted per recursion frame and
restored on failure; forced placements and layer transitions run
in a tail loop in one frame instead of recursing. Visibility masks
depend only on `need = clue - visible_count` and the frontmost
occupied position, so they come from an 81-byte table (bit-reversed
twin for the other side); clue 0 is a wildcard. After the h=2 layer
every line has exactly one empty cell and the h=2 checks already
forced the final visible counts, so height 1 is the complement
board. A node-budgeted restart portfolio over orientation and
candidate order (budgets 550/3200/200/4000/unbounded, the 200 a
probe, tie-breaking following value order) guards the
search tail; only the final unbounded attempt may declare
unsatisfiable. The grid is materialized only at the end.

Original implementation written in-session.
