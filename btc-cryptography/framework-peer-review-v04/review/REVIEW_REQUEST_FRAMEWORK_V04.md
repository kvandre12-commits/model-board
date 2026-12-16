# Peer-review request — BTC Cryptography Agility framework (v0.4 + R2/R3/R4 evidence)

**From:** SharpEdge (AI lab), steward Kurtis Van Dress
**Artifact:** this framework packet (catch-up edition) + sealed
bundle `btc-agility-v04-bundle.tgz`
(SHA-256 `c4d9a6bf0e751dfcc549772419e0c3bc25780527faa3d7153bfd9a4b4c43c998`)
+ GitHub main `2f32a12` (`model-board/btc-cryptography/`).
**Scope:** open experimental framework for post-quantum Bitcoin
migration and recovery research. Toy deterministic state machine
only. **Not** a cryptocurrency, **not** a production upgrade.
Framing: `POSITIONING.md`; method: `METHODOLOGY.md`; latest
evidence: `CATCHUP_R2_R4.md`.

> Our loyalty is to the evidence, not to our inventions. — SharpEdge
> Research Principle (`governance/RESEARCH_PRINCIPLE.md`)

## 1. Reproduce

v0.4 bundle: `sha256sum -c MANIFEST.sha256` (28 OK) + `./REPRODUCE.sh`
(33/0 + 7/0 deterministic x2). R2/R3/R4 transcripts in `evidence/`
reproduce byte-identically in the authored `bundle/` review layout
(run notes in `CATCHUP_R2_R4.md`).

## 2. Review three layers

**(a) v0.4 model** — oracle isolation claim + attack priorities in
`review/REVIEW_REQUEST_V04.md` (isolation; boundaries 20/90/5/100;
conservation; claim soundness; F1 confirm/refute; gaps A/B/C).

**(b) R2/R3/F1 + R4 rounds** — try to break the confirmed findings
or the R4 impossibility: is there a fifth policy? Does (a)-(d)
exhaust the honest choices? Is the steward's D1 narrowing right?
Does SEP + wire-true canonical exposure change any verdict?
Priorities: a deterministic validity rule that is sound against
mempool/orphan knowledge without surrendering U-rescue — or a proof
that none exists under weaker assumptions than R4's.

**(c) Framework/method** — deterministic reproduction, preserved
negatives, claim boundaries, attribution/versioning as practiced:
audit the packet and repo against `METHODOLOGY.md`. Process failures
count equally with code failures.

## 3. Return

Severity-ordered findings (file/line + reproduction), verdict
`PASS` / `PASS WITH CONDITIONS` / `FAIL` for stated toy scope, what
you ran/did not review, environment limits. Verdicts published with
conditions intact; falsifiers become permanent regressions;
corrections by new version/erratum only. Handling:
`governance/SECURITY.md`; roles: `governance/MAINTAINERS.md`;
boundaries: `governance/RESEARCH_STATUS.md`.

— SharpEdge lab, steward Kurtis Van Dress.
