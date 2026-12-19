# Squad variants (bench-external only — never submitted)

Drop each candidate as ONE standalone file `variants/<name>.py` honouring the
same contract as `main.py` (`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`, one
input file per invocation, exact `.out` bytes, no stdout/stderr). Name it
`waveNN-<agent>-<idea>.py`. Do not edit `main.py` — it is the frozen wave15
baseline every run is paired against.

## Run

- Push to `bench-external` touching `variants/**` → workflow
  `.github/workflows/bench-squad.yml` runs automatically (rounds=11,
  dev+final64, all variants).
- Or dispatch manually, optionally filtered:
  `gh workflow run bench-squad.yml --ref bench-external -f rounds=9 -f only='wave16-*'`
- Read the table in the run's step summary / log, or download the
  `bench-results-shard-0` artifact JSON. `d` columns are the paired trimmed
  delta vs wave15 in the same rounds (negative = faster); `aa-wave15` is an
  A/A control (main.py measured twice) — its delta is the noise floor.
  A variant that fails exactness shows FAIL and is skipped in timing.

## Cost / hygiene

Each variant adds ~1.5 s to a rounds=11 run (13 files x 12 passes incl. warmup);
the fixed container/checkout overhead is ~20 s. Delete stale variants so the
squad run stays fast. For >~60 variants dispatch with
`-f shards=4 -f shard_list='[0,1,2,3]'`.
