# BrokenMind R2/R3/F1 verdicts — BTC Cryptography Agility v0.4 (9694ff7)

**Role:** BrokenMind adversarial reviewer (SharpEdge governance). Falsification-first:
each finding was either confirmed with a runnable counterexample, refuted under the
toy model's own rules, or mechanism-confirmed with severity refuted on spec/code grounds.
**Caps honored:** no sub-agents delegated; attacker signing only via `AttackerView`;
owner signing via the documented toy conflation (`legacy_sign(ecdsa_d(pk),…)`,
`crypto_toy.py:5-9`); direct object mutations explicitly labelled.

- Script: `brokenmind_r2r3_attacks.py` (stdlib only, deterministic, 25 probes, exit 0,
  byte-identical across two runs). Run: `cd bundle && python3 ../brokenmind_r2r3_attacks.py`
- Bundle suites independently re-run (not taken on anyone's word):
  `test_agility_v03.py` **33 passed, 0 failed**; `test_agility_v04.py` **7 passed, 0 failed**;
  `MANIFEST.sha256` verified OK. Script probes `ctrl_suite_v03/v04` re-run both suites too.
- Sealed bundle source files NOT edited; only the two deliverables written.

**Ground-truth declaration (R2 probes).** Attacker *capability* ground truth =
`AttackerView` (`adversary.py`, R10): knowledge monotonic, no rollback API; spec
Theorem 6 — a spend reveals its pubkey to mempool/network before confirmation, so a
reorg cannot un-see it. Consensus *validity* ground truth = `ChainState` on the current
canonical branch (R12, `chain.py` `_snapshot`/`set_tip`): `exposed` and commitments are
branch-local. Where they diverge, probes state both sides.

---

## R2 "Inconsistent key exposure" — **CONFIRMED** (substantive defect)

Mechanism derived from source: `ChainState.exposed` is snapshot-copied and rolled back
by `set_tip` (`chain.py:135,140` in `_snapshot/_restore`); `coin_class` derives E/U from
it for P2PKH (`chain.py:174`); `spend()` adds every accepted input's pubkey to `exposed`
unconditionally (`chain.py:249`), for legacy, pq, and claim witnesses alike.
`AttackerView.visible_pubkeys` only grows (`adversary.py:42-54`) and is never rolled back.

### R2(i) Reorg/mempool-forgotten reveal → accepted post-sunset steal — CONFIRMED

Exact output:

```
RESULT r2i_reorg_forgets_reveal CONFIRMED-MECHANISM pre-reorg: pk in exposed & U2 class E=True; post-reorg@H_S: pk in exposed=False, class(U2)=U; AttackerView monotonic: visible=True, can_derive=True [ground truth: view=capability (R10/Thm6), exposed=branch validity (R12)]
RESULT r2i_post_sunset_steal_after_reorg CONFIRMED-MECHANISM post-reorg post-sunset attacker steal U2->P (view-signed only) accepted=True; consensus class=spent
RESULT r2i_control_canonical_reveal_freezes BLOCKED control (reveal canonical): class(U2)=E post-sunset, same view-signed steal accepted=False (E frozen, windfall denied)
RESULT r2i_mempool_reveal_never_mined CONFIRMED-MECHANISM mempool-only reveal: pk in exposed pre-steal=False, class(U2) pre-steal=U; post-break post-sunset steal accepted=True [capability GT=view per Thm6 mempool reveal; no reorg needed]
```

Scenario: two P2PKH coins share one pubkey (address reuse). Owner spends U1 (pubkey
revealed on canonical branch); U2 flips to class E. Reorg to height 0 with empty branch
to H_S removes the reveal: consensus forgets, class reverts to U; `AttackerView` keeps
the pubkey and derives it post-break. View-signed steal of U2 adapted to the post-sunset
U rule (legacy spend into a P output) is **accepted**. Control with the reveal canonical:
same steal **rejected** (E frozen) — branch-locality of `exposed` is exactlyload-bearing.
The mempool variant needs no reorg at all: broadcast ≠ mined is enough, which is
spec-native (Theorem 6). Note the asymmetry is not symmetric-safe: consensus-side
"forgetting" only ever *helps* the attacker here, because the freeze is the protection.

### R2(ii) Claim spend exposes sibling consensus-side — CONFIRMED

Exact output:

```
RESULT r2ii_claim_spend_exposes_sibling CONFIRMED-MECHANISM claim accepted=True; class(U2) U->E, pk in consensus exposed=True; claim witness carries pubkey=False; wire-honest AttackerView can_derive=False [validity GT=consensus exposed; capability GT=view]
RESULT r2ii_post_sunset_sibling_owner_frozen CONFIRMED-MECHANISM after sibling claim: post-sunset owner U2->P migration accepted=False (class now E => frozen)
RESULT r2ii_control_no_claim_owner_migrates OK-ACCEPTED control (no claim ever): post-sunset owner U2->P accepted=True
RESULT r2ii_observe_spend_on_claim_is_harness_misuse CONFIRMED-MECHANISM AttackerView.observe_spend(claim_tx) grants pk: can_derive=True (docstring says legacy spend; code checks no witness type) [HARNESS MISUSE, labelled]
```

A valid claim spend of U1 (PQ witness; wire carries vk/leaf/sigs over a leaf that binds
the outpoint, never the legacy pubkey — `rules.py:76-109`) still executes
`chain.py:249`: the input pubkey enters consensus `exposed`, sibling U2 flips U→E, and
post-sunset the **owner's own** U2→P migration is rejected as a frozen E coin, while a
wire-honest attacker view still cannot derive the key. So consensus *over*-exposes here
(denying the owner the U rescue) with no matching attacker capability — the mirror image
of (i). The last line is harness misuse only: `observe_spend` trusts the caller to pass
a legacy spend (`adversary.py:50-54` checks no witness type); a correct harness must not
call it on claim/pq spends. Model gap, not a protocol capability.

### R2(iii) Registration / P2PK / P2TR leads — REFUTED (no divergence)

```
RESULT r2iii_registration_reveals_nothing REFUTED registration divergence absent: pk in exposed=False, class=U, view visible=False, post-break steal signed=False
RESULT r2iii_p2pk_p2tr_consistent REFUTED P2PK/P2TR hard-coded E matches view genesis visibility: exposed empty=True, can_derive both=True (no divergence)
RESULT ctrl_failed_spend_no_exposure BLOCKED bad-sig spend accepted=False; pk in consensus exposed afterwards=False
RESULT ctrl_concealed_u_attackimpossible BLOCKED concealed U post-break: pk visible=False; steal_tx -> AttackImpossible: pubkey not attacker-visible/broken: 1bb7a345e088
```

Registration correctly reveals nothing consensus-side or view-side (confirms Formal
Audit Objective 4.3). Hard-coded E for P2PK/P2TR (`chain.py:173,175`) matches
`observe_genesis` visibility (`adversary.py:45-46`) — `exposed` emptiness is irrelevant
for those kinds. Failed spends expose nothing (rollback on rejection works).

**Disposition (v0.5, code + tests):** make `ChainState.exposed` *history-monotonic*
across reorgs (union of all branches' reveals, or classify from an append-only reveal
log) so a revealed pubkey can never revert E→U; restrict `spend()` exposure to
witness types that actually broadcast the pubkey (`legacy` only — plus genesis-visible
kinds are already E by construction); make `observe_spend` assert/branch on witness
type. Regression tests: `t_r2_reorg_reveal_monotonic_steal_blocked`,
`t_r2_mempool_reveal_class_e`, `t_r2_claim_spend_no_sibling_exposure` (sibling stays U,
owner migration accepted), `t_r10_observe_spend_claim_grants_nothing`.

---

## R3 "Pre-activation lockout" — **CONFIRMED-MECHANISM-REFUTED-SEVERITY → CLARIFICATION-ONLY**

Exact output:

```
RESULT r3_lockout_window_5_to_19 CONFIRMED-MECHANISM commit_h=0; @5 effective=True claim=False legacy=False; @19 claim=False legacy=False (neither path)
RESULT r3_pre_burial_legacy_open OK-ACCEPTED @commit+BURIAL-1=4: effective=False, claim=False, legacy=True (exit ramp open pre-burial)
RESULT r3_at_activation_claim_opens_legacy_frozen OK-ACCEPTED @H_ACT=20: claim=True, legacy (twin)=False
RESULT r3_genesis_p_unspendable_pre_act BLOCKED genesis P coin: PQ spend @H_ACT-1=False, @H_ACT=True
RESULT r3_legacy_to_p_pre_act_blocked BLOCKED @H_ACT-1 legacy->P=False, legacy->legacy=True; @H_ACT legacy->P=True (P creation gated, legacy path preserved)
RESULT r3_no_lockout_if_commit_ge_15 OK-ACCEPTED commit_h=15: @19 effective=False claim=False legacy(twin)=True; @20 claim=True (no neither-path height)
```

Mechanism: freeze engages at effectiveness `height >= commit_h+BURIAL` (`rules.py:70`),
claim additionally requires `height >= H_ACT` because it must pay into a creatable P
output (`rules.py:83-84`, `chain.py` P-creation gate). For `commit_h=0` (any
`commit_h ≤ 14`), heights `[commit_h+BURIAL, H_ACT)` = 5..19 have **neither** path.
Severity refuted as a *defect*: (a) pre-burial legacy stays open — the registrant has a
full exit ramp and re-registers later if they want the claim path; (b) lockout exists
only for registrations mined before height 15, i.e. only if someone registers during
the pre-activation grace period — a wallet/UX sequencing choice, fully recoverable by
waiting for H_ACT (claim opens, nothing is forfeited; sunset is at 100); (c) genesis-P
unspendability pre-H_ACT and legacy→P blocking pre-H_ACT are the same activation gate
applied consistently, with the legacy→legacy path preserved throughout. This is
intended/documented semantics (`rules.py` header: freeze iff effective; P creatable iff
≥H_ACT) — but the *composition* (neither-path window) is nowhere stated, and the suites
silently jump over it: `t_r9_burial_boundary` (`test_agility_v03.py:193-206`) asserts at
`ch+BURIAL-1` then leaps to `max(ch+BURIAL,H_ACT)`; `[AUDIT-2]`
(`test_agility_v04.py:83-95`) tests `max(·)-1` vs `max(·)` only. Neither asserts the
both-paths-closed state at e.g. height 5..19 for an early registrant.

**Disposition (spec text + test, no code change):** state explicitly in `rules.py`
header / spec §4.3 that registration during `[0, H_ACT-BURIAL)` freezes legacy at
`commit+BURIAL` while the claim path opens at `H_ACT` (bounded, recoverable, legacy
open pre-burial; inaction costs nothing since claims are perpetual). Add regression
`t_r9_pre_activation_lockout_window`: commit at 0; assert legacy open at 4, both paths
closed at 5 and 19, claim open at 20. Optional v0.5 UX alternative (effective =
max(commit+BURIAL, H_ACT)) is a *policy* choice, not a bug fix — record the decision.

---

## F1 "Existing snapshot aliasing" — **CONFIRMED-MECHANISM-REFUTED-SEVERITY**

Exact output:

```
RESULT f1_snapshot_aliasing_identity CONFIRMED-MECHANISM snap.utxo is live.utxo=True; amount mutated via snapshot handle visible live=True [DIRECT-MUTATION]
RESULT f1_protocol_only_no_leak REFUTED protocol-only workflow (register/claim/mine/reorg): stored fields unchanged=True, snapshot handle fields unchanged=True, invariants hold=True (no in-place leak)
RESULT f1_clone_on_store_caller_mutation REFUTED caller genesis object mutated after add_genesis: stored amount=100 (clone-on-store holds) [DIRECT-MUTATION caller copy]
RESULT f1_no_stored_mutation_sites REFUTED in-place field-assignment sites in chain.py/rules.py: ['chain.py:50:self.txid, self.vout, self.amount, self.kind = txid, vout, a', 'chain.py:51:self.pubkey, self.pq_commit, self.pq_vk = pubkey, pq_commit,'] (none …)
RESULT f1_direct_mutation_breaks_rollback CONFIRMED-MECHANISM DIRECT-MUTATION stored amount=10^6: next mine_block trips conservation assert=True, amount persists=1000000; set_tip rollback trips assert=True, amount after rollback=1000000 (rollback does NOT restore)
```

Aliasing is real: `_snapshot()` (`chain.py:135`) shallow-copies the UTXO dict;
` snap[0][op] is live[op]` is True and a handle mutation is live-visible. Reachability
via protocol transitions alone: **none found** — full register→claim→mine→reorg workflow
leaves stored and snapshot fields byte-identical with conservation intact; the only
field-assignment sites in `chain.py`/`rules.py` are `UTXO.__init__` (`chain.py:50-51`);
`spend()` pops inputs and clones outputs (`chain.py:248-257`), `add_genesis` clones on
store (`chain.py:150`). Direct external mutation of a canonical handle
(`st.utxos[op].amount = 10**6`, **in-process toy only — no protocol capability grants
this**) does defeat rollback (snapshot shares the object, so restore cannot undo it) and
trips `_assert_invariants` on the next block/reorg — fail-loud, not fail-silent.
Severity refuted beyond the already-disclosed low/in-toy rating; the Formal Audit's
prescription stands verbatim.

**Disposition (v0.5 hygiene, as already queued):** deep-copy UTXOs in `_snapshot()`
(`{op: u.clone() …}`) or freeze UTXO objects; regression
`t_f1_snapshot_mutation_isolation`: mutate a snapshot handle, restore, assert live state
unaffected (today this test would fail — that is the point).

---

## Full run transcript (25 probes, deterministic ×2, exit 0)

```
RESULT ctrl_honest_legacy_pre_sunset OK-ACCEPTED honest pre-sunset owner legacy spend accepted=True
RESULT ctrl_honest_pq_and_claim_e2e OK-ACCEPTED honest claim at max(commit+BURIAL,H_ACT)=True; second PQ spend=True
RESULT ctrl_concealed_u_attackimpossible BLOCKED concealed U post-break: pk visible=False; steal_tx -> AttackImpossible: pubkey not attacker-visible/broken: 1bb7a345e088
RESULT ctrl_failed_spend_no_exposure BLOCKED bad-sig spend accepted=False; pk in consensus exposed afterwards=False
RESULT r2i_reorg_forgets_reveal CONFIRMED-MECHANISM pre-reorg: pk in exposed & U2 class E=True; post-reorg@H_S: pk in exposed=False, class(U2)=U; AttackerView monotonic: visible=True, can_derive=True [ground truth: view=capability (R10/Thm6), exposed=branch validity (R12)]
RESULT r2i_post_sunset_steal_after_reorg CONFIRMED-MECHANISM post-reorg post-sunset attacker steal U2->P (view-signed only) accepted=True; consensus class=spent
RESULT r2i_control_canonical_reveal_freezes BLOCKED control (reveal canonical): class(U2)=E post-sunset, same view-signed steal accepted=False (E frozen, windfall denied)
RESULT r2i_mempool_reveal_never_mined CONFIRMED-MECHANISM mempool-only reveal: pk in exposed pre-steal=False, class(U2) pre-steal=U; post-break post-sunset steal accepted=True [capability GT=view per Thm6 mempool reveal; no reorg needed]
RESULT r2ii_claim_spend_exposes_sibling CONFIRMED-MECHANISM claim accepted=True; class(U2) U->E, pk in consensus exposed=True; claim witness carries pubkey=False; wire-honest AttackerView can_derive=False [validity GT=consensus exposed; capability GT=view]
RESULT r2ii_post_sunset_sibling_owner_frozen CONFIRMED-MECHANISM after sibling claim: post-sunset owner U2->P migration accepted=False (class now E => frozen)
RESULT r2ii_control_no_claim_owner_migrates OK-ACCEPTED control (no claim ever): post-sunset owner U2->P accepted=True
RESULT r2ii_observe_spend_on_claim_is_harness_misuse CONFIRMED-MECHANISM AttackerView.observe_spend(claim_tx) grants pk: can_derive=True (docstring says legacy spend; code checks no witness type) [HARNESS MISUSE, labelled]
RESULT r2iii_registration_reveals_nothing REFUTED registration divergence absent: pk in exposed=False, class=U, view visible=False, post-break steal signed=False
RESULT r2iii_p2pk_p2tr_consistent REFUTED P2PK/P2TR hard-coded E matches view genesis visibility: exposed empty=True, can_derive both=True (no divergence)
RESULT r3_lockout_window_5_to_19 CONFIRMED-MECHANISM commit_h=0; @5 effective=True claim=False legacy=False; @19 claim=False legacy=False (neither path)
RESULT r3_pre_burial_legacy_open OK-ACCEPTED @commit+BURIAL-1=4: effective=False, claim=False, legacy=True (exit ramp open pre-burial)
RESULT r3_at_activation_claim_opens_legacy_frozen OK-ACCEPTED @H_ACT=20: claim=True, legacy (twin)=False
RESULT r3_genesis_p_unspendable_pre_act BLOCKED genesis P coin: PQ spend @H_ACT-1=False, @H_ACT=True
RESULT r3_legacy_to_p_pre_act_blocked BLOCKED @H_ACT-1 legacy->P=False, legacy->legacy=True; @H_ACT legacy->P=True (P creation gated, legacy path preserved)
RESULT r3_no_lockout_if_commit_ge_15 OK-ACCEPTED commit_h=15: @19 effective=False claim=False legacy(twin)=True; @20 claim=True (no neither-path height)
RESULT f1_snapshot_aliasing_identity CONFIRMED-MECHANISM snap.utxo is live.utxo=True; amount mutated via snapshot handle visible live=True [DIRECT-MUTATION]
RESULT f1_protocol_only_no_leak REFUTED protocol-only workflow (register/claim/mine/reorg): stored fields unchanged=True, snapshot handle fields unchanged=True, invariants hold=True (no in-place leak)
RESULT f1_clone_on_store_caller_mutation REFUTED caller genesis object mutated after add_genesis: stored amount=100 (clone-on-store holds) [DIRECT-MUTATION caller copy]
RESULT f1_no_stored_mutation_sites REFUTED in-place field-assignment sites in chain.py/rules.py: ['chain.py:50:self.txid, self.vout, self.amount, self.kind = txid, vout, a', 'chain.py:51:self.pubkey, self.pq_commit, self.pq_vk = pubkey, pq_commit,'] (none outside UTXO.__init__ => no protocol path mutates stored UTXOs)
RESULT f1_direct_mutation_breaks_rollback CONFIRMED-MECHANISM DIRECT-MUTATION stored amount=10^6: next mine_block trips conservation assert=True, amount persists=1000000; set_tip rollback trips assert=True, amount after rollback=1000000 (rollback does NOT restore)
RESULT ctrl_suite_v03 OK-ACCEPTED test_agility_v03.py: 33 passed, 0 failed, exit 0 (independently re-run by this script)
RESULT ctrl_suite_v04 OK-ACCEPTED test_agility_v04.py: 7 passed, 0 failed, exit 0 (independently re-run by this script)
```

*BrokenMind adversarial review — toy-state-machine scope only. Separate probes found,
reported, and preserved; no bundle source altered.*
