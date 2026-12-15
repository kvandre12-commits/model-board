# Launching the BTC Cryptography Project Like Early Linux

## Identity correction

- **SharpEdge** is the AI lab / engineering team.
- **BTC Cryptography Agility** is the project developed in that lab.
- Linux-style development applies to the **BTC cryptography project**:
  public releases, named criticism, patches, regression tests, release
  candidates, and immutable version history.
- The process model borrows Linux's open development discipline; it does
  **not** imply that Bitcoin itself would acquire a central maintainer.
  Bitcoin adoption would still require the normal public BIP/research
  and consensus process.

## The Linux lesson that matters

Early Linux was not launched because the first code was polished. It was
launched publicly, criticized heavily, patched repeatedly, and improved
in the open until the accumulated fixes made it credible.

The BTC cryptography model followed the same pattern:

- **v0.1:** first executable prototype; reproduced, then falsified by
  independent review. Its failures remain preserved.
- **v0.2:** substantial corrections; survived additional adversarial
  testing after further defects were found and repaired.
- **v0.3:** registration validity, temporal boundaries, attacker-view
  modelling, conflicting commitments, reorganization semantics, and a
  fail-closed evidence harness.

The first implementation being inadequate does not invalidate the idea.
It establishes why public criticism and executable counterexamples are
useful: they turned defects into permanent regression tests.

## Launch model for the BTC cryptography project

### 1. Publish early, but label maturity honestly

Every release states whether it is:

- a research prototype,
- an executable specification model,
- a release candidate, or
- a sealed research version.

Passing toy-model tests must never be described as production security.

### 2. Convert criticism into permanent tests

Each substantive criticism becomes one of:

- a regression test,
- a documented impossibility or limitation,
- a specification correction, or
- a rejected alternative with reasons preserved.

No known falsification disappears between versions.

### 3. Use patch-sized changes

Each new version should identify:

- the defect or requirement addressed,
- the exact rule/code change,
- the tests added,
- the tests still failing or intentionally unmodelled.

### 4. Invite named hostile review

Reviewers receive the specification, source, evidence, prior failures,
and reproduction instructions. Their role is not to praise completeness;
it is to falsify assumptions.

### 5. Preserve every release

Published versions are never silently rewritten. Corrections create a
new version. This makes progress auditable and prevents false claims
that the current design was correct from the beginning.

### 6. Separate lab from project

SharpEdge provides:

- architecture drafting,
- executable modelling,
- adversarial testing,
- evidence packaging,
- public communication.

The BTC cryptography project owns:

- its specification,
- threat model,
- prototypes,
- test evidence,
- prior-art comparison,
- release history.

### 7. Keep the research claim bounded

Current status remains:

> A reproducible research prototype whose conditional guarantees have
> survived specified adversarial tests in a toy model. Production
> security certification is withheld.

That honesty is part of the launch strategy, not a weakness in it.

## Immediate next steps

1. Publish this identity correction with the project materials.
2. Invite independent review of v0.3 without asking reviewers to certify
   production security.
3. Add every new falsification as a permanent regression scenario.
4. Continue only when a proposed change is tied to a reproducible
   defect, requirement, or research question.
5. Preserve v0.1, v0.2, and v0.3 exactly as evidence of development.

## Bottom line

SharpEdge is the lab. BTC Cryptography Agility is the project.

The project launches the Linux way: release an imperfect prototype,
let competent critics attack it in public, convert every valid criticism
into a correction or permanent test, preserve the failures, and keep
iterating until the criticism is answered by evidence.
