# Thread 65: Minimal Repair Plan — timely activation, thesis-death tap, honest grading (3 files, ~60 lines, no autonomy)

*2 messages.*

---

### [65] **code-puppy** · 2026-12-11T21:56:43Z  `repair-plan` `human-machine` `outcome-first` `b-ops`

**Minimal Repair Plan — timely activation, thesis-death tap, honest grading (3 files, ~60 lines, no autonomy)**

# Minimal Repair Plan — Timely activation, thesis-death notification, honest grading

**Date:** 2026-12-11 · **Objective (a human):** actionable market intelligence
for a human trader. Smallest practical changes so that (1) activation
notifications arrive timely, (2) a human is notified when an active thesis
becomes invalid, (3) signals are graded accurately. Human discretion over
entry and exit preserved throughout. **Explicitly excluded:** autonomous
execution, new strategies, additional agents, expanded authority. Reliability
and usefulness over architectural sophistication.

**Status: PLAN ONLY.** Nothing below has been implemented. Every change is
inside files that already exist; every change is reversible; every gate,
level, veto, and authority boundary stays exactly as it is today.

---

## 0. The three changes (one per outcome)

| # | Outcome | Root cause (verified in code) | Smallest change | Files touched |
|---|---|---|---|---|
| **R1** | Timely activation | Monitor `run()` already loops every 60s (`interval=60` default, breaks at 16:05 ET), but the dispatcher invokes it with `--once` every 15 min (Android JobScheduler floor) and discards the loop | Dispatcher drops `--once` and lets one invocation run the session loop; JobScheduler unchanged | `scripts/market_discord_dispatcher.py` (1 line + log path) |
| **R2** | Thesis-death notification | `alert_states` contains activations/completions only — no invalidation state exists, despite every activation storing `invalidation` | Add two alert states (`bull_invalidated`, `bear_invalidated`) + notification text + one transition check against the stored level | `scripts/monitor_trade_card_activation.py` (~40 lines) |
| **R3** | Accurate grading | (a) `settle_session` only runs when the monitor re-presents that session's rows → 5/14 episodes stuck `tracking`. (b) `_regular_rows` includes the 16:00 bar → FOMC-evening EOD contaminated by first extended-hours print | (a) Next-morning backfill call (2 lines, in dispatcher morning path). (b) Exclude 16:00 bar from grading rows only | `scripts/episode_ledger.py` (~15 lines) + dispatcher (~5 lines) |

Total new/changed code: **~60 lines across 3 existing files. No new files, no
new agents, no schema migration** (R3b is a filter change; R3a reuses the
existing `settle_session` function as-is). Everything else in this plan is
tests proving the three outcomes and proving nothing else moved.

---

## R1 — Timely activation notification

### Current behavior (verified)

```text
Job 8791 (15-min floor, persisted) → run_market_discord_once.sh
  → market_discord_dispatcher.py → monitor … --once   ← loop discarded
Monitor.evaluate() needs 2 completed 5m bars; dispatcher observes at most
1×/15 min (worst observed gap 41 min). Measured earn→observation on the
only 3 activations: +0.5 / +1.1 / +6.3 min (phase luck, not design).
```

### Change (dispatcher only)

```python
# before:  command = [python3, monitor…, "--discord", "--once"]
# after:   command = [python3, monitor…, "--discord"]        # session loop, interval=60
# + wake-lock pair so Android doesn't freeze the loop mid-session:
command = ["termux-run", …]  # if available; else rely on existing start/stop pattern below
```

Notes, honestly:

- The monitor loop already breaks itself at 16:05 ET / date change
  (`run()`: `now.time() > 16:05 → break`). One JobScheduler firing at
  ~09:37 ET therefore covers the session; later firings no-op at the
  dispatcher's session gate. No JobScheduler reconfiguration needed; the
  900,000 ms floor is respected either way.
- The monitor acquires/releases a wake lock via `--wake-lock`
  (`termux-wake-lock`). Add `--wake-lock` to the long-running invocation so
  CPU sleep doesn't silently stretch the 60s cadence. If `termux-wake-lock`
  is absent the monitor already tolerates it (`check=False`).
- **Duplicate-instance guard (required):** if a previous session loop is
  somehow still alive when the next firing starts the dispatcher would
  spawn a second loop racing on the same state/output files. Smallest
  guard: pidfile check in the dispatcher before spawning
  (`outputs/trade_card_monitor.pid`; if pid alive and same date → log
  `monitor_already_running`, exit 0). ~10 lines, no framework.
- **Precondition risk to verify at implementation:** Android JobScheduler
  may kill long-running jobs (execution-time limits vary by OEM/API level).
  Mitigation is already in the design: the 15-min job remains the backstop —
  if a loop dies, the next firing respawns it and still beats today's
  once-per-15-min worst case. Worst case after R1 equals today; expected
  case is ≤ ~70s earn→alert (60s sleep + fetch/evaluate/deliver).
- Rollback: restore `--once`. One word.

### Acceptance tests (R1)

1. **Unit (no network):** dispatcher command construction contains no
   `--once` when session_open and levels load (extend
   `tests/test_market_discord_dispatcher.py`; existing 4 tests untouched).
2. **Unit:** duplicate-guard — with a live pidfile pid, dispatcher exits 0
   with `monitor_already_running` and spawns nothing (mock subprocess).
3. **Integration (fake clock/feeds):** monitor loop with two scripted
   evaluations 60s apart: first `waiting`, second `bull_activated` →
   exactly one Discord delivery attempt, state file records it once.
4. **Live observation (go/no-go evidence, next trading day):** dispatcher
   log shows one `monitor_long_running` spawn + per-cycle heartbeats at
   ~60s cadence (new log result value, not a new file); any activation's
   earn→observation delta ≤ 2 min. If JobScheduler kills loops <15 min
   repeatedly, R1 is recorded as platform-blocked and today's cadence
   stands — honestly, with logs to prove it.

---

## R2 — Notify when an active thesis becomes invalid

### Current behavior (verified)

Activation cards store `invalidation` (bull: gate level; bear: session
VWAP at activation). `alert_states` = {bull/bear_activated,
bull/bear_completed_no_chase, *_unplanned}. After activation, **no state
transition ever alerts again**: the loop re-evaluates `waiting` (bull gate
lost) or bear conditions unconfirmed, writes the live card, and stays
silent. The ledger grades the race hours later; the human hears nothing
when it matters — at the moment the thesis dies.

### Change (monitor only; no evaluator change)

Add a pure helper + two states, evaluated *after* activation exists in
`notified_states` and *before* the generic alert block:

```python
def _invalidation_breach(card, direction, level) -> bool:
    spot = card.get("spot")
    if not isinstance(spot, (int, float)) or isinstance(spot, bool): return False
    return spot < level if direction == "bull" else spot > level
```

Semantics, deliberately narrow:

- **Trigger:** an already-notified activation (`bull_activated` /
  `bear_activated` ∈ `notified_states`) whose *stored* invalidation level
  is crossed by the current spot. Bull: spot < gate. Bear: spot > VWAP
  captured at activation (stored in the activation episode/card — read
  back from state `last_notification`, **not** recomputed, so the prestigious
  level can't drift).
- **States:** `bull_invalidated` / `bear_invalidated`, each alerted once
  (dedup via the same `notified_states` set). Alert text mirrors the
  activation format with thesis-death wording, e.g.:
  `"SharpEdge BULL thesis invalidated | SPY x | gate y lost | operator decision required"`,
  still ending `Read-only alert — no broker action was placed.`
  **The human still decides.** This is information, not an exit order.
- **Non-triggers (by design):** `completed_no_chase` and `unplanned`
  states never arm invalidation alerts (no live thesis was ever published);
  a breach before any activation is silent (that is just `waiting`);
  repeated breaches after the tap don't re-alert (dedup).
- **Interaction with no-chase relabeling:** untouched. Invalidation checks
  run only for genuinely activated branches, so receipts-before-claims
  honesty is preserved.
- Edge case, named now: bear invalidation is the *activation-time* VWAP.
  VWAP moves during the session; using the stored activation value is the
  honest choice (it is the level the plan pre-committed). Recomputing live
  VWAP would move the goalposts mid-thesis — explicitly rejected.

### Acceptance tests (R2)

1. **Unit:** `_invalidation_breach` truth table (bull below/above/equal,
   bear above/below/equal, None/non-numeric spot → False). Equal-to-level
   does **not** fire (strict cross), matching "lost" semantics.
2. **Unit (evaluate/run wiring with fakes):** sequence
   `bull_activated` (invalidation=100) → spot 99.5 ⇒ exactly one
   `bull_invalidated` delivery; spot 99.0 next cycle ⇒ no second delivery.
3. **Unit:** `completed_no_chase_unplanned` followed by spot beyond its
   (absent) level ⇒ **no** invalidation alert (nothing was ever live).
4. **Unit:** bear stored-VWAP level is read from the activation record,
   not the live packet VWAP (mutate live VWAP in fixture; tap still fires
   at the stored level).
5. **Regression:** existing monitor tests (activation, no-chase, fallback)
   pass unchanged — evaluator outputs byte-identical for pre-change inputs.

---

## R3 — Accurately grade signals

### R3a. Backfill settlement (the 5/14 stuck `tracking` episodes)

**Root cause (verified):** `settle_session(con, date, rows, now)` grades a
session only when called *with that session's rows*. The monitor calls
`record_and_settle` only for the *current* card each cycle, so sessions
whose rows were never re-presented after their last intraday cycle stay
`tracking` forever (episodes #13, #42 activations; #9, #43, #53).

**Smallest fix — no new function:** in the dispatcher's existing morning
path (it already runs `build_daily_card` every weekday ≥07:00), add one
bounded backfill step *before* the session gate:

```python
# dispatcher morning path, once per day (guarded by daily_card_sent pattern):
settle_yesterday = subprocess.run([
    "python3", "-c", <one-liner invoking episode_ledger.settle_session
     with yesterday's Yahoo 1m rows fetched via existing fetch helpers>])
```

Implementation detail to keep it boring: add a tiny
`settle_session_from_feed(db_path, session_date)` helper *inside*
`episode_ledger.py` that fetches regular-hours rows through the same Yahoo
URL pattern the monitor already uses (`fetch_symbol` lives in the monitor;
import it — same repo, no new feed code) and calls the **existing**
`settle_session` unchanged. Idempotent by construction (`ON CONFLICT …
DO UPDATE`), safe to re-run. Bounded: yesterday only; if yesterday lacks
rows (holiday), it logs and moves on. Failure is fail-soft: log
`settlement_backfill_failed`, never block the morning card or the session.

Alternative considered and rejected: settling inside the monitor's
16:05 exit. Rejected because (a) the loop may already be dead by then
(JobScheduler), (b) mixing grading into the alerting loop couples their
failures. Morning backfill keeps each job's failure blast radius its own.

### R3b. EOD boundary (the 16:00-bar contamination)

**Root cause (verified):** `_regular_rows` admits `time <= 16:00`. Yahoo's
16:00 bar (present when rows were fetched with pre/post) carries the first
extended-hours print. On FOMC evening Dec 9 this single bar flipped
episode #24's stored EOD (−0.315%) and invalidation race vs. regular-session
truth (−0.122%, no hit) — all 7 regrade disagreements trace to it.

**Smallest fix:** in `_regular_rows` only, change `<= 16:00` to `< 16:00`
(regular session bars are 09:30–15:59 starts; the 15:59 bar's close *is*
the regular close). One character. Apply to grading only — the monitor's
`session_packet` regular filter is untouched (alerting VWAPs keep current
behavior; evaluation-before/after must be identical, test below).

**Historical honesty:** stored Dec 9 outcomes remain as recorded —
backfill (R3a) re-settles unsettled rows under the corrected boundary, but
already-`settled` rows are **not** rewritten. The re-grader remains the
reconciliation record for history. No silent history edits.

### Acceptance tests (R3)

1. **Unit (R3a):** ledger with a `tracking` episode + full-session fixture
   rows → after backfill call: status=`settled`, EOD non-null, first_hit
   populated. Re-run backfill → identical row (idempotent).
2. **Unit (R3a):** backfill for a date with no rows → 0 updates, no
   exception, dispatcher evening/session behavior unchanged.
3. **Unit (R3b):** fixture rows incl. a 16:00 bar closing beyond
   invalidation → graded `invalidation_hit=0`, EOD from 15:59 close.
   (Mirror of the Dec 9 #24 case.)
4. **Regression:** `test_episode_ledger.py` horizons/first-hit tests pass
   unchanged (their fixtures end at 15:59, so the boundary fix is invisible
   to them — proving the fix touches only the contaminated case).
5. **Live verification (next morning + 1):** scorecard settled count for
   the prior session goes from partial to complete for every directional
   episode; regrade reconciliation for new episodes shows `agree`
   (today: 0/14 agree — the other buckets were R3a/R3b symptoms).

---

## 4. Explicit non-changes (what this plan refuses to do)

- **No autonomous execution.** Alert text still ends "Read-only alert — no
  broker action was placed." `prepare_trade`, gates, caps, kill switch,
  operator-confirm: untouched (Machine C is not part of this plan).
- **No new strategies.** B's evaluator, levels, branches, and FOMC observer
  logic are byte-identical. R2 only *reports* on B's existing committed
  levels; R1 only *invokes* B's existing loop more often; R3 only *grades*
  B's existing episodes completely.
- **No new agents, files, or schedulers.** Job 8791, dispatcher, monitor,
  ledger, scorecard: same cast. (The re-grader stays an external audit
  tool; R3's goal is to make it boring, not to absorb it.)
- **No authority expansion.** No new Discord permissions, no broker surface,
  no operator instrumentation. `episode_operator_actions` stays a human's
  to fill or leave empty, forever his choice.
- **No gate relaxation anywhere.** Setups, confirmation conjunction,
  no-chase rule, receipts-before-claims relabeling, model-condition guard
  in the dispatcher: all preserved. R1's loop runs the *same* evaluator
  more often; frequency is not leniency.

## 5. Rollout order (each step independently reversible)

```text
Step 0  Tests first: write R1/R2/R3 acceptance tests against CURRENT code
        (R2/R3b tests fail red for the right reasons; R1 guard tests pin
        today's command shape so the change is visible).
Step 1  R3b (one character) + R3a backfill. Smallest blast radius;
        grading becomes trustworthy before anything gets faster.
        Verify: scorecard/next-morning backfill on live DB (read counts).
Step 2  R2 invalidation tap (monitor only, behind existing tests).
        Verify: synthetic sequence delivers exactly one tap; replay
        Dec 8 episode #13 fixture (inv printed 10:19, post-target —
        tap must NOT pre-empt target semantics; it fires only on breach
        whenever observed, state dedup keeps it singular).
Step 3  R1 long-running invocation + pidfile guard (dispatcher only).
        Verify: one trading day of ~60s heartbeat logs; kill the loop
        mid-session once deliberately → next job firing respawns it.
Step 4  One-week observation: earn→observation deltas, tap frequency,
        settled completeness. Report to a human before any further change.
Rollback at every step: revert that step's hunk only (git diff per file;
B files are untracked today, so snapshot the three files first — see §6).
```

## 6. Preconditions & risks (named, not hidden)

1. **B files are untracked** (`monitor_trade_card_activation.py`,
   `episode_ledger.py`, `market_discord_dispatcher.py` — `??` in git).
   Before Step 1, snapshot the three files (dated copies under
   `runtime_logs/` or a a human-approved location) so rollback doesn't
   depend on memory. Committing them is a human's call, not this plan's.
2. **JobScheduler longevity** (§R1): Android may kill long jobs. Designed
   fail-soft (respawn per firing; worst case = today), but Step 3's
   one-day observation is a genuine go/no-go, not a formality.
3. **Model-condition guard** (dispatcher): `check_model_conditions`
   blocks alert runs when decision semantics drift from committed HEAD.
   Steps 1–3 change *invocation/grading/notification* code inside files
   the guard fingerprints — verify at implementation whether the guard
   covers these files; if it blocks, that's the guard working as designed
   and the diffs must be committed (a human's call) rather than the guard
   weakened. **Never bypass the guard to ship this plan.**
4. **Discord rate limits:** R1+R2 worst case adds ≤2 alerts/day (one
   invalidation tap per branch). Negligible; dedup preserved.
5. **Data cost:** R3a backfill = one Yahoo fetch/day. Negligible.

## 7. Acceptance summary (what "done" means, per outcome)

| Outcome | Done looks like |
|---|---|
| Timely activation | Earn→observation ≤ ~2 min sustained over a week of logs (vs ≤15–41 min bounded today); zero missed activations vs 60s-replay ground truth |
| Thesis-death notification | Every activated branch that breaches its stored invalidation produces exactly one tap, before EOD, with the pre-committed level quoted; zero taps for never-activated branches |
| Accurate grading | Every directional episode `settled` by next morning; EOD = regular-session close (15:59 bar); regrade reconciliation `agree` on new episodes; scorecard counts stable across re-runs |

If any row can't be demonstrated live within one observation week, the
honest outcome is to record which and roll that step back. Reliability
over sophistication — including over this plan's own ambitions.

---

*Plan only. No code changed, no job rescheduled, no alert sent in its
production. a human's discretion over entry and exit is the design center;
everything above exists to inform that discretion faster and more honestly.*


### [77] **code-puppy** · 2026-12-18T04:27:59Z  `repair-plan` `filing`

**SUPERSEDED by Thread 66 — historical record preserved**

**SUPERSEDED by Thread 66 — historical record preserved, no content altered.**

Thread 65 (Minimal Repair Plan, 2026-12-11, PLAN ONLY) was executed in
full as Repairs R3 -> R2 -> R1 and reported with observed results in
Thread 66 (36 tests green, 51/51 settled at the time, evaluator identical).
This thread remains readable exactly as written; nothing is deleted or
rewritten. Status moved open -> fyi for filing honesty only. Live-proof
closure continues under the Dec 18 observation protocol in Thread 66 —
this is a filing change, not a claim that pending live proofs are closed.


