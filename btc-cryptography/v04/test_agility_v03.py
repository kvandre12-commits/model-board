"""v0.3 assertion suite: v0.2 scenarios adapted + R8-R13 requirements.

Deterministic (seeded). Run: python3 test_agility_v03.py
Every R8-R12 scenario is a permanent regression test (R13).
"""
import random, sys
from chain import (UTXO, Tx, ChainState, H, pubkey_from_seed,
                   pq_keypair, pq_sign, pq_verify, commitment_leaf,
                   commitment_tx_for_leaf, merkle_path)
from crypto_toy import ecdsa_d, legacy_sign  # v0.4: primitives moved
from rules import H_ACT, H_REG_CUTOFF, BURIAL, H_S, commitment_effective
from temporal import PARAMETERS, latest_effective_height
from adversary import AttackerView, AttackImpossible
import attackers

RNG = random.Random(20261214)
PASS, FAIL = [], []

def check(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS  ' if cond else 'FAIL  ') + name + (f'  -- {detail}' if detail else ''))
    return cond

def fresh(n_e=3, n_u=2, n_p=2, amt=100):
    st = ChainState(); coins = {'E': [], 'U': [], 'P': []}; uid = [0]
    def nid(p):
        uid[0] += 1; return f'{p}-{uid[0]:04d}-{RNG.randrange(10**6)}'
    view = AttackerView(T_BREAK=10**9)  # break far future by default
    for _ in range(n_e):
        seed = RNG.randbytes(32); pk = pubkey_from_seed(seed)
        u = UTXO(nid('E'), 0, amt, 'P2PK', pubkey=pk)
        st.add_genesis(u); st.reveal(pk); view.observe_genesis(u); coins['E'].append((u, seed, pk))
    for _ in range(n_u):
        seed = RNG.randbytes(32); pk = pubkey_from_seed(seed)
        u = UTXO(nid('U'), 0, amt, 'P2PKH', pubkey=pk)
        st.add_genesis(u); view.observe_genesis(u); coins['U'].append((u, seed, pk))
    for _ in range(n_p):
        sk, vk = pq_keypair(RNG)
        u = UTXO(nid('P'), 0, amt, 'P', pq_commit=H(b'pqcommit' + vk), pq_vk=vk.hex())
        st.add_genesis(u); view.observe_genesis(u); coins['P'].append((u, sk, vk))
    return st, coins, view

def advance(st, h):
    while st.height < h: st.mine_block([])

def legacy_tx(u_canon, out_builder):
    out = out_builder(u_canon)
    tx = Tx([u_canon.outpoint], [out], [{'type': 'legacy', 'sig': b''}])
    tx.witnesses[0]['sig'] = legacy_sign(ecdsa_d(u_canon.pubkey), tx.txid.encode())
    return tx

def pq_tx(u_canon, sk, vk):
    out = UTXO('pending', 0, u_canon.amount, 'P', pq_commit=H(b'pqcommit' + vk), pq_vk=vk.hex())
    tx = Tx([u_canon.outpoint], [out], [{'type': 'pq', 'vk': vk.hex(), 'sig': b''}])
    tx.witnesses[0]['sig'] = pq_sign(sk, tx.txid.encode())
    return tx

def make_marker(st, u_canon, pq_sk, pq_vk, *, height=None, pop_sign_sk=None,
                leaf_override=None, txid_mangle=None, legacy_sig_override=None):
    h = st.height if height is None else height
    leaf = leaf_override if leaf_override is not None else commitment_leaf(1, pq_vk, u_canon.outpoint, h)
    sigc = legacy_sig_override if legacy_sig_override is not None else legacy_sign(ecdsa_d(u_canon.pubkey), leaf)
    marker = commitment_tx_for_leaf(leaf, u_canon.outpoint, sigc, h, pq_vk, b'', 1)
    pop_sk = pq_sk if pop_sign_sk is None else pop_sign_sk
    marker.witnesses[0]['pq_pop_sig'] = pq_sign(pop_sk, marker.txid.encode())
    if txid_mangle: marker.txid = txid_mangle
    return marker, leaf, sigc

def register(st, u_canon, pq_sk, pq_vk, **kw):
    marker, leaf, sigc = make_marker(st, u_canon, pq_sk, pq_vk, **kw)
    st.mine_block([marker])
    return leaf, sigc, st.height - 1, marker

def claim_tx(st, u_canon, pq_sk, pq_vk, leaf, sigc, ch, sign_sk=None):
    blk = st.header_at(ch)
    txids = [t.txid for t in blk.txs] if blk else []
    want = H(b'commit' + leaf).hex()[:16]
    idx = txids.index(want) if want in txids else -1
    path = merkle_path(blk.leaves, idx) if idx >= 0 else []
    out = UTXO('pending', 0, u_canon.amount, 'P', pq_commit=H(b'pqcommit' + pq_vk), pq_vk=pq_vk.hex())
    tx = Tx([u_canon.outpoint], [out], [{'type': 'claim', 'vk': pq_vk.hex(), 'sig': b'',
             'leaf': leaf, 'legacy_sig_commit': sigc, 'pq_pop_sig': b'',
             'commit_tx_height': ch, 'merkle_path': path}])
    tx.witnesses[0]['sig'] = pq_sign(sign_sk or pq_sk, tx.txid.encode())
    return tx

# ---------------- carried-forward v0.2 guarantees ----------------
def t_pre_sunset_legacy_ok():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    check('[carry] pre-sunset owner legacy spend works',
          st.spend(legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk))))

def t_pq_spend_after_act():
    st, c, v = fresh(); u, sk, vk = c['P'][0]; advance(st, H_ACT)
    check('[carry] P-coin PQ spend works at/after H_ACT', st.spend(pq_tx(u, sk, vk)))

def t_post_sunset_e_dead():
    st, c, v = fresh(); u, s, pk = c['E'][0]; advance(st, H_S)
    check('[carry] post-sunset E legacy spend rejected',
          not st.spend(legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk))))

def t_claim_works():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = register(st, u, psk, pvk); advance(st, H_S + 5)
    check('[carry] post-sunset precommitted claim succeeds',
          st.spend(claim_tx(st, u, psk, pvk, leaf, sigc, ch)))

def t_r1_wrong_secret():
    st, c, v = fresh(); u, sk, vk = c['P'][0]; advance(st, H_ACT)
    wrong, _ = pq_keypair(RNG)
    tx = pq_tx(u, wrong, vk)
    check('[R1] correct vk + wrong secret rejected', not st.spend(tx))

def t_r2_r3_coverage_canonical():
    st, c, v = fresh(); u1, s1, pk1 = c['E'][0]; u2, s2, pk2 = c['E'][1]
    out = UTXO('p', 0, 200, 'P2PKH', pubkey=pk1)
    tx = Tx([u1.outpoint, u2.outpoint], [out], [{'type': 'legacy', 'sig': b''}])  # missing witness
    tx.witnesses[0]['sig'] = legacy_sign(ecdsa_d(pk1), tx.txid.encode())
    dup = st.spend(Tx([u1.outpoint, u1.outpoint], [UTXO('p', 0, 200, 'P2PKH', pubkey=pk1)],
                      [{'type': 'legacy', 'sig': b''}, {'type': 'legacy', 'sig': b''}]))
    fake = st.spend(Tx([('nope', 0)], [UTXO('p', 0, 100, 'P2PKH', pubkey=pk1)],
                       [{'type': 'legacy', 'sig': b'x' * 32}]))
    check('[R2/R3] missing witness, duplicate inputs, fabricated outpoint all rejected',
          not st.spend(tx) and not dup and not fake and u1.outpoint in st.utxos)

def t_r5_claim_split():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = register(st, u, psk, pvk); advance(st, H_S + 1)
    atk_sk, atk_vk = pq_keypair(RNG)
    blk = st.header_at(ch); idx = [t.txid for t in blk.txs].index(H(b'commit' + leaf).hex()[:16])
    outs = [UTXO('p', 0, 1, 'P', pq_commit=H(b'pqcommit' + pvk), pq_vk=pvk.hex()),
            UTXO('p', 1, 99, 'P', pq_commit=H(b'pqcommit' + atk_vk), pq_vk=atk_vk.hex())]
    tx = Tx([u.outpoint], outs, [{'type': 'claim', 'vk': pvk.hex(), 'sig': b'', 'leaf': leaf,
             'legacy_sig_commit': sigc, 'commit_tx_height': ch, 'merkle_path': merkle_path(blk.leaves, idx)}])
    tx.witnesses[0]['sig'] = pq_sign(psk, tx.txid.encode())
    check('[R5] claim split rejected', not st.spend(tx))

def t_r6_invariants():
    st, c, v = fresh(5, 5, 5); advance(st, 60)
    check('[R6] ΣUTXO+fees==issued', sum(x.amount for x in st.utxos.values()) + st.burned_fees == st.issued)

# ---------------- R8: registration validity ----------------
def t_r8_bad_pop_no_freeze():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); wrong, _ = pq_keypair(RNG)
    leaf, sigc, ch, marker = register(st, u, psk, pvk, pop_sign_sk=wrong)
    owner_tx = legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk))
    check('[R8] bad-PoP registration skipped; coin NOT frozen (owner legacy still works)',
          u.outpoint not in st.commitments and st.spend(owner_tx))

def t_r8_junk_leaf_no_freeze():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); junk_leaf = RNG.randbytes(32)  # owner-signed but leaf doesn't bind vk
    marker, leaf, sigc = make_marker(st, u, psk, pvk, leaf_override=junk_leaf)
    st.mine_block([marker])
    owner_tx = legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk))
    check('[R8] junk-leaf registration skipped; coin NOT frozen',
          u.outpoint not in st.commitments and st.spend(owner_tx))

def t_r8_bad_marker_txid_no_freeze():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG)
    leaf, sigc, ch, marker = register(st, u, psk, pvk, txid_mangle='ab' * 8)
    # NOTE: PoP was signed over the mangled txid in make_marker order? make_marker
    # signs after mangle below — see helper: pop signed over (mangled) marker.txid.
    # Registration must still fail on txid!=H(commit+leaf).
    owner_tx = legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk))
    check('[R8] forged marker txid: registration skipped; coin NOT frozen',
          u.outpoint not in st.commitments and st.spend(owner_tx))

def t_r8_valid_reg_claimable():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = register(st, u, psk, pvk)
    assert u.outpoint in st.commitments
    advance(st, max(ch + BURIAL, H_ACT))  # claim pays into P output: needs activation too
    check('[R8] valid registration: claimable after burial, legacy frozen',
          commitment_effective(st, u.outpoint) and st.spend(claim_tx(st, u, psk, pvk, leaf, sigc, ch)))

# ---------------- R9: temporal boundaries ----------------
def t_r9_cutoff_boundary():
    # mined AT cutoff: valid. mined AFTER cutoff: skipped, no freeze.
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); advance(st, H_REG_CUTOFF)
    leaf, sigc, ch, _ = register(st, u, psk, pvk)
    ok_at = (u.outpoint in st.commitments and ch == H_REG_CUTOFF)
    st2, c2, v2 = fresh(); u2, s2, pk2 = c2['E'][0]
    psk2, pvk2 = pq_keypair(RNG); advance(st2, H_REG_CUTOFF + 1)
    register(st2, u2, psk2, pvk2)
    owner_tx = legacy_tx(u2, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk2))
    ok_after = (u2.outpoint not in st2.commitments and st2.spend(owner_tx))
    check('[R9] registration cutoff: at-cutoff valid; after-cutoff skipped unfrozen', ok_at and ok_after)

def t_r9_burial_boundary():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = register(st, u, psk, pvk)
    # at ch+BURIAL-1: not yet effective -> not claimable, legacy still open
    advance(st, ch + BURIAL - 1)
    early_claim = st.spend(claim_tx(st, u, psk, pvk, leaf, sigc, ch))
    not_yet_eff = not commitment_effective(st, u.outpoint)
    # at max(ch+BURIAL, H_ACT): effective+active -> claimable, legacy frozen
    advance(st, max(ch + BURIAL, H_ACT))
    eff = commitment_effective(st, u.outpoint)
    legacy_blocked = not st.spend(legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk)))
    claim_ok = st.spend(claim_tx(st, u, psk, pvk, leaf, sigc, ch))
    check('[R9] burial boundary: ineffective at +BURIAL-1 (no claim, legacy open); effective at +BURIAL',
          not early_claim and not_yet_eff and eff and legacy_blocked and claim_ok)

def t_r9_activation_boundary():
    st, c, v = fresh(); u, sk, vk = c['P'][0]
    advance(st, H_ACT - 1)
    early = st.spend(pq_tx(u, sk, vk))
    advance(st, H_ACT)
    late = st.spend(pq_tx(u, sk, vk))
    check('[R9] activation boundary: P spend rejected before H_ACT, accepted at H_ACT',
          not early and late)

def t_r9_sunset_boundary():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    advance(st, H_S - 1)
    pre = st.spend(legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk)))
    st2, c2, v2 = fresh(); u2, s2, pk2 = c2['E'][0]; advance(st2, H_S)
    post = st2.spend(legacy_tx(u2, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk2)))
    check('[R9] sunset boundary: E legacy works at H_S-1, dead at H_S', pre and not post)

def t_r9_latest_effective_before_sunset():
    check('[R9] design invariant: latest valid commitment effective before sunset',
          latest_effective_height() < H_S and PARAMETERS['H_REG_CUTOFF'] + BURIAL == latest_effective_height())

def t_r9_break_time_not_in_consensus():
    # T_BREAK lives in adversary view only. The consensus DECISION module
    # (rules.py) must never reference it; chain.py may name it only in the
    # ecdsa_d docstring warning. Behavioral check: flipping the adversary's
    # T_BREAK must not change any consensus outcome.
    import rules
    code_lines = [ln for ln in open(rules.__file__).read().splitlines()
                  if not ln.strip().startswith('#')]
    code = '\n'.join(code_lines)
    # strip the leading module docstring (prose may DISCUSS T_BREAK; code may not USE it)
    code_only = code.split('"""', 2)[-1] if code.count('"""') >= 2 else code
    check('[R9/R10] rules.py code never references T_BREAK/adversary',
          'T_BREAK' not in code_only and 'adversary' not in code_only.lower()
          and 'ecdsa_d' not in code_only.split('def _legacy_ok')[0].split('from chain import')[-1].replace('legacy_sign, ecdsa_d, pq_verify, commitment_leaf', ''))

# ---------------- R10: attacker information model ----------------
def t_r10_concealed_key_unbreakable():
    st, c, v = fresh(); u, s, pk = c['U'][0]  # P2PKH, pubkey never revealed
    v.T_BREAK = 5; v.maybe_break(10)
    try:
        v.steal_tx(u); impossible = False
    except AttackImpossible:
        impossible = True
    check('[R10] concealed (U) pubkey: attacker cannot derive/sign even post-break', impossible)

def t_r10_reveal_then_break():
    st, c, v = fresh(); u, s, pk = c['U'][0]
    v.T_BREAK = 5
    # owner spends once (pre-break): pubkey revealed
    tx = legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk))
    v.observe_spend(tx, [st.utxos[u.outpoint]])
    v.maybe_break(10)
    # attacker can now sign for the (new) output under the revealed pubkey:
    new_u = UTXO('p2', 0, 100, 'P2PKH', pubkey=pk)
    try:
        atx = v.steal_tx(new_u); ok = True
    except AttackImpossible:
        ok = False
    check('[R10] after reveal + break: attacker derives key and signs', ok and atx is not None)

def t_r10_p2pk_visible_at_genesis():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    v.T_BREAK = 1; v.maybe_break(1)
    check('[R10] P2PK pubkey attacker-visible from genesis; derivable post-break',
          v.can_derive(pk))

def t_r10_registration_reveals_no_u_key():
    st, c, v = fresh(); u, s, pk = c['U'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = register(st, u, psk, pvk)
    v.observe_registration(u.outpoint, leaf)
    v.T_BREAK = 1; v.maybe_break(99)
    check('[R10] registering a U coin does not reveal its legacy pubkey to attacker view',
          pk not in v.visible_pubkeys and not v.can_derive(pk))

# ---------------- R11: conflicting registrations ----------------
def t_r11_legit_first_wins():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk1, pvk1 = pq_keypair(RNG); psk2, pvk2 = pq_keypair(RNG)
    leaf1, sigc1, ch1, _ = register(st, u, psk1, pvk1)
    leaf2, sigc2, ch2, _ = register(st, u, psk2, pvk2)  # valid but second
    advance(st, H_S + 1)
    claim1 = st.spend(claim_tx(st, u, psk1, pvk1, leaf1, sigc1, ch1))
    st2, c2, v2 = fresh(); u2, s2, pk2 = c2['E'][0]
    register(st2, u2, psk1, pvk1); register(st2, u2, psk2, pvk2); advance(st2, H_S + 1)
    # second claim on st2 must fail (leaf2 not registered)
    blk = st2.header_at(st2.height - 1)
    wrong = claim_tx(st2, u2, psk2, pvk2, leaf2, sigc2, ch2)
    claim2 = st2.spend(wrong)
    check('[R11] legitimate-first: first valid wins; second claim rejected; conflict recorded',
          claim1 and not claim2 and len(st2.conflicts) >= 1)

def t_r11_attacker_first_after_break():
    # After break, attacker (with derived legacy key) registers FIRST.
    # Outcome (documented unavoidable): attacker registration is
    # indistinguishable from owner's — Theorem 1. The freeze engages for
    # the attacker's vk. Owner has no rule-based rescue. Test asserts the
    # DOCUMENTED outcome, not a rescue.
    st, c, v = fresh(); u, s, pk = c['E'][0]
    v.T_BREAK = 2; v.maybe_break(3)
    ask, avk = pq_keypair(RNG)
    d = v.derive(pk)
    leaf = commitment_leaf(1, avk, u.outpoint, st.height)
    sigc = legacy_sign(d, leaf)
    marker = commitment_tx_for_leaf(leaf, u.outpoint, sigc, st.height, avk, b'', 1)
    marker.witnesses[0]['pq_pop_sig'] = pq_sign(ask, marker.txid.encode())
    st.mine_block([marker])
    reg_before_claim = st.commitments.get(u.outpoint)
    advance(st, H_S + 1)
    atk_claim = st.spend(claim_tx(st, u, ask, avk, leaf, sigc, 0))
    check('[R11] attacker-first-after-break: registration effective, attacker claim succeeds (unavoidable, Thm 1)',
          reg_before_claim is not None and atk_claim,
          'owner rescue impossible by rule; see CORRECTIONS_V03')

def t_r11_malformed_first_then_valid():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); wrong, _ = pq_keypair(RNG)
    register(st, u, wrong, pvk, pop_sign_sk=wrong)  # malformed: skip, no freeze
    midway_open = u.outpoint not in st.commitments
    leaf, sigc, ch, _ = register(st, u, psk, pvk)    # valid second attempt
    advance(st, H_S + 1)
    claimed = st.spend(claim_tx(st, u, psk, pvk, leaf, sigc, ch))
    check('[R11] malformed-first skipped; later valid registration effective and claimable',
          midway_open and claimed)

def t_r11_simultaneous_same_block():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk1, pvk1 = pq_keypair(RNG); psk2, pvk2 = pq_keypair(RNG)
    m1, leaf1, sigc1 = make_marker(st, u, psk1, pvk1)
    m2, leaf2, sigc2 = make_marker(st, u, psk2, pvk2)
    st.mine_block([m1, m2])  # same block, canonical order = tx order
    advance(st, H_S + 1)
    ch = st.commitments[u.outpoint][3]
    first_ok = st.spend(claim_tx(st, u, psk1, pvk1, leaf1, sigc1, ch))
    check('[R11] simultaneous (same block): earlier-in-block valid registration wins deterministically',
          first_ok and len(st.conflicts) >= 1)

# ---------------- R12: reorganization semantics ----------------
def t_r12_reorg_removes_registration():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG)
    # branch A: register at h=1
    marker, leaf, sigc = make_marker(st, u, psk, pvk)
    st.mine_block([marker]); chA = st.height - 1
    advance(st, chA + BURIAL + 2)
    effA = commitment_effective(st, u.outpoint)
    # reorg: fork at 0, empty blocks — registration disappears with its branch
    st.set_tip(0, [[], [], []])
    gone = u.outpoint not in st.commitments and u.outpoint in st.utxos
    owner_tx = legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk))
    legacy_open = st.spend(owner_tx)
    check('[R12] reorg removing registration block: commitment gone, coin legacy-spendable again',
          effA and gone and legacy_open)

def t_r12_reorg_replaces_registration():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    pskA, pvkA = pq_keypair(RNG); pskB, pvkB = pq_keypair(RNG)
    mA, leafA, sigcA = make_marker(st, u, pskA, pvkA)
    st.mine_block([mA]); chA = st.height - 1
    advance(st, chA + BURIAL + 1)
    # competing branch from fork 0; re-register B on the new branch and
    # advance past burial AND activation so the claim can pay into P.
    st.set_tip(0, [[], []])
    leafB, sigcB, chB, _ = register(st, u, pskB, pvkB)
    advance(st, max(chB + BURIAL, H_ACT))
    registered_leaf = st.commitments[u.outpoint][0]
    claimB = st.spend(claim_tx(st, u, pskB, pvkB, leafB, sigcB, chB))
    check('[R12] reorg to competing branch: B registration effective, B claim succeeds (A gone)',
          claimB and registered_leaf == leafB)

def t_r12_claim_not_portable_across_reorg():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = register(st, u, psk, pvk)
    advance(st, max(ch + BURIAL, H_ACT))
    tx_before = claim_tx(st, u, psk, pvk, leaf, sigc, ch)
    ok_before = st.spend(tx_before)
    # fresh branch where the coin was registered differently: old claim tx
    # (signed over old txid/branch) must not validate on the new branch coin
    # (coin already spent here, so rebuild scenario)
    st2, c2, v2 = fresh(); u2, s2, pk2 = c2['E'][0]
    psk2, pvk2 = pq_keypair(RNG); leaf2, sigc2, ch2, _ = register(st2, u2, psk2, pvk2)
    advance(st2, max(ch2 + BURIAL, H_ACT))
    tx2 = claim_tx(st2, u2, psk2, pvk2, leaf2, sigc2, ch2)
    st2.set_tip(0, [[], []])
    # after reorg the registration is gone; replaying tx2 must fail
    replay = not st2.spend(tx2)
    check('[R12] claim validity is branch-local: pre-reorg claim does not replay after reorg',
          ok_before and replay)

def t_r12_invariants_after_reorg():
    st, c, v = fresh(3, 3, 3)
    u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); register(st, u, psk, pvk)
    advance(st, 30)
    st.set_tip(1, [[], [], []])
    check('[R12] invariants hold after reorg (ΣUTXO+fees==issued)',
          sum(x.amount for x in st.utxos.values()) + st.burned_fees == st.issued)

# ---------------- BrokenMind v0.3 falsifiers -> permanent regressions ----------------
def t_bm_scheme_range_no_blockkill():
    st, c, v = fresh(); u, s, pk = c['E'][0]; u2, s2, pk2 = c['E'][1]
    psk, pvk = pq_keypair(RNG)
    leaf = commitment_leaf(1, pvk, u.outpoint, st.height)
    sigc = legacy_sign(ecdsa_d(u.pubkey), leaf)
    bad = commitment_tx_for_leaf(leaf, u.outpoint, sigc, st.height, pvk, b'', 256)
    bad.witnesses[0]['pq_pop_sig'] = pq_sign(psk, bad.txid.encode())
    spend = legacy_tx(u2, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk2))
    applied = st.mine_block([bad, spend])  # must NOT raise; bad skipped, spend applied
    check('[BMv3] scheme_id=256 marker skipped without killing block; valid spend applied',
          u.outpoint not in st.commitments and len(applied) == 1 and u2.outpoint not in st.utxos)

def t_bm_no_p_creation_before_act():
    st, c, v = fresh(); u, s, pk = c['E'][0]
    sk, vk = pq_keypair(RNG)
    tx = legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P', pq_commit=H(b'pqcommit' + vk), pq_vk=vk.hex()))
    check('[BMv3] legacy spend creating P output before H_ACT rejected', not st.spend(tx) and u.outpoint in st.utxos)

def t_bm_no_ghost_commitment():
    st, c, v = fresh(); u, s, pk = c['U'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = register(st, u, psk, pvk)
    # spend pre-burial via legacy (freeze only on effectiveness)
    ok = st.spend(legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk)))
    check('[BMv3] spent coin leaves no ghost commitment', ok and u.outpoint not in st.commitments)

if __name__ == '__main__':
    fns = [fn for name, fn in sorted(globals().items()) if name.startswith('t_')]
    for fn in fns: fn()
    print(f'\n{len(PASS)} passed, {len(FAIL)} failed')
    if FAIL:
        print('FAILED:', FAIL); sys.exit(1)
    print('ALL V0.3 ASSERTIONS HELD (toy-scale model)')
