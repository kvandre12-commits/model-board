# Steward adjudication — R4 external review challenge (v0.4 / commit 9694ff7)

**Hypothesis:** Making consensus exposure history-monotonic may correct R2 while
introducing consensus divergence between nodes with different observation histories.

**Steward verdict: CONFIRMED** — with the precise scope below. Evidence was delegated
to BrokenMind (Helios session) falsification-first, then steward independently re-ran
all probes twice. Sealed v0.4 bundle verified unchanged (MANIFEST 28/28 OK before and
after); the v0.5 R2 correction was NOT implemented pending this adjudication.

## Executable evidence (steward-reproduced, deterministic x2)

- Script: `brokenmind_r4_attacks.py` SHA-256 `8236c3323d2e703b894462a1a5160d694cee2252925e73f919830c0cc8bccb21`
- Transcripts: `evidence_r4/bm_r4_run1.txt` = `bm_r4_run2.txt` = steward runs,
  SHA-256 `f7ba8376df655ef4d629c63936f828bc9d630efa7391c3afff75b4b3f8c7631d`
  (78 RESULT lines, exit 0; honesty scan: attacker signing only via `AttackerView`
  `legacy_sign_as`/`steal_tx`; owner signing only via documented toy conflation
  `crypto_toy.py:5-9`; no direct stored-UTXO mutation in R4 harness).
- Canonical equality: fingerprint = height + header-hash chain + UTXO projection +
  commitments + issued/fees (`brokenmind_r4_attacks.py:69-78`); `canon_eq=True` in
  every evaluation, 16/16 canonical-equality controls OK.

Strongest lines (verbatim from transcripts):
```
RESULT hypothesis_HISTOBS_A DIVERGENT decisions={'A': False, 'B': True, 'C': True} [same canonical chain, same tx bytes] HYPOTHESIS CONFIRMED for HIST-OBS
RESULT HIST-OBS A_orphan A class=E member=in accepted=False canon_eq=True adversary_knows_pk=True observed=True canon_exposed=False histcanon=False
RESULT HIST-OBS A_orphan B class=U member=out accepted=True canon_eq=True adversary_knows_pk=True observed=False canon_exposed=False histcanon=False
RESULT hypothesis_HISTOBS_B DIVERGENT decisions={'A': False, 'B': True, 'C': True} [same canonical chain, same tx bytes] HYPOTHESIS CONFIRMED for HIST-OBS
RESULT hypothesis_SEP_A validity_agree=True accepted_any=True adversary_knows_pk=True sep_equals_cur=True [validity convergent; soundness: knowing-adversary steal accepted=True]
RESULT hypothesis_HISTCANON_A validity_agree=True accepted_any=True adversary_knows_pk=True [deterministic; soundness fails as CUR]
RESULT HIST-SYNCLOG A_orphan_PREsync C class=U member=out accepted=True canon_eq=True [EXTRA ASSUMPTION: observation log as consensus data synced to C] pre-sync
RESULT HIST-SYNCLOG A_orphan_POSTsync C class=E member=in accepted=False canon_eq=True [EXTRA ASSUMPTION applied] post-sync log transfer
```

## Adjudication (where I narrow BrokenMind)

1. **HIST-OBS reading — hypothesis confirmed executably.** Under node-local
   history-monotonic observed exposure, A (saw orphan/mempool reveal) rejects while
   B and fresh-sync C accept the identical post-sunset sibling spend on the identical
   canonical chain. Both scenarios A and B diverge. This violates consensus
   determinism as specified: spec §3 L190-191 ("computable by every node from public
   chain data"), P5 L58-60, §5 "Validity = height + class + proofs" L316, R12
   branch-local eligibility (`chain.py:19-23`).
2. **HIST-CANON reading — deterministic but not an R2 fix.** Union over canonical
   ancestors only reverts on reorg exactly like CUR; steal still accepted with
   `adversary_knows_pk=True, canon_exposed=False, histcanon=False`. Agree with
   BrokenMind: the R2 disposition wording ("history-monotonic / append-only reveal
   log", `BROKENMIND_R2R3_VERDICT.md:90-92`) conflates these two readings and must
   not be implemented as written.
3. **SEP — separation is hygiene, not security.** Validity converges (equals CUR)
   but the knowing-adversary steal is still accepted at every node. Keeping
   `canonical_exposure` / `observed_exposure` / `adversarial_knowledge` separate is
   necessary bookkeeping — with validity fed only by `canonical_exposure` — and
   does not by itself resolve R2. Confirmed.
4. **D1/HIST-OBS/C caveat (steward narrowing).** BrokenMind's extra D1 divergence
   (fresh node C class=U on a *canonical* reveal because its local overlay was not
   repopulated during replay) is implementation-dependent: a careful HIST-OBS node
   could record wire reveals while validating synced blocks. I do NOT rely on D1/C
   for the verdict; A/B divergence is irreparable by replay because the reveal is
   absent from canonical data entirely. BrokenMind already labels this correctly.
5. **HIST-SYNCLOG** agrees only after the explicitly labelled completeness transfer;
   pre-sync diverges. Treat strictly as conditional on an added synchrony
   assumption, not a free fix.

## Four-invariant verdict

Under current assumptions with an exposure-dependent E/U validity gate, all four
cannot hold simultaneously: (1) monotonic adversarial knowledge holds model-natively
(`adversary.py:42-54`; Thm 6 mempool L166-172); (2) determinism fails under
HIST-OBS; (3) exposure soundness fails under CUR/HIST-CANON/SEP (canonical U is not
proof of adversarial ignorance — spec E "ever revealed" L195 / U "never on-chain"
L196 silently equates canonical reveals with all reveals, while Thm 6 guarantees
reveals escape the canonical chain); (4) no policy satisfies reorg safety's both
halves (finality repairs orphan case A only, never mempool case B).

Classification: **fundamental architectural limitation (conditional) + specification
defect in the R2 disposition wording**. Not a v0.4 implementation bug: CUR conforms
to §3 determinism; the spec's own priority order (P1>P5>P6>P4, L309-311) and Thm 1
symmetry (L74-90) already forbid joint maximization.

## Disposition — no silent weakening, correction still frozen

- v0.5 R2 correction remains UNIMPLEMENTED in sealed v0.4 pending an explicit
  architectural choice among: (a) complete observation dissemination as consensus
  data, (b) remove exposure gate (freeze-all-legacy, spec L328 — open surrender of
  U-rescue liveness), (c) explicitly scope soundness to canonical reveals only
  (documented guarantee weakening, spec §4.3 + RESEARCH_STATUS), (d) finality
  (insufficient alone; B untouched).
- Recommended v0.5 direction (for steward + external reviewer decision, not yet
  adopted): three separated sets; validity from `canonical_exposure` only (wire-true
  legacy reveals — this sub-fix for R2(ii) claim-spend pollution is independent and
  safe); `observed_exposure` advisory-only (wallet warnings); `adversarial_knowledge`
  analysis-only. Record which invariant is surrendered before any exposure code lands.
- Recommended permanent tests from BrokenMind R4 verdict §6 are endorsed, with D1
  sync-replay semantics pinned explicitly if `t_r4_histobs_*` is adopted.

Credit: hypothesis and four-invariant framing from external review; falsification
attempt and executable two-node evidence from BrokenMind; steward re-run/adjudication
above. External v0.4 review remains pending overall; R4 is adversarial verification,
not certification.

— SharpEdge steward adjudication, 2026-12-15. Toy-state-machine scope only.
