"""v0.3 consensus-rule predicates with EXPLICIT temporal parameters (R9).

Timeline (heights are consensus parameters; toy scale):
  H_ACT        = 20    agile (P) outputs/spends become consensus-valid.
                        Before H_ACT, P outputs cannot be *created*.
  H_REG_CUTOFF = 90    last height at which a commitment may be MINED.
                        (Separation from sunset: mining cutoff is a
                        registration-policy boundary, not the sunset.)
  BURIAL       = 5     confirmations required before a mined commitment is
                        EFFECTIVE (claimable + legacy-freezing). A commitment
                        mined at h is effective from height h+BURIAL.
                        NOTE: with H_REG_CUTOFF=90 and BURIAL=5, effectiveness
                        begins by 95 < H_S. Registrations mined after cutoff
                        never occur, so every valid registration becomes
                        effective strictly before sunset. (v0.2 conflated
                        cutoff and burial into one '< H_S-BURIAL' check.)
  H_S          = 100   sunset: E-class legacy spends invalid; U-class
                        legacy spends must land in P outputs.
  T_BREAK      = adversary-only parameter (adversary.py). NEVER referenced
                        here. Consensus cannot know it; that is Theorem 3.

Boundary semantics (each tested independently in test_agility_v03.py):
  registration mined at h: valid iff h <= H_REG_CUTOFF (else skipped, no freeze)
  commitment effective iff current_height >= commit_h + BURIAL
  P outputs creatable iff current_height >= H_ACT
  E legacy spend valid iff current_height < H_S (and coin uncommitted-effective)
  Freeze (legacy path disabled) applies iff commitment EFFECTIVE, not merely mined.
  Claim valid iff commitment effective AND inclusion proof re-verifies
  against the canonical branch header at commit_h.
"""
from chain import H, legacy_sign, ecdsa_d, pq_verify, commitment_leaf

H_ACT = 20
H_REG_CUTOFF = 90
BURIAL = 5
H_S = 100

def commitment_effective(state, outpoint) -> bool:
    reg = state.commitments.get(outpoint)
    if reg is None: return False
    _leaf, _lsig, _pop, commit_h = reg
    return state.height >= commit_h + BURIAL

def _legacy_ok(pubkey, msg, sig):
    import hmac as _h
    return bool(pubkey) and isinstance(sig, bytes) and \
        _h.compare_digest(legacy_sign(ecdsa_d(pubkey), msg), sig)

def authorize(state, tx, canon_utxo, witness):
    msg = tx.txid.encode()
    cls = state.coin_class(canon_utxo)
    post_sunset = state.height >= H_S
    eff_precommitted = commitment_effective(state, canon_utxo.outpoint)

    if witness.get('type') == 'claim':
        return _authorize_claim(state, tx, canon_utxo, witness, msg)

    if cls == 'P':
        if state.height < H_ACT: return False
        if witness.get('type') != 'pq': return False
        vk_hex = witness.get('vk')
        if not isinstance(vk_hex, str): return False
        try: vk = bytes.fromhex(vk_hex)
        except ValueError: return False
        if H(b'pqcommit' + vk) != canon_utxo.pq_commit: return False
        return pq_verify(vk, msg, witness.get('sig', b''))

    if witness.get('type') != 'legacy': return False
    if canon_utxo.pubkey is None: return False
    if not _legacy_ok(canon_utxo.pubkey, msg, witness.get('sig', b'')): return False
    if eff_precommitted: return False          # freeze only once effective
    if post_sunset:
        if cls == 'E': return False
        if cls == 'U' and not all(o.kind == 'P' for o in tx.outputs): return False
    return True

def _authorize_claim(state, tx, canon_utxo, w, msg):
    op = canon_utxo.outpoint
    reg = state.commitments.get(op)
    if reg is None: return False
    leaf, legacy_sig_commit, pq_pop_sig, commit_h = reg
    # temporal: claimable only once effective (mined + BURIAL) — and the
    # P *output* it pays into must itself be creatable at this height.
    if state.height < commit_h + BURIAL: return False
    if state.height < H_ACT: return False
    if w.get('leaf') != leaf: return False
    if type(w.get('commit_tx_height')) is not int or w.get('commit_tx_height') != commit_h: return False
    hdr = state.header_at(commit_h)
    if hdr is None: return False
    from chain import merkle_verify
    cmt_txid = H(b'commit' + leaf).hex()[:16]
    txleaf = bytes.fromhex(cmt_txid.ljust(64, '0')[:64])
    if not merkle_verify(txleaf, w.get('merkle_path', []), hdr.root): return False
    vk_hex = w.get('vk')
    if not isinstance(vk_hex, str): return False
    try: vk = bytes.fromhex(vk_hex)
    except ValueError: return False
    sid = w.get('scheme_id', 1)
    if type(sid) is not int or not (0 <= sid <= 255): return False
    expected = commitment_leaf(sid, vk, op, commit_h)
    if expected != leaf: return False
    if not pq_verify(vk, msg, w.get('sig', b'')): return False
    if canon_utxo.pubkey is None: return False
    if not _legacy_ok(canon_utxo.pubkey, leaf, legacy_sig_commit): return False
    if not _legacy_ok(canon_utxo.pubkey, leaf, w.get('legacy_sig_commit', b'')): return False
    if len(tx.outputs) != 1: return False
    out = tx.outputs[0]
    if out.kind != 'P': return False
    if out.pq_commit != H(b'pqcommit' + vk): return False
    return True
