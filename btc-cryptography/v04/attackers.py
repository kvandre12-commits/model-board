"""BrokenMind v0.2 routines. Returns Tx dicts/outpoints; tests build txs via
helpers in test_agility.py so canonical-state discipline is exercised."""
import random
from chain import UTXO, Tx, H
from crypto_toy import ecdsa_d, legacy_sign
from pq_toy import pq_keypair, pq_sign

def breaker_txid_hint(): return 'atk'

def wrong_pq_secret_spend(outpoint, amount, correct_vk, rng):
    """Ordinary P spend: correct vk, WRONG secret signs. Must be rejected."""
    wrong_sk, _ = pq_keypair(rng)
    out = UTXO('pending', 0, amount, 'P', pq_commit=H(b'pqcommit' + correct_vk), pq_vk=correct_vk.hex())
    tx = Tx([tuple(outpoint)], [out], [{'type': 'pq', 'vk': correct_vk.hex(), 'sig': b''}])
    tx.witnesses[0]['sig'] = pq_sign(wrong_sk, tx.txid.encode())
    return tx

def derived_key_theft(utxo_canon):
    """Post-break attacker derives d from CANONICAL pubkey and legacy-signs."""
    d = ecdsa_d(utxo_canon.pubkey)
    out = UTXO('pending', 0, utxo_canon.amount, 'P2PKH', pubkey=H(b'atkpub'))
    tx = Tx([utxo_canon.outpoint], [out], [{'type': 'legacy', 'sig': b''}])
    tx.witnesses[0]['sig'] = legacy_sign(d, tx.txid.encode())
    return tx
