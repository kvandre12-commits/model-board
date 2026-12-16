# Positioning — open experimental framework (canonical)

**Canonical sentence:** BTC Cryptography Agility is an **open experimental
framework for studying post-quantum Bitcoin migration and recovery** —
executable toy models, deterministic experiments, adversarial testing,
and preserved negative results. It is **not a new cryptocurrency** and
**not a proposed production upgrade**.

## What this is

- An open, versioned research framework: specification sketches,
  executable toy state machines, fail-closed reproduction harnesses,
  adversarial attack scripts, and evidence bundles with hashes.
- A laboratory for asking falsifiable questions about a future
  post-quantum transition on Bitcoin — e.g. what happens to exposed-key
  (E) vs hash-concealed (U) coins, precommitment, activation/cutoff/
  burial/sunset boundaries, reorg locality, and supply conservation
  under a simulated legacy-signature break.
- A public record in which failures are preserved: v0.1 was falsified,
  v0.2/v0.3 corrected it, v0.4 refactored structure without changing
  semantics, and every falsifier became a permanent regression test.
- A peer-review invitation: reproduce, attack, contradict — and have
  the contradiction preserved as evidence. See `review/` and
  `METHODOLOGY.md`.

## What this is not

- **Not a new cryptocurrency.** No network, no token distribution, no
  market, no wallet for economic use, no genesis allocation meant to
  acquire value. The miniature chain inside the bundle is laboratory
  equipment — a deterministic apparatus for running migration
  experiments — not a launched coin. Do not describe, market, or
  trade it as one.
- **Not a proposed production upgrade.** This packet makes no claim
  that Bitcoin should, must, or will adopt this design; it is not a
  BIP submission, not Bitcoin Core code, and carries no endorsement
  by Bitcoin, its developers, or any named reviewer. Any real
  deployment would require the ordinary public consensus process,
  production cryptography, independent audit, and years of review —
  none of which this toy framework provides or asserts.
- **Not production cryptography.** Legacy signatures are an HMAC
  stand-in with a PBKDF2-simulated break oracle; the replacement
  stand-in is Schnorr-over-P-256 key binding, **not** post-quantum.
  Identifiers are 64-bit truncated; reorgs/fees/miners are toy-scale.
- **Not certified or independently approved.** Independent v0.4
  review is pending; BrokenMind and the formal audit are internal
  adversarial passes, explicitly not external certification.

## What "launch" means here

Launch = **public release of the experimental framework for peer
review and falsification** (this packet), followed by versioned
corrections (v0.5: F1 deep-copy fix, spec A registration race, …)
informed by whatever reviewers return — including FAIL verdicts.
Launch never means coin issuance or a production Bitcoin upgrade.

## Why the framework may outlast the first design

The durable contribution may be the method, visible across v0.1–v0.4:

1. Deterministic, reproducible experiments (fail-closed harness,
   exact counts, rerun equality).
2. Preservation of negative results (falsified versions kept, hashed,
   and re-exercised by later harnesses).
3. Explicit boundaries on security claims (toy scope stated wherever
   results are stated; see `governance/RESEARCH_STATUS.md`).
4. Public attribution and versioned evidence (prior art credited,
   bundles sealed, corrections as new versions/errata — never silent
   rewrites).

A first protocol sketch becomes less valuable every time a reviewer
breaks it; a trustworthy process for breaking, fixing, and recording
designs keeps paying off across every successor design. That process
is the framework being offered for peer review.

## Correct one-line descriptions

Use: "an open experimental framework for post-quantum Bitcoin
migration and recovery research."
Do not use: "a new Bitcoin upgrade proposal," "a post-quantum coin,"
"production-ready," "certified," or "endorsed" (see the forbidden-
claims list in `governance/RESEARCH_STATUS.md`).
