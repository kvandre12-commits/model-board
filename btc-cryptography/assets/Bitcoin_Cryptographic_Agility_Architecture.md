# Bitcoin Cryptographic Agility: A Migration Architecture Under a Secret Legacy Break

**Status:** Research design sketch. Not a deployed proposal, not a BIP.
Parameters marked *illustrative* require consensus-process deliberation.
**Framing assumption:** The adversary below is hypothetical. There is no
verified public evidence that secp256k1 has been broken. The design treats a
secret break as an adversary model, not as a reported fact.

## TL;DR

1. **The 21M cap is preservable** even if ECDSA/Schnorr falls: amount
   validation does not depend on the signature scheme.
2. **Unconditional ownership continuity for dormant, exposed-key coins is
   not preservable** after a secret break. This is provable, not a matter of
   engineering effort (Theorems 1-3).
3. The best rule-based (non-discretionary) architecture is:
   deploy agile/post-quantum output types now, open a precommitment anchor
   now, then enforce a long-notice height sunset for exposed legacy keys.
   Precommitted coins remain claimable forever via the new scheme;
   unprecommitted exposed coins freeze rather than falling to an attacker.
4. Every guarantee is **conditional on migration/precommitment being
   confirmed before the adversary's effective break for that key**. Against
   a break that is already secret, no protocol can retroactively
   distinguish owner from attacker for unprepared exposed coins.
5. Answer to the research question: Bitcoin *can* make its cryptography
   replaceable without making ownership discretionary — ownership becomes
   **conditional on a public rule** (migrate or precommit in time), not
   subject to anyone's discretion. What it cannot do is make that
   continuity unconditional for owners who never act.

---

## 1. Adversary model and scope

**Adversary:** At some unknown time `T_b` (possibly already past, possibly
never), the adversary gains the ability to compute a legacy private key
from its public key for secp256k1 keys that are exposed on-chain. The
break is secret: no public proof, no observable trigger.

**Assumed intact:** SHA-256 / HASH160 preimage resistance, proof-of-work,
and the replacement (post-quantum) scheme. If hash functions and PoW also
fall, no migration design survives; that is out of scope, not a solvable
sub-problem.

**Out of scope:** theft by key theft (non-cryptographic), exchange
custody failures, quantum attacks on hash functions beyond Grover
speedup remarks where noted.

### Desirable properties

- **P1 Scarcity/conservation:** total issued supply follows the schedule;
  no UTXO can be claimed twice or inflated.
- **P2 Owner liveness:** a rightful owner who retains their key material
  can eventually move their coins.
- **P3 Non-owner exclusion:** no non-owner can move a coin.
- **P4 No involuntary forfeiture:** no owner's coins become permanently
  unspendable merely through inaction.
- **P5 No trusted party / no discretion:** claim validity is decided by
  deterministic public consensus rules only — no committee, foundation,
  court, or identity adjudicator.
- **P6 No attacker windfall:** a broken legacy scheme does not transfer
  dormant coins to whoever first exploits the break.

The research task is to maximize {P1-P6} jointly. Section 2 shows that
full joint maximization is mathematically impossible, and identifies
exactly which subsets are achievable.

---

## 2. Impossibility results

### Theorem 1 — Authentication symmetry after a break

**Claim:** For any UTXO whose legacy public key is exposed, once the
adversary can derive private keys from public keys, no verification rule
based on legacy signatures can distinguish owner from adversary.

**Proof sketch:** A legacy spend is accepted iff it presents a signature
valid under public key `P`. The owner holds `d` with `P = dG`; the
adversary computes the same `d` from `P`. Both produce satisfying
witnesses of identical form. Any predicate accepting the owner's spend
accepts the adversary's. There is no additional information in the
transaction that separates them. ∎

**Consequence:** For exposed coins, after `T_b`, P2 (owner can spend via
legacy auth) and P3 (non-owner cannot) cannot both hold. Something must
give: either legacy authorisation is retired (P2/P4 sacrificed for those
who did not prepare), or it is honoured (P3/P6 sacrificed — the attacker
spends), or a *different* authenticator established **before** `T_b` is
required (see the precommitment path in §4).

### Theorem 2 — Dormancy indistinguishability

**Claim:** No protocol can distinguish, for an unmoved exposed UTXO:
(a) a living dormant owner, (b) a lost/destroyed key, (c) a deceased
owner's estate, (d) an adversary holding the derived key.

**Proof sketch:** All four present identical on-chain state (an unspent
UTXO) and, post-break, identical signing capability. Distinguishing
(a)/(c) from (b)/(d) requires information the chain does not contain —
proof of personhood, intent, or survival — which by definition needs an
extrinsic adjudicator. ∎

**Consequence:** P4 (no forfeiture), P5 (no trusted adjudicator), and P6
(no windfall) cannot all hold for exposed coins after `T_b`. Any design
picks at most two; the third is surrendered *by rule*, openly.

### Theorem 3 — No reactive guarantee against a secret break

**Claim:** Any migration rule triggered by a public event (a proof of
break, an announcement, an observed theft) cannot guarantee protection
of exposed coins against a *secret* break.

**Proof sketch:** The adversary's advantage begins at `T_b`; a public
trigger occurs at `T_trigger >= T_b`, and if the break is secret and
profitable to hide, `T_trigger` may be arbitrarily later — or never. All
exposed coins not already migrated/precommitted before `T_b` are exposed
during `[T_b, T_trigger]` regardless of the trigger's design. A guarantee
must therefore be established *before* the earliest possible `T_b`, which
is unknowable and may be in the past. ∎

**Consequence:** "Defensible against a secretly compromised scheme" can
only mean: (i) shrink the prepared-in-advance window to zero for as much
supply as possible, starting now; (ii) deny the windfall after a
pre-announced sunset; (iii) accept that coins in neither category at
`T_b` have no rule-based rescue. Absolute retroactive insurance is
impossible — this is an information problem, not an implementation gap.

### Theorem 4 — Scarcity splits in two

**Claim:** P1 (cap/conservation) is achievable under a legacy break, but
"21M claimable by legitimate owners" is not jointly achievable with P4.

**Proof sketch:** Amounts and UTXO conservation are enforced by consensus
independently of who signs; an attacker spending a stolen UTXO does not
inflate supply. So the cap survives any signature break. But the
*claimable-by-owner* supply depends on authentication (Theorem 1): honour
legacy forever → attacker claims count toward the 21M (cap intact,
distribution destroyed); freeze unprepared exposed coins → effective
spendable supply drops below issued supply (cap intact, P4 violated).
There is no third accounting: a coin is either spendable by legacy auth,
spendable by a pre-established alternative auth, or unspendable. ∎

**Consequence:** Reports must track two numbers separately: *issued*
supply (schedule-bound, preserved) and *spendable* supply (reduced by
frozen coins). Conflating them hides the real cost of every option.

### Theorem 5 — No recovery without a prior authenticator

**Claim:** If an owner has lost their legacy key, or the legacy scheme is
broken, and no alternative authenticator was bound to the coin in
advance, then no protocol can authorise a transfer to the "real owner"
while excluding an impostor — without a trusted adjudicator.

**Proof sketch:** Authorisation requires presenting a secret/checkable
credential bound to the coin before the failure. Ex hypothesi none
exists. Post-hoc evidence (documents, testimony, exchange records) is
extrinsic information whose evaluation is discretionary — violating P5 —
and forgeable, violating P3. ∎

### Theorem 6 — The first-reveal race

**Claim:** Spending a legacy coin *after* `T_b` — whether migrating it or
spending it at all — races the adversary, with no protocol guarantee.

**Proof sketch:** A legacy spend must reveal the public key (or a
signature under it) to the mempool/network before confirmation. An
adversary observing the broadcast who can solve ECDLP faster than the
confirmation interval can broadcast a competing spend of the same UTXO
to themselves; the outcome is decided by fees/miners, not by ownership.
The owner's edge is only a head start (and fee-bumping ability), i.e. a
probabilistic advantage, not a guarantee. ∎

**Consequence:** Post-break migration improves expected outcome but
cannot be *guaranteed*. Only pre-`T_b` migration/precommitment (or the
dormancy safety of never-revealed keys, §3) carries guarantees.

### Corollary — the achievable frontier

For **exposed, unprepared** coins after a secret break, exactly one must
be surrendered: owner liveness via legacy auth (freeze), non-owner
exclusion (honour legacy spends), or rule-based adjudication
(identity/expert committee). Every real proposal, knowingly or not,
chooses which. This architecture chooses explicitly in §4-§5.

---

## 3. Coin classes (deterministic from chain history)

Classification must be computable by every node from public chain data —
no registry of persons, no discretion.

| Class | Definition | Post-break dormancy safety |
|---|---|---|
| **E — Exposed** | Legacy pubkey recoverable from chain: P2PK outputs; P2PKH/P2WPKH whose pubkey was ever revealed (reuse or prior spend); Taproot output keys (attacker deriving the output-key private key can key-path spend regardless of script path); spent multisig scripts | Unsafe dormant: adversary can spend without owner action |
| **U — Unexposed** | Hash-locked, pubkey never on-chain: unspent P2PKH/P2WPKH/P2WSH (incl. unrevealed multisig scripts) | Safe dormant vs. an ECDLP-only break: adversary holds only a 160-bit hash image; cannot initiate a spend. Risk appears only at spend time (Theorem 6) |
| **M — Multisig/script** | Script-path coins whose constituent keys/scripts are (partly) revealed | Treat as E if the revealed material lets a derived-key adversary satisfy the script; otherwise U until revealed. Per-type rules needed (Open Question 3) |
| **P — Agile/PQ** | Outputs under the new schemes of §4.1 | Safe under the new scheme's assumptions; legacy break irrelevant |

Class counts and value at risk are a **Phase 0 deliverable**: a
reproducible census over the UTXO set plus revealed-pubkey history.
No percentages are asserted here; the design does not depend on them,
but the sunset politics will.

---

## 4. Architecture: migrate-or-precommit sunset

### 4.1 Agile output types (deploy first, calmly)

New output types, activated by soft fork while legacy signatures are
still believed sound. Design requirements, scheme-agnostic:

- **Hash commitment on-chain:** the output script commits only to a
  32-byte digest `H(domain || scheme_id || verification_key)`. UTXO-set
  footprint and amount accounting are unchanged; key/signature size is
  paid only at spend time.
- **Scheme plurality:** activate at least two independent assumption
  families in parallel — e.g. a hash-based scheme (SLH-DSA/SPHINCS+
  family) and a lattice scheme (ML-DSA / FN-DSA family) — so coins are
  not hostage to a single new assumption. Optional high-assurance type:
  **hybrid AND outputs** requiring valid signatures under two schemes
  (breaking one family then suffices for nothing; cost is size).
- **Spend:** witness reveals verification key + signature(s); consensus
  checks digest match and signature validity over a sighash covering
  *all* inputs and outputs (no cross-transaction replay).
- **Conservative weight:** verification cost and byte size priced
  pessimistically (no optimistic witness discount assumptions until
  measured). Illustrative sizes: SLH-DSA signatures ~8-50 KB by parameter
  set; ML-DSA ~2.4-4.6 KB; FN-DSA ~0.7-1.3 KB. Mass-migration blockspace
  planning must use these numbers (§7).
- **No algorithm agility by committee:** each scheme is a fixed output
  type in consensus code. Adding a successor scheme later is another
  soft fork — slow, public, non-discretionary. This is agility at the
  *protocol* pace, which is the only kind Bitcoin can honestly offer.

### 4.2 Precommitment anchor (can open immediately, before any fork)

Owners bind a future claim to a coin *while legacy auth still
distinguishes them*, without moving the coin:

```
commitment_leaf = SHA256( domain || version || scheme_id
                          || SHA256(PQ_verification_key)
                          || target_outpoint )
published:       leaf in an OP_RETURN output (32 bytes; fits today's
                 standardness limits — no fork needed to start)
stored by owner: legacy signature over commitment_leaf, PQ private key
```

- The legacy signature is created and stored at registration time.
  (If the owner later loses the legacy key but kept the stored signature
  and PQ key, the claim still works.)
- Header-anchored inclusion: a claim presents the commitment transaction,
  its block header, and a Merkle path proving inclusion in a block at
  height `< H_S - burial_depth` (*illustrative* burial: 100 blocks,
  so reorgs cannot rewrite the pre-sunset record). Nodes already track
  the header chain; no new accumulator state is required. (Variant for
  class U: publish `H(leaf || legacy_sig)` from an unrelated fee input,
  revealing nothing about the target key until claim time — preserves
  U-class dormancy safety. Open Question 4.)
- Registration is *optional and non-binding*: until sunset, the owner
  retains full legacy spendability. Precommitment only matters if the
  sunset arrives with the coin unmigrated.

### 4.3 Sunset rules (height-based, no discretion)

Let `H_PQ` = activation height of §4.1 (+ §4.2 recognition), and
`H_S` = sunset height, fixed in the same upgrade, *illustrative* notice
period 4-6 years of blocks. From `H_S`:

1. **Class E legacy spends are invalid**, except via the claim path (3).
2. **Class U legacy spends remain valid only if every output is a
   class-P (agile) output.** No new legacy outputs. (Race caveat:
   Theorem 6 applies — this is best-effort rescue, not a guarantee.
   Owners who precommitted under the §4.2 variant avoid the race.)
3. **Precommitted claim path (classes E/U/M as specified):** a spend of
   the committed UTXO is valid iff it presents:
   - the PQ verification key matching the leaf (`SHA256(pk)` in leaf),
   - a valid PQ signature over the claim transaction,
   - the legacy signature over the leaf, valid for the target coin's
     key(s),
   - the header/Merkle inclusion proof (block `< H_S - burial`),
   - and pays the claimed amount (minus fee) **only** to a class-P
     output committing to that same PQ key.
   No deadline: precommitted claims remain valid indefinitely, so a
   dormant owner who registered once never forfeits (assumes PQ/hash
   intact; perpetual P4 for registrants).
4. **Class P spends:** unaffected, forever, under their scheme rules.
5. **Unprecommitted class-E coins at `H_S`:** frozen. They remain in the
   UTXO set, count in *issued* supply, and are permanently unspendable.
   This is the deliberate, pre-announced cost — chosen over transferring
   them to an attacker (see priority order, §5).

### 4.4 Why ordering matters

`H_PQ = commitment-recognition` must precede `H_S` by years, and
commitment *publication* can begin before either (OP_RETURN exists
today). Custodians/exchanges migrating cold storage early shrink the
E-class exposure before any deadline pressure exists. The sunset is
announced at deployment, so inertia works for preparation instead of
against it: the default future is "legacy E spends end at `H_S`",
and delaying that requires actively forking it away.

---

## 5. Requirement-by-requirement assessment

**Priority order (lexicographic, chosen explicitly because §2 forbids
maximizing all):** P1 scarcity/conservation > P5 no-discretion > P6 no
windfall > P4 minimise forfeiture subject to the above.

| Requirement | Verdict | Basis |
|---|---|---|
| Scarcity (P1) | **Preserved** | Amount/UTXO consensus untouched; claims spend existing UTXOs once; freeze creates nothing. Issued supply intact; *spendable* supply falls by frozen amount — reported separately (Thm 4) |
| No trusted party (P5) | **Preserved at runtime** | Validity = height + class + proofs. No identity, no allowlist, no claims board. Caveat: *deploying* any consensus change is a social-layer act (node/miner/economic coordination) — that is Bitcoin's normal governance, not a runtime trusted operator. Anyone may register, migrate, or claim; no one adjudicates |
| Secret-break defence (P6 + Thm 3) | **Conditional** | Coins migrated or committed before the adversary's effective break `T_b`: fully protected (attacker cannot forge PQ signatures or backdate leaves). Coins neither: no rescue exists (Thm 1-3) — freeze denies theft at the price of forfeiture. Class-U dormant coins: protected by hash concealment until spent |
| Minimise forfeiture (P4) | **Minimised, not eliminated** | Long notice; free-form precommitment (non-binding until sunset); perpetual claim window for registrants; U-class never frozen; direct migration available throughout. Residual forfeiture = unprecommitted E coins whose owners never acted by `H_S`. Eliminating even that residue requires honouring post-break legacy spends (attacker windfall) or discretionary adjudication (Thm 2) — both rejected by the priority order |
| Crypto agility | **Achieved at protocol pace** | Multiple schemes, hybrid option, successor schemes addable by soft fork. Agility ≠ invulnerability: each future scheme needs its own eventual sunset discipline (the regress ends only by making migration routine, cheap, and early — which is the point of deploying the machinery now) |

---

## 6. Alternatives considered and rejected

| Alternative | What it preserves | What it costs |
|---|---|---|
| **Do nothing; honour legacy forever** | P4 formally | P3/P6 completely: attacker sweeps all exposed dormant coins, incl. any long-lost supply; distribution legitimacy destroyed; cap intact but ownership fiction ends |
| **Freeze all legacy at `H_S`, no rescue path** | P1, P5, P6; simplest spec | Maximal forfeiture: includes all dormant U-class cold storage. Politically and ethically the hardest sell; unnecessary per §3 |
| **Identity-based claims** (documents, exchange records, expert panel) | Appears to rescue dormant owners | P5 destroyed; privacy destroyed; forgeable evidence; permanent trusted adjudicator with discretion over billions — the exact failure mode the research question excludes |
| **First-spend race** (honour whoever spends post-break) | P4 in form | Rewards the fastest attacker; outcome by fee/miner auction; honest owners lose systematically (Thm 6) |
| **Emergency trigger** (committee declares break, then migrate) | Nothing reliably | Thm 3: secret break precedes any declaration; plus P5 violation. Detection is not a protocol primitive |
| **Reassign frozen coins** (haircut/redistribution to active holders) | Keeps spendable supply constant | Violates ownership of registrants and non-registrants alike; requires discretionary allocation (P5); converts a cryptographic failure into a political one |

---

## 7. Parameters and open research questions

1. **Scheme selection.** Hash-based (conservative assumptions, ~8-50 KB
   signatures) vs. lattice (standardised, ~0.7-4.6 KB, younger maths)
   vs. hybrid-AND. Blockspace cost of a mass migration is dominated by
   this choice. *Research output needed:* measured verification costs,
   worst-case migration weight for the E+U census, and a weight schedule
   that cannot be gamed for DoS.
2. **Notice period `H_S - H_PQ`.** Longer ⇒ less forfeiture, more years
   exposed if `T_b` is early. Shorter ⇒ more forfeiture, less windfall
   window. There is no optimum derivable in the abstract; *illustrative*
   4-6 years aligns with one halving epoch plus wallet/custodian cycles.
3. **Class-M claim spec.** Multisig/script coins: which subset of
   signatures must sign the leaf, per script type? Taproot key-path vs.
   script-path classification edge cases. Direct migration may be the
   only supportable v1 path for complex scripts; the spec must say so
   honestly rather than imply coverage.
4. **Privacy-preserving commitment variant** (publish hash of
   leaf+sig, reveal at claim) vs. plain legacy-signed OP_RETURN.
   Tradeoff: U-class dormancy preservation vs. claim-witness complexity.
5. **Claim-path consensus implementation.** Header/Merkle inclusion
   verification inside consensus validation, per-legacy-type signature
   checking at claim time, and interaction with reorgs/burial depth.
   This is the largest engineering risk in the design; a non-consensus
   (script-only) equivalent via "wrap-to-agile-script" migration should
   be spec'd in parallel as a fallback:
   spend the coin *now* into a new script allowing legacy-before-`H_S`
   OR PQ-anytime. Same guarantees for wrapped coins, no historical
   proofs — at the cost of moving every rescued coin in a full spend.
6. **Second sunset for class U?** This design keeps U spends valid
   indefinitely (into P outputs only). If post-break solver speed makes
   the Theorem 6 race reliably losing, a later `H_S2` freezing
   non-precommitted U spends could be debated — by the same
   pre-announced, non-discretionary mechanism, never by committee fiat.
7. **PQ key management UX.** Larger keys/seeds, backup discipline,
   inheritance. A perfect consensus design with unusable wallets still
   forfeits coins — through lost PQ keys instead. Wallet work is on the
   critical path, not an afterthought.
8. **Census tooling.** Reproducible, independently auditable E/U/M
   classification of the live UTXO set, published continuously from
   Phase 0 so the exposure curve — not rhetoric — drives the timetable.

---

## 8. Implementation roadmap

- **Phase 0 — Measure and specify:** census tooling; BIP drafts for
  agile output types, commitment format, claim path; testnet
  implementations in at least two independent clients; formal spec of
  validation rules; DoS/weight analysis.
- **Phase 1 — Deploy agility:** soft-fork activation of class-P outputs
  and commitment recognition. Wallets ship PQ receive, legacy→PQ sweep,
  and one-click precommit. Exchanges/custodians migrate cold storage.
- **Phase 2 — Shrink exposure:** wallet defaults stop creating legacy
  outputs; consolidation/sweep campaigns for reused addresses; public
  exposure dashboard trending down. `H_S` already fixed and counting.
- **Phase 3 — Sunset:** at `H_S`, rules of §4.3 engage. Precommitted
  claims and U→P migrations continue; unprecommitted E spends cease.
- **Phase 4 — Routine agility:** successor schemes can be added by the
  same playbook decades early, while predecessors are still sound.
  The goal state: cryptographic replacement becomes boring maintenance,
  not an existential event.

---

## 9. Bottom line

Can Bitcoin make its cryptography replaceable without making ownership
discretionary? **Yes — with one explicit, unavoidable qualification.**

Replaceability can be entirely rule-based: public heights, public coin
classes, public proofs, no adjudicator anywhere. In that sense ownership
never becomes discretionary; it becomes *conditional* — hold via the new
scheme, or precommit your claim to it, before the published sunset.

What cannot be preserved is unconditional continuity for exposed coins
whose owners never migrate or precommit before a secret break takes
effect. Theorems 1-3 show the information needed to distinguish owner
from attacker simply does not exist in that case, and Theorem 5 shows no
post-hoc procedure can manufacture it without a trusted party.

So the honest guarantee set is: **the cap always; unprepared exposed
coins never; prepared coins (migrated, precommitted, or still
hash-concealed) yes.** Choosing the freeze over the attacker windfall,
and saying so years in advance in consensus code rather than deciding
under fire, is the entire architecture. None of it is costless — the
costs are just moved from a future catastrophe, paid by whoever the
attacker robs first, to a present, deliberate, publicly debatable
decision. That trade is the defensible one.
