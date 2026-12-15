# v0.4 corrections record — audit-driven refactor

**Trigger:** external audit of the pasted v0.3 source (2026-12-14) raised
four checks. Disposition:

1. **`pqvk` vs `pqcommit` domain (CLEARED, no bug).** Leaf binding uses
   `H(b'pqvk'+vk)` inside the leaf; class-P output commitment uses
   `H(b'pqcommit'+vk)` at both the P-spend check (`rules.py`) and the claim
   output check (`_authorize_claim`). Proven executable: claimed coin is
   pqcommit-committed and PQ-spends successfully afterward; a pqvk-committed
   P output is unspendable (negative control). Now permanent tests
   `[AUDIT-1]`.
2. **Claim temporal/output checklist (present).** Effectiveness
   (`height >= commit_h+BURIAL`) + activation (`height >= H_ACT`) required;
   exactly one P output to the pqcommit destination. Permanent test
   `[AUDIT-2]`.
3. **Merkle leaf format (identical).** Claim reconstruction
   `bytes.fromhex(H(b'commit'+leaf)[:16].ljust(64,'0')[:64])` equals
   `Block` leaf construction; presented height must equal registered height.
   Permanent test `[AUDIT-3]`.
4. **U-class post-sunset P-only line (present).** Verbatim test `[AUDIT-4]`.
5. **`ecdsa_d` break oracle in `chain.py` (CONFIRMED finding → fixed).**
   The simulated-break derivation lived in the ledger module and was
   imported by `rules.py`. v0.4 moves `ecdsa_d`/`legacy_sign`/
   `legacy_verify` into `crypto_toy.py`; `chain.py` and `rules.py` import
   only `legacy_verify`. `T_BREAK` remains exclusively in `adversary.py`.
   Permanent tests `[V04-sep]` (source scans: no PBKDF2/def/use in
   consensus modules).

## Independent verification (BrokenMind v0.4 pass): PASS

- Import graph clean: no `ecdsa_d`/`legacy_sign` attributes on chain/rules,
  all from-imports fail, module dicts clean, AST scan clean.
- Semantics intact: wrong-secret, claim-split, missing-witness, duplicate,
  pre-H_ACT creation, scheme-256, post-sunset theft, concealed-U — all blocked.
- Domain probes correct; suites independently re-run 33/33 + 7/7.

**Residuals (recorded, not hidden):** in-process Python introspection
(`legacy_verify.__globals__`, `sys.modules`) can still reach the oracle —
but it is a public PBKDF2 formula recomputable via hashlib with no import,
granting zero added capability; the separation claim is structural.
Historical auxiliaries (`test_agility.py`, BM v0.2/v0.3 scripts) now fail
loudly on `from chain import ecdsa_d` — fail-closed breakage of stale
scripts, preserved as history, outside maintained suites.

No behavior change vs v0.3 consensus semantics. v0.1–v0.3 sealed bundles
untouched. Independent v0.3/v0.4 review by ChatGPT remains pending;
production certification withheld.
