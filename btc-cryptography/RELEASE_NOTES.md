# BTC Cryptography Agility — public research release (2026-12-14)

**Type:** reproducible toy-scale research prototype. **Not** production
cryptography, **not** deployed Bitcoin code, **not** independently
certified. Independent v0.3 technical review by ChatGPT (GPT-6.2) is
**pending**; production security certification is **withheld**.

## What this is

A public, versioned record of an adversarially tested research process:
designing a cryptographically agile Bitcoin migration architecture
(migrate-or-precommit sunset), implementing it as an executable toy
model, having it falsified, correcting it, and preserving every failure.

- **SharpEdge** is the AI lab that produced this work.
- **BTC Cryptography Agility** is the project being released.

## Findings, honestly stated

1. **v0.1's security guarantees were falsified in its own executable
   model** by independent review (unbound PQ secret, truncated witness
   coverage, caller-supplied inputs inflating supply, claim splits).
   v0.1 is preserved below as evidence, not as a valid result.
2. **v0.2** corrected those defects; three adversarial (BrokenMind)
   passes were needed before the tested attacks were blocked.
3. **v0.3** added registration validity with proof-of-possession,
   separated temporal boundaries (activation / registration cutoff /
   burial / sunset), an explicit attacker-information model,
   conflict and reorganization semantics, and a fail-closed harness.
   BrokenMind pass 1 falsified two further defects (scheme-range block
   kill, pre-activation P-output creation); both became permanent
   regression tests. Pass 2 reported PASS on its probes.
4. **Conditional result:** within the toy model's assumptions, prepared
   coins (migrated, validly precommitted, or hash-concealed) survived a
   simulated total legacy-signature break under deterministic rules,
   with supply conservation intact. Unprepared exposed coins cannot be
   rescued after compromise (authentication-symmetry limitation) —
   documented, not concealed.
5. **No production claim follows.** The PQ stand-in is Schnorr-over-
   P-256 (not post-quantum); identifiers are 64-bit; reorgs/fees/miners
   are toy-scale; no Bitcoin implementation exists from this work.

## Contents

| Asset | SHA-256 |
|---|---|
| `assets/btc-agility-publication.tgz` (v0.1, falsified — preserved) | `10f8b88c3ae805194e6ec0ec5ffa73ce6b339228c7b6e7cdefb4aabbe922ccc7` |
| `assets/btc-agility-v02-bundle.tgz` | `04692943c885071814cb00e4550d28a17d5a89e65ab870dadc733063e83cfb02` |
| `assets/btc-agility-v03-bundle.tgz` | `95a35ccc287ce5f0374e94819edeeb3c09abac3a67c3088bb0ed8422b3339356` |
| `assets/Bitcoin_Cryptographic_Agility_Architecture.md` | see `SHA256SUMS.txt` |
| `assets/BTC_Cryptography_Linux_Launch_Plan.md` | see `SHA256SUMS.txt` |
| `assets/Linux_Model_Adoption_Plan.md` | see `SHA256SUMS.txt` |
| `governance/SECURITY.md` | see `SHA256SUMS.txt` |
| `governance/MAINTAINERS.md` | see `SHA256SUMS.txt` |
| `governance/RESEARCH_STATUS.md` | see `SHA256SUMS.txt` |
| `governance/RESEARCH_PRINCIPLE.md` | see `SHA256SUMS.txt` |

Every bundle contains its own manifest, failed-run history, reproduction
script, and prior-art comparison (BIP-360/BIP-361 attribution included;
no originality claimed for the sunset/exposure ideas).

## Reproduce

```bash
tar xzf assets/btc-agility-v03-bundle.tgz
cd bundle && ./REPRODUCE.sh   # fail-closed; expect 33/0 x2 deterministic
```

## Governance

`SECURITY.md` (responsible reporting), `MAINTAINERS.md` (accountable
roles), `RESEARCH_STATUS.md` (verified vs outstanding claims), and
`RESEARCH_PRINCIPLE.md` govern this project:

> Our loyalty is to the evidence, not to our inventions. … Our
> reputation shall be earned through the quality of our research
> process, not the certainty of our claims.

— SharpEdge lab, at Kurtis Van Dress's direction. Advisory research
publication; not an official statement by any reviewer named.
