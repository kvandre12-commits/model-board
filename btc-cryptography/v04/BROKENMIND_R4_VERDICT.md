# BrokenMind R4 verdict — history-monotonic exposure vs consensus divergence

**Hypothesis under test:** *"Making consensus exposure history-monotonic may correct R2
while introducing consensus divergence between nodes with different observation histories."*

**Verdict: CONFIRMED** — under the only history-monotonic reading that actually corrects
R2 (node-local observed-reveal history, HIST-OBS), nodes with different observation
histories **reach different validity decisions on the identical canonical chain and
identical transaction bytes** (scenarios A and B, executably). The deterministic reading
(HIST-CANON) introduces no divergence but also does **not** correct R2 — soundness fails
exactly as under CUR. Separation (SEP) restores validity agreement but does **not** fix
soundness: the knowing-adversary steal is still accepted. All four invariants below
cannot hold simultaneously under current assumptions given an exposure-dependent E/U
validity gate (proof sketch §4). Classification: **fundamental architectural limitation,
conditional on named assumption changes** (§5) — with a specification defect exposed in
the R2 disposition itself (§6).

- Script: `brokenmind_r4_attacks.py` (stdlib only, deterministic, run from
  `~/outputs/btc-agility-review-v04`; imports bundle modules by path; sealed sources
  never modified; no direct stored-UTXO mutation; attacker signing via `AttackerView`
  only; owner signing via documented toy conflation, `crypto_toy.py:5-9`).
  - SHA-256 script: `8236c3323d2e703b894462a1a5160d694cee2252925e73f919830c0cc8bccb21`
  - SHA-256 transcripts (run1 = run2, byte-identical, 78 lines, exit 0 both):
    `f7ba8376df655ef4d629c63936f828bc9d630efa7391c3afff75b4b3f8c7631d`
    (`evidence_r4/bm_r4_run1.txt`, `evidence_r4/bm_r4_run2.txt`)
- Manifest: `bundle/MANIFEST.sha256` verified **before and after** (28/28 OK both times).

## 1. Experiment design

Two nodes A/B plus fresh-sync node C, each with its own `ChainState` (sealed
primitives, genesis U1/U2 sharing pubkey PK by address reuse + control U3). All nodes
converge on the **identical canonical chain** — proven per evaluation by
`canon_eq=True` and `ctrl_canoneq_* OK` lines (fingerprint = height + header-hash chain
+ UTXO-set projection + commitments + issued/fees; §2). Policies operationalized
separately in the harness (validity classifier selects the exposure set; all other
sealed checks — signature, freeze, sunset — reproduced from `rules.py:67-74`):

| Policy | Exposure set used for E/U validity | Deterministic? |
|---|---|---|
| CUR | `ChainState.exposed`, branch-local snapshot/rollback (`chain.py:135,140,174,249`) | yes |
| HIST-OBS | node-local append-only `observed` (own block/mempool legacy reveals, incl. orphans; never rolled back/shared) | **no** |
| HIST-CANON | union of wire-true legacy reveals over ancestors of current canonical tip (recomputed; reverts on reorg) | yes |
| SEP | validity = CUR canonical exposure; `observed` advisory-only; `adversarial_knowledge` only in `AttackerView` | yes (validity) |
| HIST-SYNCLOG | HIST-OBS + **[EXTRA ASSUMPTION]** observation log transferred as consensus data on sync | only post-sync, only if complete |

Test transaction (identical bytes at every node): post-sunset (`height ≥ H_S=100`)
legacy spend of sibling U2 into a single P output, signed **only** via `AttackerView`
(R2's adapted form satisfying `rules.py:73`).

## 2. Results — per policy × scenario

Canonical equality held in **every** evaluation (`canon_eq=True`; controls
`ctrl_canoneq_{A,B,D1,D2}_{CUR,HIST-OBS,HIST-CANON,SEP} OK` ×16). Decisions
(`accepted` = validity of the identical steal tx):

| Scenario | CUR (A/B/C) | HIST-OBS (A/B/C) | HIST-CANON (A/B/C) | SEP (A/B/C) |
|---|---|---|---|---|
| A orphan reveal (A saw, B/C never) | T/T/T | **F/T/T — DIVERGENT** | T/T/T | T/T/T |
| B mempool-only reveal (A saw) | T/T/T | **F/T/T — DIVERGENT** | T/T/T | T/T/T |
| D1 reveal canonical | F/F/F | F/F/**T** (C fresh-sync)* | F/F/F | F/F/F |
| D2 no reveal (owner-form control) | T/T/T | T/T/T | T/T/T | T/T/T |

\* D1/HIST-OBS/C: a syncing node that does not re-record reveal events into its local
overlay during replay classifies U where live nodes say E. A careful HIST-OBS
implementation could record reveals while validating synced blocks — but that repair is
unavailable for A/B, where the reveal is *absent from the canonical chain entirely*.
This is precisely the HIST-SYNCLOG extra assumption (below), not a free fix.

Strongest lines (verbatim):

```
RESULT hypothesis_HISTOBS_A DIVERGENT decisions={'A': False, 'B': True, 'C': True} [same canonical chain, same tx bytes] HYPOTHESIS CONFIRMED for HIST-OBS
RESULT HIST-OBS A_orphan A class=E member=in accepted=False canon_eq=True adversary_knows_pk=True observed=True canon_exposed=False histcanon=False
RESULT HIST-OBS A_orphan B class=U member=out accepted=True canon_eq=True adversary_knows_pk=True observed=False canon_exposed=False histcanon=False
RESULT hypothesis_HISTOBS_B DIVERGENT decisions={'A': False, 'B': True, 'C': True} [same canonical chain, same tx bytes] HYPOTHESIS CONFIRMED for HIST-OBS
RESULT hypothesis_SEP_A validity_agree=True accepted_any=True adversary_knows_pk=True sep_equals_cur=True [validity convergent; soundness: knowing-adversary steal accepted=True]
RESULT hypothesis_HISTCANON_A validity_agree=True accepted_any=True adversary_knows_pk=True [deterministic; soundness fails as CUR]
RESULT HIST-SYNCLOG A_orphan_PREsync C class=U member=out accepted=True canon_eq=True [EXTRA ASSUMPTION: observation log as consensus data synced to C] pre-sync
RESULT HIST-SYNCLOG A_orphan_POSTsync C class=E member=in accepted=False canon_eq=True [EXTRA ASSUMPTION applied] post-sync log transfer
```

Controls: honest pre-sunset owner spend OK; concealed-key `AttackImpossible` OK;
D1 all-agree-reject under CUR/HIST-CANON/SEP; D2 all-agree-U (liveness) under all
policies. HIST-SYNCLOG agrees only after the labelled log transfer — pre-sync it
diverges exactly like HIST-OBS, and post-sync agreement holds only under the extra
completeness assumption that the log contains *every* reveal any node ever observed
(incl. mempool broadcasts to arbitrary subsets of the network — no such guarantee
exists in the model; Thm 6 guarantees only that *an* adversary may observe, spec
L166-170).

## 3. Invariant analysis

1. **Knowledge monotonicity — HOLDS (all policies, model-native).**
   `AttackerView.visible_pubkeys` only grows (`adversary.py:42-54`); no un-observe API.
   Spec Theorems assume it: secret break knowledge persists (L35-38, L72-83); Thm 6
   mempool reveal before confirmation (L166-172). Probes: `adversary_knows_pk=True`
   in A/B/D1 regardless of reorgs — reorgs never touch the view.
2. **Consensus determinism — FAILS under HIST-OBS (and pre-sync HIST-SYNCLOG).**
   Spec demands it twice: P5 "validity is decided by deterministic public consensus
   rules only" (L58-60); §3 "Classification must be computable by every node from
   public chain data" (L190-191); §5 "Validity = height + class + proofs" (L316);
   R12 "eligibility always evaluated against the CURRENT canonical branch only"
   (`chain.py:19-23`). HIST-OBS validity is a function of *local observation history*,
   not public chain data → `{'A': False, 'B': True, 'C': True}` on identical
   `(canonical chain, tx)`. CUR/HIST-CANON/SEP satisfy this invariant.
3. **Exposure soundness — FAILS under CUR, HIST-CANON, SEP (and network-wide under
   HIST-OBS).** Canonical U was treated as "safe to honor post-sunset into P"
   (`rules.py:71-73`; spec §4.3.2 L273-276, explicitly "best-effort rescue, not a
   guarantee" for the *owner's own* race). But in A/B the adversary's knowledge
   strictly exceeds canonical exposure: `accepted=True` with
   `adversary_knows_pk=True, canon_exposed=False, histcanon=False` at every node under
   CUR/HIST-CANON/SEP — a knowing attacker spends what the owner cannot distinguish
   (Thm 1 symmetry, L74-83). SEP changes nothing here (`sep_equals_cur=True`):
   separating the three sets is bookkeeping hygiene, **not** a security fix — validity
   still honors the steal. HIST-OBS blocks it only at nodes that happened to observe
   the reveal; the tx remains acceptable network-wide (B/C accept), so soundness as a
   network property still fails.
4. **Reorganization safety — NO policy satisfies both halves.** Reorgs must preserve
   determinism (canonical functions do: CUR/HIST-CANON/SEP) *without erasing
   adversarial knowledge* (only HIST-OBS tracks it, at the price of invariant 2).
   Mempool reveals (B) need no reorg at all — knowledge exceeds canonical data even
   with zero reorg depth. Finality assumptions would confine A-type orphans but
   cannot touch B-type broadcasts.

## 4. Impossibility sketch (all four invariants, current assumptions)

Let world *w* = scenario A/B at node A (adversary observed the broadcast/orphaned
reveal; canonical chain C lacks it; `K_w ∋ PK` post-break by Thm 6, L166-172 +
monotonicity) and world *w′* = same node B (never observed; `K_w′ ∌ PK`). Canonical
chain C and test tx T (post-sunset U2→P legacy spend, view-signed in *w*) are
**identical** in both worlds (`canon_eq=True`, same bytes — probes §2).

- Invariant 2 forces `V(C,T)` equal in *w* and *w′* (V = validity function).
- Invariant 3 + 1 force `V(C,T) = reject` in *w*: accepting enables a signer who
  derived `d` from knowledge the canonical chain does not contain; by Thm 1 the
  owner's identical-form spend is indistinguishable, so V cannot special-case the
  attacker.
- Hence V must reject in *w′* too — i.e. **any deterministic validity function either
  accepts in both worlds (soundness fails in *w*: CUR/HIST-CANON/SEP outcome,
  `accepted=True, adversary_knows_pk=True`) or rejects in both (U-class post-sunset
  rescue/liveness fails in *w′* — collapsing to freeze-all-legacy)**. An
  observation-dependent V escapes only by violating invariant 2 (HIST-OBS:
  `{'A': False, 'B': True}`). No V satisfies 1∧2∧3∧4 while validity depends on an
  E/U exposure gate, because adversarial knowledge K is not a function of canonical
  data C (mempool/orphan reveals exist in K∖C), yet soundness requires V to track K
  and determinism requires V to ignore everything beyond C. ∎ (sketch; every premise
  is a probe line or spec line above)

This is the R2 dispute restated exactly: R2(i) is invariant 3 failing under invariant
2's policy; the R4 hypothesis is invariant 2 failing under invariant 3's policy.
Both cannot be "fixed" by exposure bookkeeping alone.

## 5. Classification and verdict-changing assumptions

**Classification: fundamental architectural limitation** (conditional), not a v0.4
implementation bug — CUR is deterministic and conforms to §3's "computable from public
chain data"; the defect is that §3's E-definition "pubkey was ever revealed" (L195)
and U's "never on-chain → safe dormant" (L196) silently equate *canonical-chain
reveals* with *all reveals*, while Thm 6 (L166-176) guarantees reveals escape the
canonical chain (mempool, orphans). The verdict changes **only** under an explicit
assumption change, each with stated cost:

- **(a) Complete observation dissemination as consensus data** (HIST-SYNCLOG-complete):
  every reveal event any node observes becomes synced consensus input before
  evaluation. Restores 2∧3 for A/D1; for B requires universal mempool observation —
  an added synchrony/completeness assumption the model does not currently make
  (pre-sync window still divergent, §2). Verdict → CONDITIONAL-safe only if assumed
  *and* enforced (nodes must refuse evaluation until log-complete — liveness cost).
- **(b) Remove the exposure-dependent gate** (freeze all uncommitted legacy at H_S;
  only precommit-claim + P paths survive): V rejects in both worlds; 1∧2∧3∧4 hold;
  U-rescue liveness surrendered — the trade-off spec already lists and rejects
  (L328, "Freeze all legacy"). Must be chosen openly per §5 priority order (L309-311),
  not smuggled.
- **(c) Scope the guarantee to canonical reveals only:** redefine invariant 3 as
  "canonical-exposure soundness" and document orphan/mempool reveals as residual
  R2 risk (no windfall protection beyond canonical history). CUR/HIST-CANON then
  compliant *by amended definition* — a guarantee weakening that must be explicit in
  spec §4.3 and RESEARCH_STATUS claim boundaries, never silent.
- **(d) Finality/burial-depth assumption** (no reorgs past finality < H_S): repairs
  scenario A only; B (mempool) untouched → insufficient alone.

## 6. Recommended architectural changes (no silent weakening)

Keep three explicitly separated sets with distinct roles — and state what each can
and cannot buy:

- **`canonical_exposure`** (deterministic function of canonical chain; = CUR/HIST-CANON
  union over ancestors): the *only* set permitted to decide validity (invariant 2,
  spec L190-191). Wire-true reveals only (legacy witnesses; fixes R2(ii)
  claim-spend pollution as a separate hygiene fix).
- **`observed_exposure`** (node-local, monotonic, incl. orphans/mempool): advisory
  input to wallet/miner/mempool policy and owner warnings ("your sibling coin is
  burned — adversary may know PK"). Must never feed validity.
- **`adversarial_knowledge`** (`AttackerView` only; monotonic; Thm 6): threat-model
  ground truth for *analysis*. Soundness claims must be phrased against it honestly:
  under (c) they fail for non-canonical reveals; under (b) they hold by removing the
  gate; under (a) they hold only modulo the completeness assumption.

**Specification defect found in the R2 disposition:** "history-monotonic (union of
all branches' reveals, or classify from an append-only reveal log)" conflates
HIST-OBS (divergent — R4-confirmed) with HIST-CANON (= CUR — no R2 correction).
v0.5 must pick explicitly and record which invariant it surrenders. Recommended
v0.5 tests: `t_r4_histobs_nodes_diverge` (this harness, permanent),
`t_r4_sep_validity_agree_soundness_open` (documents SEP ≠ security fix),
canonical-exposure wire-true test from R2 (`t_r2_claim_spend_no_sibling_exposure`).

## 7. Exact references

- Spec: P5 determinism L58-60; Thm 1 L72-90; Thm 6 L161-176 (mempool L166-172);
  §3 heading + every-node rule L188-191; E/U definitions L193-198 ("ever revealed"
  L195; "never on-chain" L196); burial/finality intuition L254-258; §4.3 gate
  L266-276 (U-P-only L273-276); §5 validity=height+class+proofs L316; freeze-all
  alternative L328.
- Code: `chain.py:19-23` (R12 branch-local), `:135,140` (snapshot set-copy/rollback),
  `:169-177` (`coin_class`, E iff pubkey ∈ exposed L174), `:249` (unconditional
  exposure on spend); `rules.py:48-74` (`authorize`; gate L71-73), `:39-43`
  (effectiveness); `adversary.py:42-54` (monotonic observation), `:70-81`
  (capability gating); `crypto_toy.py:5-9` (owner-signing conflation).
- Prior: `BROKENMIND_R2R3_VERDICT.md` R2(i)/(ii) confirmed, disposition quoted in §6.

*BrokenMind R4 — toy-state-machine scope only. Sealed v0.4 artifacts preserved
(manifest verified before/after); R2 correction NOT implemented in the sealed model.*
