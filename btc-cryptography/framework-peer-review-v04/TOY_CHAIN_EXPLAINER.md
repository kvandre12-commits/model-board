# The toy chain is laboratory equipment (explainer)

Short answer: the bundle contains a complete miniature chain — and
that is **intentional instrumentation**, not a cryptocurrency launch.

A post-quantum migration design cannot be evaluated in prose alone:
its guarantees (conservation, claim soundness, temporal boundaries,
reorg locality, attacker visibility) must be executable so they can
be *wrong in public, in reproducible ways*. The framework therefore
runs its experiments on a deterministic toy chain:

| Apparatus part | Role in the experiment | Toy caveat |
|---|---|---|
| Genesis UTXOs + `issued` tracking | Conservation baseline | Test amounts only |
| `mine_block()`, Merkle headers | Commitment inclusion/burial | Caller-mined; no PoW |
| UTXO spends, fees, `ΣUTXO+fees==issued` | Scarcity under attack | Single process; 64-bit IDs |
| `set_tip()` snapshot reorgs | Branch-local eligibility | Shared UTXO objects (**F1**) |
| `rules.py` heights 20/90/5/100 | Activation/cutoff/burial/sunset | Toy heights |
| `P` outputs + PQ stand-in | Migration target type | Schnorr-P-256, not PQ |
| Precommitment markers + claims | Recovery path | Class-M unmodelled (B) |
| `adversary.py` + `T_BREAK` | Secret-break attacker view | Test parameter only |

## What it is not

- Not a launched coin: no network, distribution, market, or wallet.
- Not a production upgrade: no BIP, no Core implementation, no
  endorsement; deployment questions belong to Bitcoin's process.
- Not production crypto: HMAC legacy stand-in + PBKDF2 break oracle;
  Schnorr-P-256 "PQ" stand-in.
- Not reviewed/certified: v0.4 independent review pending.

Framing authority: `POSITIONING.md`. Evidence rules: `METHODOLOGY.md`.
