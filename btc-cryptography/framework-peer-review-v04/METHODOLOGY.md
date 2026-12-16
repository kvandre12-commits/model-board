# Methodology — how this framework produces evidence

Steward direction (Kurtis Van Dress, 2026-12-16): deterministic,
reproducible experiments; preservation of negative results; explicit
boundaries on security claims; public attribution and versioned
evidence. This file states how those commitments operate in practice,
so a reviewer can audit the process itself — not just the code.

## 1. Deterministic, reproducible experiments

- Every sealed bundle ships a manifest (`MANIFEST.sha256`) and a
  fail-closed reproduction script (`REPRODUCE.sh`): hash mismatch or
  test-count drift fails loudly instead of passing quietly.
- Harnesses assert **exact counts** (v0.4: 33 carried + 7 new tests,
  BrokenMind `BLOCKED` count = 17) and **rerun determinism x2**
  (byte-identical stdout across trials) before declaring success.
- Toy models use stdlib-only, seeded/deterministic constructions
  (deterministic Schnorr nonces, explicit `T_BREAK` test parameter)
  so an outsider can reproduce a result in minutes and get the same
  answer. Environment limits must be reported by reviewers alongside
  results.

## 2. Preservation of negative results

- Superseded and falsified versions are kept and hashed, never
  overwritten: v0.1 (falsified by independent review) is re-exercised
  inside the v0.3/v0.4 harnesses; its counterexamples must keep
  succeeding as falsifications or the harness fails.
- Every falsifier becomes a **permanent regression test** (e.g.
  `[BMv3]` scheme-range and pre-activation-P defects; `[AUDIT-*]`,
  `[V04-sep]` separation tests). A fix that cannot point to the
  preserved counterexample it answers is not accepted as a fix.
- Known open defects stay explicitly open until fixed in a new
  version: **F1** (snapshot UTXO-object aliasing, deep-copy fix
  queued for v0.5) and spec gaps **A** (post-break registration race),
  **B** (Class-M multisig), **C** (blinded-U linkage privacy), in
  that audited priority order.

## 3. Explicit boundaries on security claims

- Every result is scoped: "verified **within the toy executable
  model**, under stated assumptions" — never production Bitcoin
  security. `governance/RESEARCH_STATUS.md` separates verified toy
  results, architectural arguments, unresolved questions, and claims
  that must not be made; reviewers are bound by the same list.
- Adversarial roles are labelled honestly: BrokenMind (Helios
  session) and the formal audit are **internal** challenge mechanisms,
  not independent review and not certification. Independent review
  status is reported as pending until a named reviewer actually
  completes it, with scope and date.
- Impossibility results are published with the positive results
  (authentication symmetry, dormancy indistinguishability, secret-
  break reactivity, scarcity split): what cannot be guaranteed is
  part of the evidence, not a footnote to conceal.

## 4. Public attribution and versioned evidence

- Prior art is credited (BIP-360/BIP-361 attribution in bundles; no
  originality claimed for sunset/exposure ideas). Contributions are
  recognized without prejudice toward their source — human or
  artificial — per `governance/RESEARCH_PRINCIPLE.md`.
- Sealed bundles are immutable: corrections land as new versions or
  errata with new hashes (this framework packet is such an erratum
  of framing; v0.1–v0.4 bundles are byte-unchanged). Archive hashes
  are published in `governance/RESEARCH_STATUS.md` and re-verified
  at packaging time.
- Reviewer verdicts will be published with conditions intact and
  falsifiers converted to regression tests; responsible reporting
  follows `governance/SECURITY.md`, accountable roles
  `governance/MAINTAINERS.md`.

## Lifecycle

Hypothesis (architecture sketch) -> executable toy model ->
internal adversarial falsification (BrokenMind) -> independent peer
review -> preserve falsifiers -> corrected new version -> regression
tests -> repeat. The framework's claim is that this loop, run in
public with receipts, is more valuable than any single sketch it
currently holds — including the migrate-or-precommit sunset sketch
used as its first worked example.
