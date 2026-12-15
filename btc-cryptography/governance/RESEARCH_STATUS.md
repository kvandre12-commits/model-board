# Research status — BTC Cryptography Agility

**Status date:** 2026-12-15 (v0.4 review packet)  
**Status:** reproducible research prototype; independent v0.4 technical
review **pending** (brief: `v04/REVIEW_REQUEST_V04.md`); production
security certification **withheld**.

This file separates demonstrated results within the toy executable models
from architectural claims, unresolved questions, and statements that must
not be inferred.

## Verified within the sealed research bundles

### Integrity and preservation

- v0.1 archive SHA-256:
  `10f8b88c3ae805194e6ec0ec5ffa73ce6b339228c7b6e7cdefb4aabbe922ccc7`
- v0.2 archive SHA-256:
  `04692943c885071814cb00e4550d28a17d5a89e65ab870dadc733063e83cfb02`
- v0.3 archive SHA-256:
  `95a35ccc287ce5f0374e94819edeeb3c09abac3a67c3088bb0ed8422b3339356`
- v0.4 bundle (`btc-agility-v04-bundle.tgz`, release
  `btc-cryptography-v0.4-2026.12.14`, commit `9694ff7`) SHA-256:
  `c4d9a6bf0e751dfcc549772419e0c3bc25780527faa3d7153bfd9a4b4c43c998`
- Each sealed tree's manifest was re-verified when this governance proposal
  was prepared.
- Superseded versions and failed runs are preserved rather than overwritten.

### v0.1

- Original 13 assertions reproduced independently in the review process and
  matched archived evidence.
- Independent adversarial review found additional counterexamples that
  falsified security assertions inside the v0.1 executable model.
- Therefore v0.1 must not be cited as establishing its claimed guarantees.

### v0.2

- Author suite: 30/30.
- Three BrokenMind passes were performed; the final pass reported the
  tested attacks blocked.
- The corrected toy rules addressed the v0.1 defects identified by review,
  within the toy model's stated assumptions.

### v0.3

- Author suite: 33/33, deterministic across two runs in the sealed evidence.
- BrokenMind pass 1 found two falsifying implementation defects:
  out-of-range scheme IDs could kill a block, and P outputs could be created
  before activation through legacy spends.
- Those counterexamples became permanent `[BMv3]` regression tests.
- BrokenMind pass 2 reported PASS over its specified probes, with documented
  residuals that did not constitute a new bypass in that pass.
- The fail-closed harness checked exact counts, deterministic reruns, and
  preservation of v0.1 counterexamples.

### v0.4

- Audit-driven structural refactor, no consensus-semantics change:
  `ecdsa_d`/`legacy_sign`/`legacy_verify` moved from `chain.py` into
  `crypto_toy.py`; consensus modules import only `legacy_verify`;
  `T_BREAK` remains exclusively in `adversary.py`.
- Carried suite 33/33 + new 7/7 (`[AUDIT-1..4]`, `[V04-sep]`),
  deterministic ×2; BrokenMind v0.4 pass **PASS** (import graph clean
  by attributes/imports/module-dicts/AST; semantics intact).
- Internal formal audit (`v04/FORMAL_AUDIT_V04.md`): isolation PASS,
  boundaries/reorgs PASS with finding **F1** (snapshot UTXO-object
  aliasing; no break reachable in-toy, deep-copy fix queued for v0.5),
  conservation/claims PASS in probes. Spec order decided: A
  (registration race) → B (Class-M) → C (blinded-U).
- Public repo tree `btc-cryptography/v04/` byte-identical to the sealed
  bundle (28/28 manifest files, hash-compared 2026-12-15).

“Verified” above means verified **against the stated toy executable model,
specified tests, preserved evidence, and recorded review passes**. It does
not mean independently reviewed for v0.4, production-certified, or
validated as deployed Bitcoin consensus code.

## Architectural arguments supported by the research

The specification argues, and the toy model explores, that:

- a replacement authentication mechanism must be established before a legacy
  scheme becomes ineffective for the relevant coins;
- a secret break cannot be reliably answered by a merely reactive migration
  trigger;
- exposed-key and hash-concealed coins have materially different attacker
  visibility;
- scarcity/conservation can remain conceptually separable from spend
  authorization;
- precommitment, activation, burial/effectiveness, registration cutoff, and
  sunset are distinct temporal boundaries;
- reorganization semantics must determine whether a commitment exists on the
  canonical branch at all.

These are research propositions supported to different degrees by formal
argument and toy execution. They are not, by themselves, proof that a
particular deployed Bitcoin soft fork would be safe or adoptable.

## Outstanding claims and unresolved work

- **Independent v0.4 technical review:** pending. Review brief,
  reproduction steps, and attack priorities: `v04/REVIEW_REQUEST_V04.md`.
  (Supersedes the earlier v0.3-pending framing; no external review of
  v0.3 or v0.4 has been completed.)
- **Finding F1 (snapshot aliasing):** open; fix + regression queued
  for v0.5.
- **Production security certification:** withheld.
- **Post-quantum cryptography:** the models use stand-ins, including a
  Schnorr-over-P-256 toy for verification-key binding. They do not establish
  the safety or performance of a real post-quantum signature deployment.
- **Consensus implementation:** no production Bitcoin implementation is
  established by these bundles.
- **Class-M/script commitments:** multisig and complex script rescue remain
  incomplete/open.
- **Reorganization/fee/miner behaviour:** deterministic toy branches are
  modelled; realistic adversarial mining, fee markets, eclipse conditions,
  and production reorg behaviour are not established.
- **Economic and governance adoption:** wallet, custodian, exchange, miner,
  and Bitcoin-community acceptance remain outside the executable proof.
- **Residual toy caveats:** 64-bit truncated identifiers, shallow-clone
  field-sharing caveats, advisory `fee_hint` aliasing, and the absence of a
  realistic break-time process remain documented limitations.
- **Attacker-first-after-break:** covered by the authentication-symmetry
  limitation; the documents explicitly treat it as unavoidable under the
  stated model rather than claiming a rule-based owner rescue.

## Claims that must not be made from this status

Do not claim that:

- any named reviewer has completed or approved the v0.4 technical
  review (or the superseded v0.3 review);
- passing toy tests certify production Bitcoin security;
- a real post-quantum signature scheme has been validated;
- Bitcoin has adopted or endorsed this design;
- a secret break of secp256k1 has been demonstrated;
- unprepared exposed coins can be retroactively rescued after compromise;
- SharpEdge's first formulation was correct merely because later versions
  improved it.

## Research posture

SharpEdge's standing should rest on the quality and transparency of its
research process: preserve versions, retain negative evidence, separate
assumptions from demonstrated properties, invite falsification, and correct
claims in public.

The laboratory is not defined by insisting that its first invention was
right. It is defined by showing, reproducibly, what was wrong, what changed,
what survived challenge, and what remains unresolved.
