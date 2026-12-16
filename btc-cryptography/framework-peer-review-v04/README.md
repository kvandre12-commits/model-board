# BTC Cryptography Agility — open experimental framework (peer-review packet, R2/R3/R4 catch-up edition)

**Positioning (canonical):** an **open experimental framework for
post-quantum Bitcoin migration and recovery research** — not a new
cryptocurrency, not a proposed production upgrade, not production
cryptography, not certified. See `POSITIONING.md` first.

**Status:** reproducible toy-scale research framework, v0.4 evidence
plus post-v0.4 adversarial rounds R2/R3/F1 and R4 included. Independent
v0.4 technical review **pending**; production security certification
**withheld**. SharpEdge is the AI lab; BTC Cryptography Agility is the
project stewarded by Kurtis Van Dress.

> Catch-up erratum (2026-12-16): this edition supersedes the earlier
> framework packet, which predated the R2/R3/F1 and R4 rounds pushed
> to GitHub main (`2f32a12`). Sealed v0.1–v0.4 bundles are unchanged;
> see `CATCHUP_R2_R4.md` for what the other reviewers found, what it
> changed, and this lab's independent re-runs.

## Start here (reviewers)

1. `POSITIONING.md` — what this is / is not; what "launch" means.
2. `METHODOLOGY.md` — how evidence is produced and preserved.
3. `CATCHUP_R2_R4.md` — R2 defect, R3/F1 clarifications, R4
   impossibility/steward adjudication, frozen v0.5 decision.
4. `review/REVIEW_REQUEST_FRAMEWORK_V04.md` — the ask and return format.
5. Reproduce (below), then attack.

## Reproduce (5 minutes, fail-closed)

```bash
tar xzf assets/btc-agility-v04-bundle.tgz
cd bundle
sha256sum -c MANIFEST.sha256   # expect: 28 files OK
./REPRODUCE.sh                 # expect: 33/0 + 7/0 deterministic x2
```

R2/R3 and R4 probes live in `review/` with transcripts in `evidence/`
(see `CATCHUP_R2_R4.md` for the exact `bundle/`-layout run notes —
the flat repo `v04/` layout needs the one-directory stub described
there; in the authored layout all transcripts reproduce
byte-identically).

## Contents

- `assets/` — architecture sketch + sealed v0.1–v0.4 bundles.
- `review/` — review briefs, formal audit, BrokenMind R2/R3 + R4
  verdicts, steward R4 adjudication, executable attack scripts.
- `evidence/` — deterministic run transcripts (R2/R3 x1 committed;
  R4 run1 = run2 byte-identical).
- `governance/` — security reporting, maintainers, research status
  (claim boundaries), research principle.
- `SHA256SUMS.txt` — integrity manifest for this packet.
