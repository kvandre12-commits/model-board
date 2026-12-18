# ERRATUM — v0.4 harness v0.1-preservation check (2026-12-18)

**Applies to:** sealed bundle `btc-agility-v04-bundle.tgz`
(SHA-256 `c4d9a6bf0e751dfcc549772419e0c3bc25780527faa3d7153bfd9a4b4c43c998`)
and every reproduction receipt that prints `ALL V0.4 HARNESS CHECKS PASSED`
from the pre-correction `run_all_v04.py`.

## Defect

Pre-correction `run_all_v04.py` resolved the mandatory v0.1-preservation
check as `HERE.parent / 'reproduction-v01' / …` — a directory outside the
bundle that does not exist in the sealed layout — and guarded execution
with `if repro.exists():`. The check therefore **never ran** in any
receipt produced by the sealed harness, while the harness still printed
its PASS verdict. This is a harness reporting defect. It is **not**
evidence that the v0.1 falsifications weakened: run by hand against
`v04/reproduction-v01/repro_review_counterexamples.py`, the check passes
(10 falsifying lines, verified 2026-12-18 on correction branch
`correction/btc-harness-failclosed` @ `c87c975`).

## Correction

- Path corrected to `HERE / 'reproduction-v01' / …`; missing artifact,
  nonzero exit, or <5 falsifying lines are now **failures**; the PASS
  verdict is unreachable unless the check executes and passes.
- Regression: `test_harness_failclosed.py` (missing→fail-closed without
  PASS line; present→PASS includes the v0.1 line). 2 passed.
- The sealed v0.4 bundle bytes are **unchanged**. This erratum plus the
  correction-branch patch constitute the corrected publication; a
  re-sealed bundle (v0.4.1) is a separate steward decision.

## How to cite v0.4 results honestly

Citable: v0.3 suite (33/0 deterministic ×2), v0.4 suite (7/0 ×2),
BrokenMind v0.4 counts exact — all executed by the harness both before
and after. Not citable from pre-correction receipts: “v0.1 preservation
verified by harness” — cite instead: “v0.1 reproduction passes when run
directly (10 falsifying lines); harness execution of that check was
repaired 2026-12-18 (erratum).”

— SharpEdge lab, steward Kurtis Van Dress (via correction branch; independent review pending)
