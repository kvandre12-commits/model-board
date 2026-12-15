"""Toy legacy-signature primitives — v0.4 separation (audit finding #4).

Moved out of chain.py/rules.py so the consensus modules never define or
import the simulated break oracle directly:

- `ecdsa_d(pubkey)` remains the PBKDF2 break FUNCTION. It is the adversary
  capability in this toy model. Consensus-facing code in this codebase
  calls ONLY `legacy_verify`; the derivation function is for the attacker
  view (adversary.py) and for test helpers that simulate an owner signing
  (an owner signing with their own key == calling ecdsa_d on their own
  pubkey in this symmetric stand-in — a known toy-model conflation,
  documented in RESEARCH_STATUS; it does not grant the attacker anything
  the AttackerView does not first reveal to them).
- `legacy_sign(priv, msg)` / `legacy_verify(pubkey, msg, sig)` are the
  HMAC stand-ins, unchanged from v0.3 semantics.

No behavior change vs v0.3: this is a module-boundary refactor enforced
by tests (test_agility_v04.py asserts chain.py/rules.py contain no
PBKDF2/break derivation definition).
"""
import hashlib, hmac

def ecdsa_d(pubkey: bytes) -> bytes:
    """Simulated break oracle: private := f(pubkey). ADVERSARY CAPABILITY.
    Consensus code must not call this except via legacy_verify below."""
    return hashlib.pbkdf2_hmac('sha256', b'break' + pubkey, b'salt', 2000, dklen=32)

def legacy_sign(priv: bytes, msg: bytes) -> bytes:
    return hmac.new(priv, b'sig' + msg, hashlib.sha256).digest()

def legacy_verify(pubkey: bytes, msg: bytes, sig: bytes) -> bool:
    return bool(pubkey) and isinstance(sig, bytes) and \
        hmac.compare_digest(legacy_sign(ecdsa_d(pubkey), msg), sig)
