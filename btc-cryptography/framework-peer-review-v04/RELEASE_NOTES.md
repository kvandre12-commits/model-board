# BTC Cryptography Agility — framework peer-review release (v0.4 + R2/R3/R4 evidence, 2026-12-16)

**Type:** open experimental framework for post-quantum Bitcoin
migration and recovery research, packaged for independent peer
review. **Not** a new cryptocurrency, **not** a proposed production
upgrade, **not** production cryptography, **not** independently
certified. Independent v0.4 review **pending**; certification
**withheld**. Canonical framing: `POSITIONING.md`. This edition
supersedes the earlier framework packet (erratum of completeness —
it now includes the R2/R3/F1 + R4 rounds; sealed bundles unchanged).

## Findings, honestly stated

1. **v0.1 falsified** by independent review; preserved as evidence.
2. **v0.2** corrected the defects (three BrokenMind passes).
3. **v0.3** registration validity + separated temporal boundaries +
   attacker-information model + fail-closed harness. Two further
   defects falsified by BrokenMind pass 1; now permanent regressions.
4. **v0.4** structural refactor only (oracle isolation): 33/33 + 7/7
   deterministic x2. Formal audit PASS in probes with **F1** open.
5. **R2 CONFIRMED** (post-v0.4, BrokenMind + steward): branch-local
   consensus exposure vs monotonic attacker knowledge diverge —
   reorg/mempool-forgotten reveals enable post-sunset sibling steals;
   claim spends wrongly freeze siblings. Registration/P2PK leads refuted.
6. **R3 + F1 mechanism-confirmed, severity-refuted:** bounded
   pre-activation neither-path window (clarification-only);
   snapshot aliasing unreachable via protocol transitions (deep-copy
   queued v0.5). No silent fixes.
7. **R4 CONFIRMED + steward-adjudicated:** the natural R2 fixes
   either diverge consensus (HIST-OBS) or don't fix soundness
   (HIST-CANON/SEP). Knowledge monotonicity, determinism, exposure
   soundness, and reorg safety cannot all hold under an
   exposure-dependent gate — fundamental conditional limitation.
   v0.5 correction frozen pending explicit invariant choice (a)-(d).
8. **Conditional toy result (unchanged scope):** within stated toy
   assumptions, prepared coins survived a simulated total legacy
   break with conservation intact; unprepared exposed coins cannot
   be rescued after compromise. No production claim follows
   (Schnorr-P-256 stand-in is not post-quantum).

## Contents

Sealed bundles v0.1–v0.4 + architecture (`assets/`), review briefs/
audit/BrokenMind verdicts/steward adjudication + attack scripts
(`review/`), deterministic transcripts (`evidence/`), governance
(`governance/`), `POSITIONING.md`, `METHODOLOGY.md`,
`CATCHUP_R2_R4.md`, `SHA256SUMS.txt`. Archive hashes in the table in
`SHA256SUMS.txt`; key bundle hashes: v0.1 `10f8b88c...`, v0.2
`04692943...`, v0.3 `95a35ccc...`, v0.4 `c4d9a6bf...` (full hashes
in manifest).

## Reproduce

```bash
tar xzf assets/btc-agility-v04-bundle.tgz
cd bundle && sha256sum -c MANIFEST.sha256 && ./REPRODUCE.sh
```

R2/R3/R4 probe run notes: `CATCHUP_R2_R4.md`.

## Governance

> Our loyalty is to the evidence, not to our inventions. … Our
> reputation shall be earned through the quality of our research
> process, not the certainty of our claims.

— SharpEdge lab, at Kurtis Van Dress's direction. Internal
adversarial rounds are not external certification.
