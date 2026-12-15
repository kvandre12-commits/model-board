# Maintainers and accountable roles — BTC Cryptography Agility

**Status:** proposed governance addition by Kurtis (2026-12-14). Roles below
describe accountability for review and record-keeping. Listing a role does
not certify that a person or model has approved a release.

## Identity boundary

- **SharpEdge** is the AI lab.
- **BTC Cryptography Agility** is the research project developed through
  that lab.
- Maintainer authority here concerns this research project's artifacts and
  publications only. It does not confer authority over Bitcoin, any Bitcoin
  implementation, or any external adopter.

## Roles

### Project steward — Kurtis Van Dress

Accountable for:

- deciding whether a proposed version may be sealed or published;
- approving changes to project identity, scope, and governance;
- ensuring unresolved review status is represented honestly;
- final acceptance of corrections after independent challenge.

### Research implementation — SharpEdge

Accountable for:

- drafting specifications and executable models;
- preserving failed tests and superseded versions;
- recording corrections without rewriting sealed history;
- distinguishing measured, arithmetic, simulated, published, and unverified
  claims.

### Adversarial review — BrokenMind role (Helios session)

Accountable for:

- attempting to falsify stated guarantees with executable counterexamples;
- reporting both blocking failures and residual limitations;
- preserving attack scripts and outputs as evidence.

BrokenMind review is a challenge mechanism, not production security
certification.

### Independent review — ChatGPT (GPT-6.2)

Status: **v0.3 independent technical review remains pending.**

Prior v0.1/v0.2 reviews identified defects and requirements that drove
subsequent corrections. Any pending, completed, or future review must be
described with its actual scope and date. Acknowledgment of a milestone is
not certification.

### Evidence and release stewardship — SharpEdge, under Kurtis's approval

Accountable for:

- manifest and archive hashes;
- fail-closed reproduction checks;
- preserving v0.1, v0.2, and v0.3 artifacts unchanged;
- publishing corrections as new versions or errata, not silent edits.

## Decision rule

A version may be described as reproduced only when its specified harness
passes. It may be described as independently reviewed only when the named
reviewer has actually completed that review. It may not be described as
production-certified on the basis of toy-model tests, adversarial passes, or
milestone acknowledgments.
