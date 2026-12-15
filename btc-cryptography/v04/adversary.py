"""Attacker-visible information model (R10).

Canonical chain state (ChainState) knows everything consensus knows —
including pubkeys needed for validation. The ATTACKER does not. This module
maintains a separate AttackerView:

- At height 0 the attacker sees only public chain data: outpoints, amounts,
  kinds, hash commitments. For P2PKH/P2WSH-style coins the pubkey is NOT
  visible (only its hash image is stored canonically; the view never reads
  ChainState.utxos' pubkey fields).
- Pubkeys become attacker-visible ONLY on explicit events:
    * P2PK / P2TR outputs: pubkey is in the output itself -> visible at genesis.
    * a legacy spend: the spend reveals the pubkey (state.exposed + tx inputs).
    * a registration marker reveals nothing about the PQ secret, and the
      legacy sig over the leaf reveals no legacy pubkey for U coins (the leaf
      binds the outpoint, not the key) — modelled explicitly below.
- The simulated break: at T_BREAK the attacker may derive d=f(pubkey) for
  every pubkey in its VISIBLE set. Concealed pubkeys (never revealed) yield
  nothing — there is no public key to break. This is the executable form of
  the E/U class distinction.
- Attacker signing helpers refuse to sign with anything not in the view
  (raise AttackImpossible) — tests must earn capability through events.

Consensus code must never import this module. Tests import it to build
attacker transactions honestly.
"""
import hashlib
from chain import H
from crypto_toy import ecdsa_d, legacy_sign  # adversary capability lives here (v0.4)

class AttackImpossible(Exception):
    pass

class AttackerView:
    def __init__(self, T_BREAK):
        self.T_BREAK = T_BREAK
        self.visible_pubkeys = set()   # pubkeys the attacker has actually seen
        self.derived = {}              # pubkey -> derived d (only post-break)
        self.broken = False

    # ----- event-driven observation (tests call these explicitly) -----
    def observe_genesis(self, utxo):
        """What genesis public data reveals: P2PK/P2TR expose pubkeys;
        P2PKH/P expose only hashes."""
        if utxo.kind in ('P2PK', 'P2TR') and utxo.pubkey:
            self.visible_pubkeys.add(utxo.pubkey)
        # P2PKH: only HASH160-equivalent commitment is public; pubkey stays hidden
        # P: pq_commit only; vk hidden until spend

    def observe_spend(self, tx, canonical_inputs):
        """A published legacy spend reveals its input pubkeys."""
        for u in canonical_inputs:
            if u.pubkey:
                self.visible_pubkeys.add(u.pubkey)

    def observe_registration(self, target_outpoint, leaf):
        """Registration reveals the leaf (public) but no key material.
        For a U-class coin the legacy pubkey REMAINS concealed — the leaf
        does not contain it."""
        self.seen_leaves = getattr(self, 'seen_leaves', set())
        self.seen_leaves.add((target_outpoint, leaf))

    # ----- break -----
    def maybe_break(self, height):
        if height >= self.T_BREAK:
            self.broken = True
            for pk in list(self.visible_pubkeys):
                self.derived[pk] = ecdsa_d(pk)

    def can_derive(self, pubkey) -> bool:
        return self.broken and pubkey in self.visible_pubkeys

    def derive(self, pubkey):
        if not self.can_derive(pubkey):
            raise AttackImpossible(f'pubkey not attacker-visible/broken: {pubkey.hex()[:12] if pubkey else None}')
        if pubkey not in self.derived:  # revealed after break: derive lazily (BMv3)
            self.derived[pubkey] = ecdsa_d(pubkey)
        return self.derived[pubkey]

    def legacy_sign_as(self, pubkey, msg: bytes) -> bytes:
        return legacy_sign(self.derive(pubkey), msg)

    def steal_tx(self, canon_utxo, dest_pubkey=b'\xaa' * 32):
        """Build a legacy spend of canon_utxo using ONLY view-derived keys.
        Raises AttackImpossible if the pubkey was never revealed."""
        from chain import UTXO, Tx
        sig = None
        out = UTXO('pending', 0, canon_utxo.amount, 'P2PKH', pubkey=dest_pubkey)
        tx = Tx([canon_utxo.outpoint], [out], [{'type': 'legacy', 'sig': b''}])
        sig = self.legacy_sign_as(canon_utxo.pubkey, tx.txid.encode())
        tx.witnesses[0]['sig'] = sig
        return tx
