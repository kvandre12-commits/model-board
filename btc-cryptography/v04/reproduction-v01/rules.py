"""Consensus-rule predicates. Faithful transcription of doc §4.3 (v1).

Sunset height H_S. From H_S:
  E-legacy spends invalid except via precommitted claim path.
  U-legacy spends valid only if every output is class-P.
  P spends unaffected.
Pre/post H_S the toy keeps the legacy path simple (see known_findings).
"""
from chain import H, legacy_sign, ecdsa_d, pq_sign, commitment_leaf

H_S = 100
BURIAL = 3  # toy-scale stand-in for "100 blocks" illustration in the doc

def _pq_sig_ok(pq_vk, sk, msg, sig):
    return hmac_ok(sk, msg, sig)

def hmac_ok(sk, msg, sig):
    import hmac as _h, hashlib as _hl
    return _h.compare_digest(_h.new(sk, b"pq" + msg, _hl.sha256).digest(), sig)

def authorize(state, tx, utxo, witness):
    """witness dicts:
       legacy: {type:'legacy', sig}
       pq:     {type:'pq', vk, sk(toy), sig}
       claim:  {type:'claim', vk, sk(toy), sig, leaf, legacy_sig_commit,
                commit_tx_height, merkle_path}
    """
    msg = tx.txid.encode()
    cls = state.coin_class(utxo)
    post = state.height >= H_S

    if witness.get("type") == "claim":
        return _authorize_claim(state, tx, utxo, witness, msg)

    if cls == "P":
        if witness.get("type") != "pq": return False
        if H(b"pqcommit" + bytes.fromhex(witness["vk"])) != utxo.pq_commit: return False
        return _pq_sig_ok(witness["vk"], witness["sk"], msg, witness["sig"])

    # legacy-scheme spend (E / U)
    if witness.get("type") != "legacy": return False
    if utxo.pubkey is None: return False
    if not _legacy_ok(utxo.pubkey, msg, witness["sig"]): return False
    if post:
        if cls == "E": return False                      # sunset: E legacy dead
        if cls == "U" and not all(o.kind == "P" for o in tx.outputs): return False
    return True

def _legacy_ok(pubkey, msg, sig):
    import hmac as _h
    return _h.compare_digest(legacy_sign(ecdsa_d(pubkey), msg), sig)

def _authorize_claim(state, tx, utxo, w, msg):
    op = utxo.outpoint
    reg = state.commitments.get(op)
    if reg is None: return False
    leaf, legacy_sig_commit, commit_h = reg
    # 1. presented leaf matches the registered leaf
    if w.get("leaf") != leaf: return False
    # 2. inclusion proof: presented height MUST equal the registered height
    #    (BrokenMind finding: otherwise any 1-tx block's txid verifies anywhere)
    if w.get("commit_tx_height") != commit_h: return False
    hdr = state.header_at(commit_h)
    if hdr is None: return False
    if commit_h >= H_S - BURIAL: return False
    from chain import merkle_verify, H as _H
    cmt_txid = _H(b"commit" + w["leaf"]).hex()[:16]
    txleaf = bytes.fromhex(cmt_txid.ljust(64, "0")[:64])
    if not merkle_verify(txleaf, w["merkle_path"], hdr.root): return False
    # 3. PQ key bound in leaf: recompute leaf from (scheme, vk, THIS outpoint).
    #    This single check binds vk<->coin and kills cross-coin replay.
    expected = commitment_leaf(w.get("scheme_id", 1), bytes.fromhex(w["vk"]), utxo.outpoint)
    if expected != leaf: return False
    if not _pq_sig_ok(w["vk"], w["sk"], msg, w["sig"]): return False
    # 4. legacy sig over the leaf, under the COIN's key, matches stored one
    if utxo.pubkey is None: return False
    if not _legacy_ok(utxo.pubkey, leaf, legacy_sig_commit): return False
    if not _legacy_ok(utxo.pubkey, leaf, w["legacy_sig_commit"]): return False
    # 5. pays into class-P output committing to the same PQ key
    if not any(o.kind == "P" and o.pq_commit ==
               H(b"pqcommit" + bytes.fromhex(w["vk"])) for o in tx.outputs):
        return False
    return True
