# Responsible vulnerability reporting — BTC Cryptography Agility

**Status:** governance proposal by Kurtis (2026-12-14). This file is a new
project-governance addition, not a retroactive requirement of v0.1–v0.3 and
not part of the sealed bundles.

## Scope

This policy covers the **BTC Cryptography Agility research project** produced
by the SharpEdge lab: specifications, toy executable models, tests, evidence
bundles, and publications relating to it.

It is **not** a Bitcoin vulnerability-reporting channel. Suspected issues in
Bitcoin itself, Bitcoin Core, wallets, exchanges, or deployed cryptography
must go through the appropriate Bitcoin/project security process, not this
research project.

## What to report here

Report any reproducible problem in this project's materials, including:

- a transaction, state, or proof accepted by the model that violates a
  stated rule or guarantee;
- a registration, claim, reorganization, temporal-boundary, or
  information-model counterexample;
- a script/test that crashes, hangs, silently passes, or reports misleading
  success;
- a mismatch among specification, code, evidence, hashes, or status claims;
- a privacy, attribution, or handling problem in published evidence.

## How to report

1. **Do not publish exploit details publicly before maintainers have had a
   reasonable opportunity to reproduce and record the issue.**
2. Send a private report to the project contact named in `MAINTAINERS.md`.
   If no private contact is currently published, open a GitHub issue that
   contains only a non-sensitive summary (affected version, component, and
   observed symptom) and state that full details are available privately.
3. Include, when possible:
   - affected version and archive/file hashes;
   - exact reproduction script or transaction/state sequence;
   - expected rule/guarantee;
   - observed result;
   - whether the problem is correctness, security-relevant, availability,
     or documentation/evidence integrity.
4. Preserve the failing case exactly. Do not reduce it to a prose claim if a
   runnable counterexample exists.

## Handling commitments

Maintainers should:

- acknowledge receipt;
- reproduce or explain why reproduction failed;
- record the counterexample permanently;
- classify it as a falsification, limitation, harness defect, or
  documentation error;
- add a regression test when the issue is covered by the executable model;
- correct the relevant subsequent version without rewriting sealed releases;
- credit the reporter when they consent.

No reporter is promised a reward, formal CVE, production certification, or a
fixed disclosure date. Timelines should be stated honestly rather than
invented.

## Current project boundary

The sealed v0.1–v0.3 bundles are **research prototypes and toy-scale
models**. A report that breaks a toy-model guarantee is valuable research
evidence; it is not, by itself, a demonstrated vulnerability in Bitcoin or
in deployed cryptographic software.

Independent technical review of v0.3 by ChatGPT (GPT-6.2) remains **pending**
as of this governance proposal. That pending status must not be represented
as approval, certification, or a finding of vulnerability.
