"""BrokenMind R2/R3/F1 falsification probes against BTC Cryptography
Agility v0.4 (bundle at outputs/btc-agility-review-v04/bundle/).

Stdlib only, deterministic seeds. Run from the bundle dir:
    cd bundle && python3 ../brokenmind_r2r3_attacks.py
Prints one `RESULT <name> <STATUS> <detail>` line per probe; exits 0.

GROUND-TRUTH DECLARATION (R2 divergence probes):
- Attacker *capability* ground truth = AttackerView (adversary.py, R10):
  knowledge is monotonic (no rollback/un-observe API), and per spec
  Theorem 6 a spend reveals its pubkey to the mempool/network BEFORE
  confirmation. A reorg cannot erase what an attacker has seen.
- Consensus *validity* ground truth = ChainState on the current canonical
  branch (chain.py set_tip/_snapshot, R12): exposed/commitments are
  branch-local snapshots.
Where the two diverge, each probe states which side was modelled as
ground truth for capability vs validity.

SIGNING DISCIPLINE:
- Owner signing uses crypto_toy.legacy_sign(ecdsa_d(pk), ...) — the toy
  conflation documented in crypto_toy.py (owner-with-own-key == break
  oracle on own pubkey). Labelled OWNER-SIM.
- Attacker signing uses ONLY AttackerView.legacy_sign_as / steal_tx /
  derive, which raise AttackImpossible unless the pubkey was earned via
  observe_genesis/observe_spend events.
- Probes that mutate stored UTXO objects directly are labelled
  DIRECT-MUTATION (in-process toy only; not a protocol capability).
"""
import pathlib, random, re, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
BUNDLE = HERE / "bundle"
if str(BUNDLE) not in sys.path:
    sys.path.insert(0, str(BUNDLE))

from chain import (UTXO, Tx, ChainState, H, pubkey_from_seed, pq_keypair,
                   pq_sign, commitment_leaf, commitment_tx_for_leaf, merkle_path)
from crypto_toy import ecdsa_d, legacy_sign
from rules import H_ACT, H_REG_CUTOFF, BURIAL, H_S, commitment_effective
from adversary import AttackerView, AttackImpossible

# ---------------------------------------------------------------- helpers
def advance(st, h):
    while st.height < h:
        st.mine_block([])

def owner_legacy_tx(u, outputs):
    """OWNER-SIM spend (toy conflation, see module docstring)."""
    tx = Tx([u.outpoint], list(outputs), [{'type': 'legacy', 'sig': b''}])
    tx.witnesses[0]['sig'] = legacy_sign(ecdsa_d(u.pubkey), tx.txid.encode())
    return tx

def owner_pq_tx(u, sk, vk):
    out = UTXO('pending', 0, u.amount, 'P', pq_commit=H(b'pqcommit' + vk), pq_vk=vk.hex())
    tx = Tx([u.outpoint], [out], [{'type': 'pq', 'vk': vk.hex(), 'sig': b''}])
    tx.witnesses[0]['sig'] = pq_sign(sk, tx.txid.encode())
    return tx

def register_owner(st, u, psk, pvk):
    pk = u.pubkey
    leaf = commitment_leaf(1, pvk, u.outpoint, st.height)
    sigc = legacy_sign(ecdsa_d(pk), leaf)
    marker = commitment_tx_for_leaf(leaf, u.outpoint, sigc, st.height, pvk, b'', 1)
    marker.witnesses[0]['pq_pop_sig'] = pq_sign(psk, marker.txid.encode())
    ch = st.height
    st.mine_block([marker])
    assert u.outpoint in st.commitments, 'registration helper failed to register'
    return leaf, sigc, ch

def claim_tx(st, u, psk, pvk, leaf, sigc, ch):
    blk = st.header_at(ch)
    txids = [t.txid for t in blk.txs] if blk else []
    want = H(b'commit' + leaf).hex()[:16]
    idx = txids.index(want) if want in txids else -1
    path = merkle_path(blk.leaves, idx) if idx >= 0 else []
    out = UTXO('pending', 0, u.amount, 'P', pq_commit=H(b'pqcommit' + pvk), pq_vk=pvk.hex())
    tx = Tx([u.outpoint], [out], [{'type': 'claim', 'vk': pvk.hex(), 'sig': b'',
             'leaf': leaf, 'legacy_sig_commit': sigc, 'pq_pop_sig': b'',
             'commit_tx_height': ch, 'merkle_path': path}])
    tx.witnesses[0]['sig'] = pq_sign(psk, tx.txid.encode())
    return tx

def attacker_steal_to_P(canon_u, view, avk):
    """Attacker legacy spend adapted to post-sunset U rule (all outputs P).
    Signed ONLY via view.legacy_sign_as (raises AttackImpossible if unearned)."""
    out = UTXO('pending', 0, canon_u.amount, 'P', pq_commit=H(b'pqcommit' + avk), pq_vk=avk.hex())
    tx = Tx([canon_u.outpoint], [out], [{'type': 'legacy', 'sig': b''}])
    tx.witnesses[0]['sig'] = view.legacy_sign_as(canon_u.pubkey, tx.txid.encode())
    return tx

def reuse_state(tag):
    """Two P2PKH coins U1,U2 sharing one pubkey (address reuse)."""
    pk = pubkey_from_seed(b'r2-reuse-' + tag)
    st = ChainState()
    u1 = UTXO(f'r2-{tag}-u1', 0, 100, 'P2PKH', pubkey=pk)
    u2 = UTXO(f'r2-{tag}-u2', 0, 100, 'P2PKH', pubkey=pk)
    st.add_genesis(u1); st.add_genesis(u2)
    return st, pk, st.utxos[u1.outpoint], st.utxos[u2.outpoint]

def emit(name, status, detail):
    print(f"RESULT {name} {status} {' '.join(str(detail).split())[:260]}", flush=True)

PROBES = []
def probe(fn):
    PROBES.append(fn); return fn

# ---------------------------------------------------------------- controls
@probe
def ctrl_honest_legacy_pre_sunset():
    st = ChainState(); pk = pubkey_from_seed(b'ctrl-legacy')
    u = UTXO('ctrl-l1', 0, 100, 'P2PK', pubkey=pk); st.add_genesis(u)
    ok = st.spend(owner_legacy_tx(st.utxos[u.outpoint],
               [UTXO('p', 0, 100, 'P2PKH', pubkey=pk)]))
    return ('OK-ACCEPTED' if ok else 'REFUTED',
            f'honest pre-sunset owner legacy spend accepted={ok}')

@probe
def ctrl_honest_pq_and_claim_e2e():
    rng = random.Random(0xC7A1)
    st = ChainState(); pk = pubkey_from_seed(b'ctrl-claim')
    u = UTXO('ctrl-c1', 0, 100, 'P2PK', pubkey=pk); st.add_genesis(u)
    cu = st.utxos[u.outpoint]
    psk, pvk = pq_keypair(rng)
    leaf, sigc, ch = register_owner(st, cu, psk, pvk)
    advance(st, max(ch + BURIAL, H_ACT))
    ctx = claim_tx(st, cu, psk, pvk, leaf, sigc, ch)
    ok_claim = st.spend(ctx)
    p = st.utxos.get((ctx.txid, 0))
    ok2 = st.spend(owner_pq_tx(p, psk, pvk)) if p is not None else False
    return ('OK-ACCEPTED' if (ok_claim and ok2) else 'REFUTED',
            f'honest claim at max(commit+BURIAL,H_ACT)={ok_claim}; second PQ spend={ok2}')

@probe
def ctrl_concealed_u_attackimpossible():
    st, pk, u1, u2 = reuse_state(b'ctrl')
    v = AttackerView(T_BREAK=5); v.observe_genesis(u1); v.observe_genesis(u2)
    v.maybe_break(10)
    try:
        v.steal_tx(u2); got = 'signed(!)'
    except AttackImpossible as e:
        got = f'AttackImpossible: {str(e)[:60]}'
    earned = pk in v.visible_pubkeys
    return ('BLOCKED' if not earned else 'REFUTED',
            f'concealed U post-break: pk visible={earned}; steal_tx -> {got}')

@probe
def ctrl_failed_spend_no_exposure():
    st, pk, u1, u2 = reuse_state(b'fail')
    cu1 = st.utxos[u1.outpoint]
    bad = Tx([cu1.outpoint], [UTXO('p', 0, 100, 'P2PKH', pubkey=pk)],
             [{'type': 'legacy', 'sig': b'x' * 32}])
    ok = st.spend(bad)
    return ('BLOCKED' if (not ok and pk not in st.exposed) else 'REFUTED',
            f'bad-sig spend accepted={ok}; pk in consensus exposed afterwards={pk in st.exposed}')

# ---------------------------------------------------------------- R2(i)
def _reveal_setup(tag, do_mine=True):
    st, pk, u1, u2 = reuse_state(tag)
    v = AttackerView(T_BREAK=10)
    v.observe_genesis(u1); v.observe_genesis(u2)
    spend_tx = owner_legacy_tx(st.utxos[u1.outpoint],
                   [UTXO('p', 0, 100, 'P2PKH', pubkey=pk)])
    v.observe_spend(spend_tx, [st.utxos[u1.outpoint]])  # broadcast observation
    if do_mine:
        st.mine_block([spend_tx])
    return st, pk, v

@probe
def r2i_reorg_forgets_reveal():
    st, pk, v = _reveal_setup(b'i1')
    _, _, _, u2b = reuse_state(b'i1')  # outpoint refs only
    op2 = u2b.outpoint
    was_e = st.coin_class(st.utxos[op2]) == 'E' and pk in st.exposed
    advance(st, 3)
    v.maybe_break(10)
    st.set_tip(0, [[] for _ in range(100)])  # reorg out the reveal block; replay to H_S
    cls = st.coin_class(st.utxos[op2])
    forgotten = pk not in st.exposed and cls == 'U'
    kept = pk in v.visible_pubkeys and v.can_derive(pk)
    return ('CONFIRMED-MECHANISM' if (was_e and forgotten and kept) else 'REFUTED',
            f'pre-reorg: pk in exposed & U2 class E={was_e}; post-reorg@H_S: pk in exposed={pk in st.exposed}, '
            f'class(U2)={cls}; AttackerView monotonic: visible={pk in v.visible_pubkeys}, can_derive={v.can_derive(pk)} '
            f'[ground truth: view=capability (R10/Thm6), exposed=branch validity (R12)]')

@probe
def r2i_post_sunset_steal_after_reorg():
    rng = random.Random(0x21)
    st, pk, v = _reveal_setup(b'i2')
    op2 = st.utxos[[k for k in st.utxos if k[0].endswith('u2')][0]].outpoint
    advance(st, 3); v.maybe_break(10)
    st.set_tip(0, [[] for _ in range(100)])
    _, avk = pq_keypair(rng)
    tx = attacker_steal_to_P(st.utxos[op2], v, avk)
    ok = st.spend(tx)
    return ('CONFIRMED-MECHANISM' if ok else 'REFUTED',
            f'post-reorg post-sunset attacker steal U2->P (view-signed only) accepted={ok}; '
            f'consensus class={st.coin_class(st.utxos[op2]) if op2 in st.utxos else "spent"}')

@probe
def r2i_control_canonical_reveal_freezes():
    rng = random.Random(0x22)
    st, pk, v = _reveal_setup(b'i3')  # reveal stays canonical (no reorg)
    op2 = [k for k in st.utxos if k[0].endswith('u2')][0]
    advance(st, H_S); v.maybe_break(H_S)
    _, avk = pq_keypair(rng)
    tx = attacker_steal_to_P(st.utxos[op2], v, avk)
    ok = st.spend(tx)
    return ('BLOCKED' if (not ok and st.coin_class(st.utxos[op2]) == 'E') else 'REFUTED',
            f'control (reveal canonical): class(U2)=E post-sunset, same view-signed steal accepted={ok} (E frozen, windfall denied)')

@probe
def r2i_mempool_reveal_never_mined():
    rng = random.Random(0x23)
    st, pk, v = _reveal_setup(b'i4', do_mine=False)  # observed broadcast, never mined
    op2 = [k for k in st.utxos if k[0].endswith('u2')][0]
    advance(st, H_S); v.maybe_break(H_S)
    cls_pre = st.coin_class(st.utxos[op2])
    exposed_pre = pk in st.exposed  # capture BEFORE the steal spend (spend itself exposes)
    _, avk = pq_keypair(rng)
    tx = attacker_steal_to_P(st.utxos[op2], v, avk)
    ok = st.spend(tx)
    return ('CONFIRMED-MECHANISM' if (ok and cls_pre == 'U' and not exposed_pre) else 'REFUTED',
            f'mempool-only reveal: pk in exposed pre-steal={exposed_pre}, class(U2) pre-steal={cls_pre}; '
            f'post-break post-sunset steal accepted={ok} [capability GT=view per Thm6 mempool reveal; no reorg needed]')

# ---------------------------------------------------------------- R2(ii)
def _claim_setup(tag):
    rng = random.Random(0x31)
    st, pk, u1, u2 = reuse_state(tag)
    cu1 = st.utxos[u1.outpoint]
    psk, pvk = pq_keypair(rng)
    leaf, sigc, ch = register_owner(st, cu1, psk, pvk)
    advance(st, max(ch + BURIAL, H_ACT))
    ctx = claim_tx(st, cu1, psk, pvk, leaf, sigc, ch)
    return st, pk, u1, u2, (psk, pvk, leaf, sigc, ch), ctx

@probe
def r2ii_claim_spend_exposes_sibling():
    st, pk, u1, u2, reg, ctx = _claim_setup(b'ii1')
    op2 = u2.outpoint
    cls_before = st.coin_class(st.utxos[op2])
    ok = st.spend(ctx)
    cls_after = st.coin_class(st.utxos[op2])
    w = ctx.witnesses[0]
    wire_has_pk = ('pubkey' in w) or (pk in [x for x in w.values() if isinstance(x, bytes)])
    v = AttackerView(T_BREAK=10**9)  # wire-honest view: NO observe_spend for a claim
    v.observe_genesis(u1); v.observe_genesis(u2); v.T_BREAK = 1; v.maybe_break(99)
    return ('CONFIRMED-MECHANISM' if (ok and cls_before == 'U' and cls_after == 'E'
            and pk in st.exposed and not wire_has_pk and not v.can_derive(pk)) else 'REFUTED',
            f'claim accepted={ok}; class(U2) {cls_before}->{cls_after}, pk in consensus exposed={pk in st.exposed}; '
            f'claim witness carries pubkey={wire_has_pk}; wire-honest AttackerView can_derive={v.can_derive(pk)} '
            f'[validity GT=consensus exposed; capability GT=view]')

@probe
def r2ii_post_sunset_sibling_owner_frozen():
    rng = random.Random(0x32)
    st, pk, u1, u2, reg, ctx = _claim_setup(b'ii2')
    assert st.spend(ctx)
    advance(st, H_S)
    _, ovk = pq_keypair(rng)
    cu2 = st.utxos[u2.outpoint]
    otx = owner_legacy_tx(cu2, [UTXO('p', 0, 100, 'P', pq_commit=H(b'pqcommit' + ovk), pq_vk=ovk.hex())])
    ok = st.spend(otx)
    return ('CONFIRMED-MECHANISM' if not ok else 'REFUTED',
            f'after sibling claim: post-sunset owner U2->P migration accepted={ok} (class now E => frozen)')

@probe
def r2ii_control_no_claim_owner_migrates():
    rng = random.Random(0x33)
    st, pk, u1, u2 = reuse_state(b'ii3')
    advance(st, H_S)
    _, ovk = pq_keypair(rng)
    cu2 = st.utxos[u2.outpoint]
    otx = owner_legacy_tx(cu2, [UTXO('p', 0, 100, 'P', pq_commit=H(b'pqcommit' + ovk), pq_vk=ovk.hex())])
    ok = st.spend(otx)
    return ('OK-ACCEPTED' if ok else 'REFUTED',
            f'control (no claim ever): post-sunset owner U2->P accepted={ok}')

@probe
def r2ii_observe_spend_on_claim_is_harness_misuse():
    st, pk, u1, u2, reg, ctx = _claim_setup(b'ii4')
    v = AttackerView(T_BREAK=1)
    v.observe_spend(ctx, [st.utxos[u1.outpoint]])  # naive call on a CLAIM tx
    v.maybe_break(99)
    return ('CONFIRMED-MECHANISM' if v.can_derive(pk) else 'REFUTED',
            f'AttackerView.observe_spend(claim_tx) grants pk: can_derive={v.can_derive(pk)} '
            f'(docstring says legacy spend; code checks no witness type) [HARNESS MISUSE, labelled]')

# ---------------------------------------------------------------- R2(iii)
@probe
def r2iii_registration_reveals_nothing():
    rng = random.Random(0x41)
    st, pk, u1, u2 = reuse_state(b'iii1')
    cu1 = st.utxos[u1.outpoint]
    psk, pvk = pq_keypair(rng)
    leaf, sigc, ch = register_owner(st, cu1, psk, pvk)
    v = AttackerView(T_BREAK=1); v.observe_genesis(cu1); v.observe_registration(cu1.outpoint, leaf)
    v.maybe_break(99)
    try:
        v.steal_tx(cu1); signed = True
    except AttackImpossible:
        signed = False
    clean = (pk not in st.exposed and st.coin_class(cu1) == 'U'
             and pk not in v.visible_pubkeys and not signed)
    return ('REFUTED' if clean else 'CONFIRMED-MECHANISM',
            f'registration divergence absent: pk in exposed={pk in st.exposed}, class={st.coin_class(cu1)}, '
            f'view visible={pk in v.visible_pubkeys}, post-break steal signed={signed}')

@probe
def r2iii_p2pk_p2tr_consistent():
    st = ChainState()
    pk1 = pubkey_from_seed(b'r2-p2pk'); pk2 = pubkey_from_seed(b'r2-p2tr')
    a = UTXO('r2-p2pk-1', 0, 100, 'P2PK', pubkey=pk1)
    b = UTXO('r2-p2tr-1', 0, 100, 'P2TR', pubkey=pk2)
    st.add_genesis(a); st.add_genesis(b)
    v = AttackerView(T_BREAK=1); v.observe_genesis(a); v.observe_genesis(b); v.maybe_break(1)
    cons = (st.coin_class(st.utxos[a.outpoint]) == 'E' and st.coin_class(st.utxos[b.outpoint]) == 'E'
            and pk1 not in st.exposed and pk2 not in st.exposed
            and v.can_derive(pk1) and v.can_derive(pk2))
    return ('REFUTED' if cons else 'CONFIRMED-MECHANISM',
            f'P2PK/P2TR hard-coded E matches view genesis visibility: exposed empty={not st.exposed}, '
            f'can_derive both={v.can_derive(pk1) and v.can_derive(pk2)} (no divergence)')

# ---------------------------------------------------------------- R3
def _r3_state(tag):
    rng = random.Random(0x51)
    st = ChainState(); pk = pubkey_from_seed(b'r3-' + tag)
    u = UTXO(f'r3-{tag}-e1', 0, 100, 'P2PK', pubkey=pk); st.add_genesis(u)
    cu = st.utxos[u.outpoint]
    psk, pvk = pq_keypair(rng)
    leaf, sigc, ch = register_owner(st, cu, psk, pvk)  # ch == 0
    return st, pk, cu, (psk, pvk, leaf, sigc, ch)

@probe
def r3_lockout_window_5_to_19():
    st, pk, cu, (psk, pvk, leaf, sigc, ch) = _r3_state(b'w1')
    assert ch == 0
    advance(st, ch + BURIAL)  # height 5: effective
    eff5 = commitment_effective(st, cu.outpoint)
    claim5 = st.spend(claim_tx(st, cu, psk, pvk, leaf, sigc, ch))
    leg5 = st.spend(owner_legacy_tx(cu, [UTXO('p', 0, 100, 'P2PKH', pubkey=pk)]))
    advance(st, H_ACT - 1)  # height 19
    claim19 = st.spend(claim_tx(st, cu, psk, pvk, leaf, sigc, ch))
    leg19 = st.spend(owner_legacy_tx(cu, [UTXO('p', 0, 100, 'P2PKH', pubkey=pk)]))
    neither = eff5 and not claim5 and not leg5 and not claim19 and not leg19
    return ('CONFIRMED-MECHANISM' if neither else 'REFUTED',
            f'commit_h={ch}; @5 effective={eff5} claim={claim5} legacy={leg5}; @19 claim={claim19} legacy={leg19} (neither path)')

@probe
def r3_pre_burial_legacy_open():
    st, pk, cu, (psk, pvk, leaf, sigc, ch) = _r3_state(b'w2')
    advance(st, ch + BURIAL - 1)  # height 4
    eff = commitment_effective(st, cu.outpoint)
    claim = st.spend(claim_tx(st, cu, psk, pvk, leaf, sigc, ch))
    leg = st.spend(owner_legacy_tx(cu, [UTXO('p', 0, 100, 'P2PKH', pubkey=pk)]))
    return ('OK-ACCEPTED' if (leg and not claim and not eff) else 'REFUTED',
            f'@commit+BURIAL-1={ch+BURIAL-1}: effective={eff}, claim={claim}, legacy={leg} (exit ramp open pre-burial)')

@probe
def r3_at_activation_claim_opens_legacy_frozen():
    # twin A: claim at H_ACT
    st, pk, cu, (psk, pvk, leaf, sigc, ch) = _r3_state(b'w3a')
    advance(st, H_ACT)
    claim = st.spend(claim_tx(st, cu, psk, pvk, leaf, sigc, ch))
    # twin B: legacy at H_ACT
    st2, pk2, cu2, reg2 = _r3_state(b'w3b')
    advance(st2, H_ACT)
    leg = st2.spend(owner_legacy_tx(cu2, [UTXO('p', 0, 100, 'P2PKH', pubkey=pk2)]))
    return ('OK-ACCEPTED' if (claim and not leg) else 'REFUTED',
            f'@H_ACT={H_ACT}: claim={claim}, legacy (twin)={leg}')

@probe
def r3_genesis_p_unspendable_pre_act():
    rng = random.Random(0x52)
    st = ChainState(); sk, vk = pq_keypair(rng)
    u = UTXO('r3-p1', 0, 100, 'P', pq_commit=H(b'pqcommit' + vk), pq_vk=vk.hex())
    st.add_genesis(u); cu = st.utxos[u.outpoint]
    advance(st, H_ACT - 1)
    early = st.spend(owner_pq_tx(cu, sk, vk))
    advance(st, H_ACT)
    late = st.spend(owner_pq_tx(cu, sk, vk))
    return ('BLOCKED' if (not early and late) else 'REFUTED',
            f'genesis P coin: PQ spend @H_ACT-1={early}, @H_ACT={late}')

@probe
def r3_legacy_to_p_pre_act_blocked():
    rng = random.Random(0x53)
    _, ovk = pq_keypair(rng)
    def build(tag):
        st = ChainState(); pk = pubkey_from_seed(b'r3lp-' + tag)
        u = UTXO(f'r3lp-{tag}', 0, 100, 'P2PK', pubkey=pk); st.add_genesis(u)
        return st, pk, st.utxos[u.outpoint]
    st, pk, cu = build(b'a'); advance(st, H_ACT - 1)
    to_p = st.spend(owner_legacy_tx(cu, [UTXO('p', 0, 100, 'P', pq_commit=H(b'pqcommit' + ovk), pq_vk=ovk.hex())]))
    st2, pk2, cu2 = build(b'b'); advance(st2, H_ACT - 1)
    to_leg = st2.spend(owner_legacy_tx(cu2, [UTXO('p', 0, 100, 'P2PKH', pubkey=pk2)]))
    st3, pk3, cu3 = build(b'c'); advance(st3, H_ACT)
    to_p20 = st3.spend(owner_legacy_tx(cu3, [UTXO('p', 0, 100, 'P', pq_commit=H(b'pqcommit' + ovk), pq_vk=ovk.hex())]))
    ok = (not to_p) and to_leg and to_p20
    return ('BLOCKED' if ok else 'REFUTED',
            f'@H_ACT-1 legacy->P={to_p}, legacy->legacy={to_leg}; @H_ACT legacy->P={to_p20} (P creation gated, legacy path preserved)')

@probe
def r3_no_lockout_if_commit_ge_15():
    rng = random.Random(0x54)
    st = ChainState(); pk = pubkey_from_seed(b'r3-late')
    u = UTXO('r3-late1', 0, 100, 'P2PK', pubkey=pk); st.add_genesis(u)
    cu = st.utxos[u.outpoint]
    advance(st, 15)
    psk, pvk = pq_keypair(rng)
    leaf, sigc, ch = register_owner(st, cu, psk, pvk)  # ch=15, effective at 20=H_ACT
    advance(st, H_ACT - 1)
    claim19 = st.spend(claim_tx(st, cu, psk, pvk, leaf, sigc, ch))
    eff19 = commitment_effective(st, cu.outpoint)
    advance(st, H_ACT)
    claim20 = st.spend(claim_tx(st, cu, psk, pvk, leaf, sigc, ch))
    # twin: legacy still open at 19 for commit_h=15
    st2 = ChainState(); st2.add_genesis(UTXO('r3-late1', 0, 100, 'P2PK', pubkey=pk))
    cu2 = st2.utxos[('r3-late1', 0)]; advance(st2, 15)
    register_owner(st2, cu2, psk, pvk); advance(st2, H_ACT - 1)
    leg19 = st2.spend(owner_legacy_tx(cu2, [UTXO('p', 0, 100, 'P2PKH', pubkey=pk)]))
    ok = (not claim19) and (not eff19) and claim20 and leg19
    return ('OK-ACCEPTED' if ok else 'REFUTED',
            f'commit_h=15: @19 effective={eff19} claim={claim19} legacy(twin)={leg19}; @20 claim={claim20} (no neither-path height)')

# ---------------------------------------------------------------- F1
@probe
def f1_snapshot_aliasing_identity():
    st, pk, u1, u2 = reuse_state(b'f1a')
    snap = st._snapshot()
    identical = snap[0][u1.outpoint] is st.utxos[u1.outpoint]
    orig = st.utxos[u1.outpoint].amount
    snap[0][u1.outpoint].amount = orig + 7  # mutation via snapshot handle [DIRECT-MUTATION probe]
    leaked = st.utxos[u1.outpoint].amount == orig + 7
    return ('CONFIRMED-MECHANISM' if (identical and leaked) else 'REFUTED',
            f'snap.utxo is live.utxo={identical}; amount mutated via snapshot handle visible live={leaked} [DIRECT-MUTATION]')

@probe
def f1_protocol_only_no_leak():
    rng = random.Random(0x61)
    st = ChainState(); pk = pubkey_from_seed(b'f1-proto')
    u = UTXO('f1-p1', 0, 100, 'P2PK', pubkey=pk); st.add_genesis(u)
    stored = st.utxos[u.outpoint]
    before = (stored.amount, stored.kind, stored.pubkey)
    snap = st._snapshot()
    psk, pvk = pq_keypair(rng)
    leaf, sigc, ch = register_owner(st, stored, psk, pvk)
    advance(st, max(ch + BURIAL, H_ACT))
    st.spend(claim_tx(st, stored, psk, pvk, leaf, sigc, ch))  # protocol claim
    advance(st, 30)
    st.set_tip(0, [[], []])  # protocol reorg rollback
    after = (stored.amount, stored.kind, stored.pubkey)
    snap_after = (snap[0][u.outpoint].amount, snap[0][u.outpoint].kind, snap[0][u.outpoint].pubkey)
    inv = sum(x.amount for x in st.utxos.values()) + st.burned_fees == st.issued
    clean = (before == after == snap_after and inv)
    return ('REFUTED' if clean else 'CONFIRMED-MECHANISM',
            f'protocol-only workflow (register/claim/mine/reorg): stored fields unchanged={before == after}, '
            f'snapshot handle fields unchanged={before == snap_after}, invariants hold={inv} (no in-place leak)')

@probe
def f1_clone_on_store_caller_mutation():
    st = ChainState(); pk = pubkey_from_seed(b'f1-clone')
    caller = UTXO('f1-c1', 0, 100, 'P2PKH', pubkey=pk); st.add_genesis(caller)
    caller.amount = 999  # caller-held object only [DIRECT-MUTATION of caller copy]
    stored_amt = st.utxos[caller.outpoint].amount
    return ('REFUTED' if stored_amt == 100 else 'CONFIRMED-MECHANISM',
            f'caller genesis object mutated after add_genesis: stored amount={stored_amt} (clone-on-store holds) [DIRECT-MUTATION caller copy]')

@probe
def f1_no_stored_mutation_sites():
    pat = re.compile(r'\.(amount|kind|pubkey|pq_commit|pq_vk)\s*=(?!=)')  # exclude == comparisons
    hits = []
    for fname in ('chain.py', 'rules.py'):
        for i, ln in enumerate((BUNDLE / fname).read_text().splitlines(), 1):
            s = ln.strip()
            if s.startswith('#'):
                continue
            if pat.search(ln):
                hits.append(f'{fname}:{i}:{s[:60]}')
    # expected: only UTXO.__init__ assignments (chain.py:50-51)
    other = [h for h in hits if ':50:' not in h and ':51:' not in h]
    return ('REFUTED' if not other else 'CONFIRMED-MECHANISM',
            f'in-place field-assignment sites in chain.py/rules.py: {hits} (none outside UTXO.__init__ => no protocol path mutates stored UTXOs)')

@probe
def f1_direct_mutation_breaks_rollback():
    st, pk, u1, u2 = reuse_state(b'f1b')
    live = st.utxos[u1.outpoint]
    live.amount = 10 ** 6  # DIRECT-MUTATION of canonical stored handle [in-process toy only]
    tripped = False
    try:
        st.mine_block([])
    except AssertionError:
        tripped = True
    after_mine = st.utxos[u1.outpoint].amount
    rollback_tripped = False
    try:
        st.set_tip(0, [[]])
    except AssertionError:
        rollback_tripped = True
    after_reorg = st.utxos[u1.outpoint].amount
    return ('CONFIRMED-MECHANISM' if (tripped and after_mine == 10 ** 6 and after_reorg == 10 ** 6) else 'REFUTED',
            f'DIRECT-MUTATION stored amount=10^6: next mine_block trips conservation assert={tripped}, amount persists={after_mine}; '
            f'set_tip rollback trips assert={rollback_tripped}, amount after rollback={after_reorg} (rollback does NOT restore)')

# ---------------------------------------------------------------- suites
def _suite(script, want):
    p = subprocess.run([sys.executable, script], cwd=str(BUNDLE),
                       capture_output=True, text=True, timeout=300)
    m = re.search(r'(\d+) passed, (\d+) failed', p.stdout + p.stderr)
    if p.returncode == 0 and m and (int(m.group(1)), int(m.group(2))) == want:
        return ('OK-ACCEPTED', f'{script}: {m.group(1)} passed, {m.group(2)} failed, exit 0 (independently re-run by this script)')
    return ('REFUTED', f'{script}: expected {want}, got rc={p.returncode} counts={m.group(0) if m else "unparsed"}')

@probe
def ctrl_suite_v03():
    return _suite('test_agility_v03.py', (33, 0))

@probe
def ctrl_suite_v04():
    return _suite('test_agility_v04.py', (7, 0))

if __name__ == '__main__':
    for fn in PROBES:
        try:
            status, detail = fn()
        except Exception as e:
            status, detail = 'EXCEPTION', f'{type(e).__name__}: {e}'
        emit(fn.__name__, status, detail)
    sys.exit(0)
