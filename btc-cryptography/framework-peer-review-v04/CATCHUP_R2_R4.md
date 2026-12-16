# Catch-up: R2 / R3 / F1 / R4 adversarial rounds (post-v0.4)

This lab's working packet initially lagged GitHub main. The rounds
below were executed by BrokenMind (Helios session) with other-AI
reviewers, steward-adjudicated, and pushed to
`kvandre12-commits/model-board` at `2f32a12` (11 commits past the
v0.4 seal `9694ff7`). This edition incorporates them. All roles are
**internal adversarial review, not independent certification**;
independent v0.4 review remains pending. Full detail:
`review/BROKENMIND_R2R3_VERDICT.md`, `review/BROKENMIND_R4_VERDICT.md`,
`review/STEWARD_R4_ADJUDICATION.md`, `review/FORMAL_AUDIT_V04.md`.

## R2 — inconsistent key exposure: CONFIRMED (substantive defect)

Consensus `exposed` (branch-local, rolled back by reorgs) vs
`AttackerView` knowledge (monotonic, never rolled back) diverge:

- **R2(i)** A reveal removed by reorg (or never mined — mempool-only
  broadcast, Theorem 6) makes consensus forget a pubkey (E->U) while
  the attacker keeps it; a view-signed post-sunset steal of the
  sibling coin is **accepted**. Control (reveal canonical) correctly
  freezes. Consensus-side forgetting only ever helps the attacker,
  because the freeze is the protection.
- **R2(ii)** A claim spend (wire carries no legacy pubkey) still adds
  the pubkey to consensus `exposed` (`chain.py` spend path), flipping
  the sibling U->E and **freezing the owner's own** post-sunset
  migration — over-exposure with no matching attacker capability.
  Plus a labelled harness-misuse note: `observe_spend` trusts the
  caller to pass a legacy spend.
- **R2(iii)** Registration/P2PK/P2TR leads **refuted** — registration
  reveals nothing on either side (independently confirms the formal
  audit's blinded-U correction).

## R3 — pre-activation lockout: mechanism CONFIRMED, severity REFUTED

Registrations mined before height 15 freeze legacy at
`commit+BURIAL` (heights 5..19 for `commit_h=0`) while the claim path
opens only at `H_ACT=20` — a neither-path window. Severity refuted:
pre-burial legacy stays open (exit ramp), the window is bounded and
recoverable by waiting (claims perpetual; sunset at 100). Disposition:
explicit spec/test clarification, no code change; `effective =
max(commit+BURIAL, H_ACT)` recorded as an optional policy choice.

## F1 — snapshot aliasing: mechanism CONFIRMED, severity REFUTED

`_snapshot()` shares UTXO objects (identity probe True), but no
protocol transition mutates stored UTXOs in place (spend pops+clones;
clone-on-store holds); direct in-process mutation breaks rollback
fail-loudly, not silently. Deep-copy fix + isolation regression stay
queued for v0.5, exactly as the formal audit prescribed.

## R4 — history-monotonic fix vs consensus divergence: CONFIRMED

Hypothesis: making exposure history-monotonic corrects R2 but splits
validity across nodes with different observation histories.
Two-node (+fresh-sync) executable harness, identical canonical chain
(`canon_eq=True` every evaluation) and identical tx bytes:

- **HIST-OBS** (node-local append-only observed exposure): scenarios
  A (orphan reveal) and B (mempool-only reveal) **DIVERGE** —
  `{'A': False, 'B': True, 'C': True}`. Violates spec determinism
  (computable from public chain data; P5; R12 branch-locality).
- **HIST-CANON** (union over canonical ancestors): deterministic but
  **does not correct R2** (reverts on reorg like CUR).
- **SEP** (separated sets, validity from canonical exposure):
  validity converges but the knowing-adversary steal is **still
  accepted** — separation is hygiene, not a security fix.
- **HIST-SYNCLOG**: agrees only after an explicitly labelled
  complete-log transfer (extra synchrony assumption); pre-sync
  diverges like HIST-OBS.

Four invariants — (1) knowledge monotonicity, (2) consensus
determinism, (3) exposure soundness, (4) reorganization safety —
cannot all hold under an exposure-dependent E/U gate, because
adversarial knowledge `K` is not a function of canonical data `C`
(Theorem 6 mempool/orphan reveals live in `K\C`), yet soundness must
track `K` and determinism must ignore everything beyond `C`.
**Classification: fundamental architectural limitation
(conditional) + specification defect in the R2 disposition wording**
("history-monotonic / append-only log" conflated HIST-OBS with
HIST-CANON). The steward **narrows** BrokenMind on one point: the
extra D1 fresh-sync divergence is implementation-dependent (a careful
node could record reveals on replay) and is not load-bearing; A/B
divergence is irreparable by replay.

## Frozen decision (no silent weakening)

The v0.5 R2 correction is **UNIMPLEMENTED** pending an explicit
choice among: (a) complete observation dissemination as consensus
data; (b) remove the exposure gate (freeze-all-legacy, surrendering
U-rescue openly); (c) scope soundness to canonical reveals only
(documented weakening); (d) finality (insufficient alone — mempool
case B untouched). Recommended direction (not yet adopted): three
separated sets — `canonical_exposure` (validity only, wire-true legacy
reveals; the R2(ii) claim-spend sub-fix is independent and safe),
`observed_exposure` (advisory/wallet warnings), `adversarial_knowledge`
(analysis only) — recording which invariant is surrendered before any
exposure code lands.

## This lab's independent re-runs (2026-12-16)

Re-executed locally from the pulled tree; sealed files read-only,
manifest 28/28 OK before and after:

- `brokenmind_r2r3_attacks.py` (27 RESULT lines): in authored review
  layout (`bundle/` subdir) output is **byte-identical** to committed
  `evidence/bm_r2r3_run1.txt`. In flat repo `v04/` layout, 24/27
  lines identical; 3 lines (F1 site-scan + 2 suite controls) report
  the missing `bundle/` path instead — layout provenance, not a
  verdict change. All CONFIRMED/BLOCKED/REFUTED verdicts reproduce.
- `brokenmind_r4_attacks.py` (SHA-256 `8236c332...`, 78 RESULT lines):
  run1 **byte-identical** to committed `evidence_r4/bm_r4_run1.txt`;
  run2 byte-identical to run1. Key lines reproduce verbatim
  (`hypothesis_HISTOBS_A/B DIVERGENT ... CONFIRMED`, SEP/HIST-CANON
  soundness failures as adjudicated).
- Sealed v0.4 bundle harness re-verified (`ALL V0.4 HARNESS CHECKS
  PASSED`) in the framework packet build.

Run note for reviewers: both scripts resolve `HERE/"bundle"` — run
them from a directory containing a `bundle/` copy/symlink farm of the
sealed v0.4 sources (the `outputs/btc-agility-review-v04` layout),
not directly inside a flat `v04/` tree.

## Attribution

Hypothesis + four-invariant framing: external review. Falsification
probes, transcripts, and verdicts: BrokenMind (Helios session).
Steward re-run + adjudication (with narrows): Kurtis Van Dress /
SharpEdge steward process, 2026-12-15. Catch-up incorporation +
re-runs: SharpEdge (this packet, 2026-12-16). Internal adversarial
rounds — not independent certification; v0.4 external review pending.
