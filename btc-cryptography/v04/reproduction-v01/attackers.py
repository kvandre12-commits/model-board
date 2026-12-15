"""BrokenMind: adversary routines. Each returns a Tx or None.
Cost model is explicit: the break is a function call with a price tag
(PBKDF2 iterations) so 'solve time' is a parameter, not a vibe."""
import random
from chain import UTXO, Tx, H, ecdsa_d, legacy_sign, pq_sign, commitment_leaf
from rules import H_S

def breaker(utxo, txid_hint="atk"):
    """Post-break attacker: derives d from the exposed pubkey, signs anything."""
    if utxo.pubkey is None: return None
    d = ecdsa_d(utxo.pubkey)
    out = UTXO("pending", 0, utxo.amount, "P2PKH", pubkey=utxo.pubkey)
    tx = Tx([utxo], [out], [{"type": "legacy", "sig": b""}])
    tx.witnesses[0]["sig"] = legacy_sign(d, tx.txid.encode())
    # spend to attacker's own P2PKH (pubkey known to attacker)
    out.pubkey = H(b"atkpub" + txid_hint.encode())
    tx.outputs[0] = out
    tx = Tx([utxo], [out], tx.witnesses)
    tx.witnesses[0]["sig"] = legacy_sign(d, tx.txid.encode())
    return tx

def backdating_attacker(state, utxo, fake_height):
    """Forge a commitment leaf claiming pre-sunset inclusion that never happened.
    Needs: control of a PQ key + a legacy sig over the leaf (attacker has both
    post-break). What stops this is the Merkle/header check in rules.py."""
    reg = state.commitments.get(utxo.outpoint)
    if reg is None: return None
    leaf, _, _ = reg
    # attacker presents leaf with a bogus path
    from chain import merkle_path
    hdr = state.header_at(fake_height)
    if hdr is None: return None
    path = merkle_path(hdr.leaves, 0)
    return {"type": "claim", "leaf": leaf, "merkle_path": path,
            "commit_tx_height": fake_height}

def double_claim(utxo, pq_sk, matching_vk_hex):
    out = UTXO("pending", 0, utxo.amount, "P",
               pq_commit=H(b"pqcommit" + bytes.fromhex(matching_vk_hex)),
               pq_vk=matching_vk_hex)
    return Tx([utxo], [out], [{"type": "pq", "vk": matching_vk_hex,
                                "sk": pq_sk, "sig": b"DEAD"}])

def cross_coin_replay(state, donor_utxo, victim_utxo):
    """Take the PQ commitment registered for donor coin, try to claim victim."""
    reg = state.commitments.get(donor_utxo.outpoint)
    if reg is None: return None
    leaf, _, _ = reg
    return leaf  # leaf binds outpoint; verifier must reject for victim
