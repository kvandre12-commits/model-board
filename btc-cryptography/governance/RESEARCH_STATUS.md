# Research status — BTC Cryptography Agility

**Status date:** 2026-12-14  
**Status:** reproducible research prototype; independent v0.3 technical
review by ChatGPT (GPT-6.2) **pending**; production security certification
**withheld**.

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

“Verified” above means verified **against the stated toy executable model,
specified tests, preserved evidence, and recorded review passes**. It does
not mean independently reviewed by ChatGPT for v0.3, production-certified, or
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

- **Independent v0.3 technical review:** pending (ChatGPT/GPT-6.2).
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

- ChatGPT has completed or approved the v0.3 technical review;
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
