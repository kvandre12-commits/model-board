# Independent formal/state-machine audit — btc-agility-v04 (9694ff7)

**Scope:** toy deterministic state machine only (`chain.py`, `rules.py`,
`adversary.py`, `crypto_toy.py`, `pq_toy.py`). No production-crypto claims.
**Baseline:** author suites 33/33 + 7/7 (40/40), deterministic ×2 (re-confirmed
as the starting point; this audit adds new probes, it does not re-litigate them).

## Objective 1 — Consensus vs adversary isolation: PASS (with one structural note)

- `rules.py` code contains no `T_BREAK` reference and no `adversary` import;
  `chain.py` code likewise (docstrings discuss the boundary; code never reads it).
- Neither consensus module imports `adversary.py`; the dependency runs the
  other way (`adversary.py` imports `chain`/`Tx` construction helpers).
- Consensus cannot distinguish pre-/post-break legacy signatures — by
  construction: `legacy_verify` is a pure function of (pubkey, msg, sig).
  The break *time* exists only in `AttackerView`; consensus outcomes are
  invariant to flipping adversary state (tested in-suite).
- Structural note (from v0.4 BrokenMind pass, confirmed): in-process Python
  introspection can reach `crypto_toy.ecdsa_d` via `legacy_verify.__globals__`.
  This grants nothing — the oracle is a public PBKDF2 formula recomputable
  via hashlib with no import. The separation is source/import-graph level,
  which is the strongest meaning available for open toy code.

## Objective 2 — Temporal boundaries & reorg determinism: PASS (one aliasing finding)

Boundary matrix executed fresh per case: registration mined at H_ACT−1 and
H_ACT both valid (activation gates P *creation/spending*, not mining);
cutoff−1/cutoff valid, cutoff+1 skipped unfrozen; E-legacy accepted at
H_S−1, rejected at H_S. Reorg probes: registration removed by fork →
commitment gone, legacy path restored; fork from post-sunset back to 90 →
pre-sunset rules apply again on the new branch; double reorg from same fork
deterministic; caller-object mutation after genesis does not corrupt state
(clone-on-store holds).

**Finding F1 (snapshot aliasing, low severity in-toy):** `_snapshot()` copies
the UTXO *dict* but shares the UTXO *objects* (`snap.utxo is live.utxo` →
True, verified). Normal transitions never mutate stored UTXOs in place
(spend pops + clones outputs), so no conservation break was reachable in
probes. But a snapshot is not a deep freeze: any future code path that
mutates a stored UTXO would leak across branches. v0.5 should deep-copy
UTXOs in `_snapshot()` (or freeze UTXO objects) and add a regression test
that mutates a snapshot handle and verifies live state is unaffected.

## Objective 3 — Supply conservation & claim soundness: PASS in probes

- Malformed markers (bad PoP, junk leaf, forged txid, scheme 256/−1,
  after-cutoff, spent/nonexistent targets) are skipped without freezing,
  block-killing, or altering supply.
- Conflicting/malformed second registrations never displace a valid first;
  conservation `ΣUTXO + fees == issued` held across interleaved
  registrations, conflicts, sunset advance, and reorgs in all probes.
- Claim soundness: effectiveness + activation gates, exact-one P output to
  the pqcommit-bound vk, full canonical value − fee; claimed coins proven
  spendable end-to-end (second PQ spend accepted).
- No duplicate-output path found: structural checks reject collisions with
  existing UTXOs and with the tx's own inputs before mutation.

## Objective 4 — Spec gaps confirmed

1. **R11 race is real and now executable** (see Edge A below): with
   T_BREAK < H_REG_CUTOFF, first-valid-wins is first-*signer*-wins.
2. **Class-M entirely unmodelled** (see Edge B).
3. **Blinded U precommitment is partially already true** — correction to the
   audit premise: current registration verifies against the canonical
   pubkey *internally* but the marker never contains the pubkey, the
   canonical `exposed` set does not gain it, the coin's class stays U, and
   `AttackerView` cannot derive it post-break (all verified executably).
   What registration *does* reveal today: the target outpoint linkage and
   the fact/timing of commitment (plus vk + PoP + legacy sig over leaf).
   A blinded variant would additionally hide the outpoint↔leaf linkage
   until claim time. The pubkey-concealment property the premise worried
   about already holds.
4. **Snapshot aliasing (F1)** — internal, above.

## Edge Case A — Pre-break vs post-break registration race (SPEC FIRST)

**Executable result (this audit):** T_BREAK=50, attacker registers exposed
Class-E coin at 51 → owner registration at 60 recorded as conflict →
attacker claim succeeds, owner claim fails. Owner-first control: owner
registration at 0, attacker at 51 → conflict only, owner claim succeeds.
This is Theorem 1 + Theorem 3 in executable form: after the break,
first-valid-wins cannot distinguish owner from attacker, so *any* registration
window extending past an unknown T_BREAK is a race the owner can lose.
**Priority: spec first.** It is the core security claim of the whole
architecture (precommit *before* T_BREAK), it needs no new primitives, and
its spec output (registration-race semantics + "register before any plausible
T_BREAK" guidance + explicit unavoidable-loss cases) gates how B and C should
be designed. v0.5 tests: T_BREAK ∈ {0, 50, 89, 90, 91} × {owner-first,
attacker-first, same-block} × {E, U-revealed, U-concealed}.

## Edge Case B — Class-M 2-of-3 partial exposure (SPEC SECOND)

Design: UTXO kind `M2of3` carrying 3 pubkeys + threshold 2. Class rule by
*exposed-threshold*: exposed_count ≥ threshold → E-equivalent (frozen at
sunset unless precommitted with threshold legacy sigs over the leaf);
exposed_count < threshold → U-equivalent (post-sunset spends must land in P;
spend-time reveal race applies, modelled via AttackerView.observe_spend).
Attacker capability: derives keys only for keys in its visible set;
satisfies script iff derived-visible count ≥ threshold. This is a
straightforward generalization of the E/U rule and composes with A
(races per-threshold). Spec after A because its registration path reuses
A's race semantics.

## Edge Case C — Blinded Class-U precommitment (SPEC THIRD, reframed)

Premise correction per Objective 4.3: pubkey concealment already holds.
Remaining value: hiding *linkage* (which outpoint a leaf commits to) and
commitment metadata until claim. Design constraint discovered: current
`_try_register` verifies the legacy sig against the canonical coin at
registration — a blinded variant cannot do that check at registration time
(it would need the pubkey), so validation must move to claim time
(verify leaf↔sig↔canonical pubkey then), trading registration-time
validity for claim-time validity. That tradeoff (unverifiable-at-registration
blinded markers vs linkage privacy) is a genuine spec decision, but it is
an optimization of an already-safe property — hence third.

## Recommended v0.5 order

**A → B → C**, plus F1 snapshot deep-copy as a small hygiene fix folded
into whichever version lands first. A is the security core; B is new
coverage on settled semantics; C is a privacy refinement whose motivating
premise turned out to be mostly already satisfied.

*Independent audit — SharpEdge lab, toy-state-machine scope only.
Independent v0.3/v0.4 review by ChatGPT remains pending; this audit is
internal adversarial verification, not external certification.*
