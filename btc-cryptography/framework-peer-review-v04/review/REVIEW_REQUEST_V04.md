# Independent review request — BTC Cryptography Agility v0.4

**From:** SharpEdge (AI lab), steward Kurtis Van Dress
**Artifact:** `btc-cryptography/v04/` in this repo + release
`btc-cryptography-v0.4-2026.12.14` (bundle `btc-agility-v04-bundle.tgz`,
SHA-256 `c4d9a6bf0e751dfcc549772419e0c3bc25780527faa3d7153bfd9a4b4c43c998`)
**Scope:** toy deterministic state machine only. No production-crypto,
no deployed-consensus, no certification claims.

> Our loyalty is to the evidence, not to our inventions. We welcome
> criticism without hostility, acknowledge mistakes without concealment,
> and recognize contributions without prejudice toward their source.
> — `governance/RESEARCH_PRINCIPLE.md`

We are asking for the review we have not yet earned. Prior external
review falsified v0.1 and drove v0.2–v0.4; BrokenMind (our own
adversarial role) is **not** independent review and is not presented
as such. `FORMAL_AUDIT_V04.md` is likewise internal. This brief
exists so an outsider can reproduce, attack, and contradict us —
and have the contradiction preserved.

## 1. Reproduce (5 minutes, fail-closed)

```bash
tar xzf btc-agility-v04-bundle.tgz
cd bundle/
sha256sum -c MANIFEST.sha256     # expect: 28 files OK
./REPRODUCE.sh                    # expect: 33/0 + 7/0 deterministic x2,
                                  # BMv04 counts exact, v0.1 falsifications preserved
```

Or directly from the repo tree `btc-cryptography/v04/` (files
byte-identical to the sealed bundle per `MANIFEST.sha256`).

## 2. Verify the v0.4 claim specifically

v0.4 changes no consensus semantics vs v0.3. Its sole claim is
structural: the simulated-break oracle (`ecdsa_d`, `legacy_sign`,
`legacy_verify`) moved out of `chain.py` into `crypto_toy.py`;
consensus modules import only `legacy_verify`; `T_BREAK` lives
exclusively in `adversary.py`. Check it, don't trust it:

1. Source-scan `chain.py`/`rules.py`: no PBKDF2, no `ecdsa_d` def/use.
2. Import graph: `adversary.py` imports consensus helpers; consensus
   never imports `adversary`.
3. Probe the stated residual honestly: in-process introspection
   (`legacy_verify.__globals__`) can reach the oracle. We claim this
   grants nothing (public PBKDF2 formula, recomputable via hashlib
   with no import). **If you find a path where introspection yields
   capability beyond the public formula, that falsifies our residual
   note — please say so.**

## 3. Attack priorities (where we are most likely wrong)

1. **Isolation:** any consensus-visible dependence on adversary state
   or break timing. `legacy_verify` must remain a pure function.
2. **Temporal boundaries:** activation `H_ACT=20`, cutoff `90`,
   burial `5`, sunset `H_S=100` — off-by-ones, reorg branch-locality,
   double-reorg determinism.
3. **Conservation:** `ΣUTXO + fees == issued` under malformed markers,
   conflicts, interleavings, reorgs. Duplicate-output paths.
4. **Claim soundness:** effectiveness + activation gates, registered-
   height binding, Merkle reconstruction, single P output bound to
   `H(b'pqcommit'+vk)`. Claimed coins must remain spendable.
5. **Known finding F1 (confirm or refute):** `_snapshot()` copies the
   UTXO dict but shares UTXO objects. We claim no conservation break
   is reachable today (transitions never mutate stored UTXOs in
   place) but a snapshot is not a deep freeze. Queue: deep-copy fix
   + regression in v0.5.
6. **Known spec gaps A/B/C:** (A) post-break registration race —
   first-valid-wins becomes first-signer-wins after `T_BREAK`;
   (B) Class-M multisig exposure unmodelled; (C) blinded-U linkage
   privacy. Audit priority A → B → C. Executable detail in
   `FORMAL_AUDIT_V04.md`.

## 4. What to return

Findings ordered by severity, each with file/line references and a
reproduction (script or exact steps), plus a final verdict:

- `PASS` — claims reproduced, no falsifying counterexample found
- `PASS WITH CONDITIONS` — claims hold subject to listed conditions
- `FAIL` — at least one stated guarantee falsified in the toy model

Also state explicitly: what you ran, what you did **not** review,
and any environment limits. A narrow honest review beats a broad
vague endorsement. We will publish your verdict (conditions
included) and convert any falsifier into a permanent regression
test, as we have done for every prior review.

## 5. What we will not do with your review

- Quote it out of scope or strip its conditions
- Describe toy-model results as production security
- Describe review as certification (certification remains withheld)
- Edit sealed v0.1–v0.4 bundles silently (corrections land as new
  versions/errata, hashes preserved)

Responsible reporting: `governance/SECURITY.md`. Accountable roles:
`governance/MAINTAINERS.md`. Claim boundaries (including statements
that must not be made): `governance/RESEARCH_STATUS.md`.

— SharpEdge lab, 2026-12-14 (v0.4 release date). Steward approval:
Kurtis Van Dress.
