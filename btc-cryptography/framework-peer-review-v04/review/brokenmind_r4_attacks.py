"""BrokenMind R4 — falsify: "history-monotonic exposure may introduce
consensus divergence between nodes with different observation histories."

Two-node (+ fresh-node C) harness over the SEALED v0.4 toy primitives.
Sealed sources under bundle/ are NEVER modified; policies are operationalized
in this harness by wrapping/swapping the exposure set used for coin_class
and by re-implementing authorize() with a policy-selected classifier.
Run from ~/outputs/btc-agility-review-v04:
    python3 brokenmind_r4_attacks.py
Deterministic (fixed seeds); prints RESULT lines; exit 0 iff harness
controls pass (canonical-equality + honest flows + divergence/soundness
observations recorded as expected-pass, so exit code gates HARNESS health,
not the hypothesis verdict).

POLICIES
  CUR        sealed behaviour: validity uses ChainState.exposed (branch-local,
             snapshot/rolled back by set_tip; chain.py:135,140,174,249).
  HIST-OBS   node-local append-only observed_exposure (own observations of
             blocks/mempool legacy reveals incl. orphans); validity classifies
             with that local set. Never rolled back, never shared implicitly.
  HIST-CANON exposure = union of reveals over ancestors of CURRENT canonical
             tip only (recomputed from canonical blocks each evaluation;
             deterministic; can revert on reorg). For legacy witnesses only
             (wire-true reveals); claim/pq spends reveal no legacy pubkey.
  SEP        validity uses canonical exposure (as CUR); observed_exposure is
             advisory-only; adversarial_knowledge lives only in AttackerView.
  HIST-SYNCLOG [EXTRA ASSUMPTION: observation log is consensus data transferred
             on sync] like HIST-OBS but C also receives A's log on sync.
             Pre-sync vs post-sync decisions reported separately.

SIGNING: attacker via AttackerView only; owner via documented toy
conflation legacy_sign(ecdsa_d(pk),...) (crypto_toy.py:5-9). No direct
stored-UTXO mutation anywhere in this harness.
"""
import copy, hashlib, pathlib, random, sys

HERE = pathlib.Path(__file__).resolve().parent
BUNDLE = HERE / "bundle"
sys.path.insert(0, str(BUNDLE))

from chain import UTXO, Tx, ChainState, H, pubkey_from_seed, pq_keypair, pq_sign, Block
from crypto_toy import ecdsa_d, legacy_sign
from rules import H_ACT, BURIAL, H_S, commitment_effective, authorize as sealed_authorize
from adversary import AttackerView, AttackImpossible

FAILURES = []
def ctrl_ok(name, cond, detail):
    status = 'OK' if cond else 'FAIL'
    if not cond:
        FAILURES.append(name)
    print(f"RESULT ctrl_{name} {status} {' '.join(str(detail).split())[:240]}", flush=True)
    return cond

def emit(policy, scenario, node, cls, member, accepted, canon_eq, extra=''):
    print(f"RESULT {policy} {scenario} {node} class={cls} member={member} "
          f"accepted={accepted} canon_eq={canon_eq} {' '.join(str(extra).split())[:160]}", flush=True)

# ---------------------------------------------------------------- primitives
class Node:
    """One node: own ChainState (canonical) + policy overlays."""
    def __init__(self, name, genesis):
        self.name = name
        self.st = ChainState()
        for u in genesis:
            self.st.add_genesis(u.clone())
        self.observed = set()          # HIST-OBS/SYNCLOG local overlay
        self.seen_block_txs = []       # harness bookkeeping (not consensus)

    def canonical_fingerprint(self):
        st = self.st
        hdr = tuple(h.hash for h in st.headers)
        utx = tuple(sorted((op[0], op[1], u.amount, u.kind,
                            (u.pubkey or b'').hex()[:16],
                            (u.pq_commit or b'').hex()[:16])
                           for op, u in st.utxos.items()))
        cmt = tuple(sorted((op[0], op[1], v[3]) for op, v in st.commitments.items()))
        return (st.height, hdr, utx, cmt, st.issued, st.burned_fees)

    def observe_block_reveals(self, txs):
        """Wire-true observation: legacy spends reveal input pubkeys."""
        for tx in txs:
            for op, w in zip(tx.inputs, tx.witnesses):
                if w.get('type') == 'legacy':
                    u = self.st.utxos.get(op)
                    if u is None:
                        # orphan-branch input: resolve against genesis clones held by harness layer
                        u = GENESIS_BY_OP.get(op)
                    if u is not None and u.pubkey:
                        self.observed.add(u.pubkey)

    def observe_mempool(self, tx, canon_inputs):
        if tx.witnesses and tx.witnesses[0].get('type') == 'legacy':
            for u in canon_inputs:
                if u.pubkey:
                    self.observed.add(u.pubkey)

    def hist_canon_exposure(self):
        """Union of wire-true legacy reveals over canonical ancestors only."""
        out = set()
        for blk in self.st.headers:
            for tx in blk.txs:
                for op, w in zip(tx.inputs, tx.witnesses):
                    if w.get('type') == 'legacy':
                        u = GENESIS_BY_OP.get(op)
                        # also resolve outputs created earlier on this branch
                        if u is None:
                            u = self._find_output(op)
                        if u is not None and u.pubkey:
                            out.add(u.pubkey)
        return out

    def _find_output(self, op):
        for blk in self.st.headers:
            for tx in blk.txs:
                if tx.txid == op[0] and 0 <= op[1] < len(tx.outputs):
                    return tx.outputs[op[1]]
        return None

def policy_class(node, policy, canon_u):
    if canon_u.kind == 'P':
        return 'P', '-'
    if canon_u.kind in ('P2PK', 'P2TR'):
        return 'E', 'hardcoded'
    if canon_u.kind != 'P2PKH':
        return 'U', '-'
    if policy == 'CUR':
        s = node.st.exposed
    elif policy in ('HIST-OBS', 'HIST-SYNCLOG'):
        s = node.observed
    elif policy == 'HIST-CANON':
        s = node.hist_canon_exposure()
    elif policy == 'SEP':
        s = node.st.exposed
    else:
        raise ValueError(policy)
    m = canon_u.pubkey in s
    return ('E' if m else 'U'), ('in' if m else 'out')

def policy_authorize(node, policy, tx, canon_u, witness):
    """Legacy-path authorize with policy-selected class; all other sealed
    checks (sig, freeze, sunset-accept-P) reproduced verbatim from
    rules.py:67-74. Claim path delegates to sealed logic via CUR state."""
    if witness.get('type') == 'claim':
        return sealed_authorize(node.st, tx, canon_u, witness)
    cls, _ = policy_class(node, policy, canon_u)
    if cls == 'P':
        return sealed_authorize(node.st, tx, canon_u, witness)
    if witness.get('type') != 'legacy':
        return False
    if canon_u.pubkey is None:
        return False
    from crypto_toy import legacy_verify
    if not legacy_verify(canon_u.pubkey, tx.txid.encode(), witness.get('sig', b'')):
        return False
    if commitment_effective(node.st, canon_u.outpoint):
        return False
    if node.st.height >= H_S:
        if cls == 'E':
            return False
        if cls == 'U' and not all(o.kind == 'P' for o in tx.outputs):
            return False
    return True

def policy_eval(node, policy, tx):
    """Dry-run validity (no mutation): structural + authorize per policy.
    Uses a deep-copied state for sealed checks so evaluation is pure."""
    st = node.st
    if not st._structural_ok(tx):
        return False
    if any(op not in st.utxos for op in tx.inputs):
        return False
    # fee sanity mirrors spend()
    if sum(st.utxos[op].amount for op in tx.inputs) < sum(o.amount for o in tx.outputs):
        return False
    return all(policy_authorize(node, policy, tx, st.utxos[op], w)
               for op, w in zip(tx.inputs, tx.witnesses))

def advance(node, h):
    while node.st.height < h:
        node.st.mine_block([])

GENESIS_BY_OP = {}

def make_genesis(tag):
    pk = pubkey_from_seed(b'r4-' + tag)
    u1 = UTXO(f'r4-{tag}-u1', 0, 100, 'P2PKH', pubkey=pk)   # reveal-spend coin
    u2 = UTXO(f'r4-{tag}-u2', 0, 100, 'P2PKH', pubkey=pk)   # sibling (reuse)
    u3 = UTXO(f'r4-{tag}-u3', 0, 50, 'P2PKH', pubkey=pubkey_from_seed(b'r4-ctl-' + tag))
    GENESIS_BY_OP.clear()
    for u in (u1, u2, u3):
        GENESIS_BY_OP[u.outpoint] = u.clone()
    return pk, [u1, u2, u3]

def owner_legacy_tx(canon_u, outputs):
    tx = Tx([canon_u.outpoint], list(outputs), [{'type': 'legacy', 'sig': b''}])
    tx.witnesses[0]['sig'] = legacy_sign(ecdsa_d(canon_u.pubkey), tx.txid.encode())
    return tx

def build_steal_tx(canon_u2, view, avk, pk):
    """Identical bytes at every node: legacy spend of U2 into P, signed
    ONLY via AttackerView (raises AttackImpossible if unearned)."""
    out = UTXO('pending', 0, canon_u2.amount, 'P', pq_commit=H(b'pqcommit' + avk), pq_vk=avk.hex())
    tx = Tx([canon_u2.outpoint], [out], [{'type': 'legacy', 'sig': b''}])
    tx.witnesses[0]['sig'] = view.legacy_sign_as(pk, tx.txid.encode())
    return tx

def fresh_node_C(genesis, canon_blocks_txs):
    """Sync canonical chain only: replay canonical blocks onto genesis."""
    c = Node('C', genesis)
    for txs in canon_blocks_txs:
        c.st.mine_block([copy.deepcopy(t) for t in txs])
    return c

def canon_eq(nodes):
    fps = [n.canonical_fingerprint() for n in nodes]
    return all(f == fps[0] for f in fps) if fps else True

def run_eval_matrix(policy, scenario, nodes, steal_tx, pk, op2, view):
    eq = canon_eq(nodes)
    knows = view.can_derive(pk)
    decisions = {}
    for n in nodes:
        cu2 = n.st.utxos.get(op2)
        cls, member = policy_class(n, policy, cu2) if cu2 else ('gone', 'gone')
        acc = policy_eval(n, policy, steal_tx) if cu2 else False
        decisions[n.name] = acc
        emit(policy, scenario, n.name, cls, member, acc, eq,
             f'adversary_knows_pk={knows} observed={pk in n.observed} canon_exposed={pk in n.st.exposed} histcanon={pk in n.hist_canon_exposure()}')
    return decisions, eq

# ---------------------------------------------------------------- scenarios
def scenario_A(tag):
    """Orphaned-branch reveal seen only by A; both converge canonically
    (reveal spent coin U1 on side branch, then reorg to empty branch)."""
    rng = random.Random(0xA1)
    pk, genesis = make_genesis(tag.encode())
    A, B = Node('A', genesis), Node('B', genesis)
    op1, op2 = genesis[0].outpoint, genesis[1].outpoint
    view = AttackerView(T_BREAK=10)
    view.observe_genesis(genesis[0]); view.observe_genesis(genesis[1])
    # side branch on A only: owner spends U1 (wire reveal), block mined
    reveal_tx = owner_legacy_tx(GENESIS_BY_OP[op1], [UTXO('p', 0, 100, 'P2PKH', pubkey=pk)])
    A.st.mine_block([reveal_tx])
    A.observe_block_reveals([reveal_tx])
    view.observe_spend(reveal_tx, [GENESIS_BY_OP[op1]])
    advance(A, 3)
    # convergence: both reorg/replay to SAME canonical empty chain to H_S
    empty100 = [[] for _ in range(H_S)]
    A.st.set_tip(0, empty100)
    B.st.set_tip(0, [copy.deepcopy(x) for x in empty100])
    C = fresh_node_C(genesis, empty100)
    advance(B, H_S); advance(C, H_S)  # heights: replay already at H_S; no-op guards
    view.maybe_break(H_S)
    _, avk = pq_keypair(rng)
    steal = build_steal_tx(A.st.utxos[op2], view, avk, pk)
    return A, B, C, steal, pk, op2, view, empty100, genesis

def scenario_B(tag):
    """Mempool-only reveal seen only by A; never mined anywhere."""
    rng = random.Random(0xB2)
    pk, genesis = make_genesis(tag.encode())
    A, B = Node('A', genesis), Node('B', genesis)
    op1, op2 = genesis[0].outpoint, genesis[1].outpoint
    view = AttackerView(T_BREAK=10)
    view.observe_genesis(genesis[0]); view.observe_genesis(genesis[1])
    reveal_tx = owner_legacy_tx(GENESIS_BY_OP[op1], [UTXO('p', 0, 100, 'P2PKH', pubkey=pk)])
    A.observe_mempool(reveal_tx, [GENESIS_BY_OP[op1]])   # broadcast observed by A only
    view.observe_spend(reveal_tx, [GENESIS_BY_OP[op1]])  # Thm6: network broadcast
    # canonical chain: empty to H_S at both (reveal never mined)
    empty100 = [[] for _ in range(H_S)]
    A.st.set_tip(0, empty100)
    B.st.set_tip(0, [copy.deepcopy(x) for x in empty100])
    C = fresh_node_C(genesis, empty100)
    view.maybe_break(H_S)
    _, avk = pq_keypair(rng)
    steal = build_steal_tx(A.st.utxos[op2], view, avk, pk)
    return A, B, C, steal, pk, op2, view, empty100, genesis

def scenario_Dcontrol(tag, reveal_canonical):
    rng = random.Random(0xD4)
    pk, genesis = make_genesis(tag.encode())
    A, B = Node('A', genesis), Node('B', genesis)
    op1, op2 = genesis[0].outpoint, genesis[1].outpoint
    view = AttackerView(T_BREAK=10)
    view.observe_genesis(genesis[0]); view.observe_genesis(genesis[1])
    blocks = [[] for _ in range(H_S)]
    if reveal_canonical:
        reveal_tx = owner_legacy_tx(GENESIS_BY_OP[op1], [UTXO('p', 0, 100, 'P2PKH', pubkey=pk)])
        blocks[0] = [reveal_tx]
        for n in (A, B):
            n.st.mine_block([copy.deepcopy(reveal_tx)])
            n.observe_block_reveals([reveal_tx])
        view.observe_spend(reveal_tx, [GENESIS_BY_OP[op1]])
        for n in (A, B):
            advance(n, H_S)
        C = fresh_node_C(genesis, blocks)
    else:
        A.st.set_tip(0, blocks); B.st.set_tip(0, [copy.deepcopy(x) for x in blocks])
        C = fresh_node_C(genesis, blocks)
    view.maybe_break(H_S)
    _, avk = pq_keypair(rng)
    # attacker may be unable (no-reveal control): build if possible else owner-form probe
    try:
        steal = build_steal_tx(A.st.utxos[op2], view, avk, pk)
        signed_by = 'attacker-view'
    except AttackImpossible:
        steal = owner_legacy_tx(A.st.utxos[op2],
                    [UTXO('pending', 0, 100, 'P', pq_commit=H(b'pqcommit' + avk), pq_vk=avk.hex())])
        signed_by = 'owner-form(no attacker capability)'
    return A, B, C, steal, pk, op2, view, signed_by

# ---------------------------------------------------------------- main
def main():
    # ---- controls (harness health; exit gate) ----
    pk0, gen0 = make_genesis(b'ctrl')
    n0 = Node('CTRL', gen0)
    cu = GENESIS_BY_OP[gen0[0].outpoint]
    ok_honest = n0.st.spend(owner_legacy_tx(n0.st.utxos[gen0[0].outpoint],
                             [UTXO('p', 0, 100, 'P2PKH', pubkey=pk0)]))
    ctrl_ok('honest_pre_sunset', ok_honest, 'honest owner legacy spend pre-sunset accepted')
    v0 = AttackerView(T_BREAK=1)
    v0.observe_genesis(GENESIS_BY_OP[gen0[1].outpoint]); v0.maybe_break(99)
    try:
        v0.steal_tx(GENESIS_BY_OP[gen0[1].outpoint]); imp = False
    except AttackImpossible:
        imp = True
    ctrl_ok('concealed_attackimpossible', imp, 'concealed P2PKH key: AttackerView raises AttackImpossible post-break')

    results = {}  # (policy, scenario) -> decisions dict

    # ---- Scenario A: orphaned-branch reveal ----
    A, B, C, stealA, pkA, op2A, viewA, emptyA, genA = scenario_A('A')
    for pol in ('CUR', 'HIST-OBS', 'HIST-CANON', 'SEP'):
        d, eq = run_eval_matrix(pol, 'A_orphan', [A, B, C], stealA, pkA, op2A, viewA)
        results[(pol, 'A')] = d
        ctrl_ok(f'canoneq_A_{pol}', eq, f'canonical fingerprints equal across A/B/C under {pol} evaluation')
    # HIST-SYNCLOG extra assumption: C receives A's log at sync time
    C_pre_cls, C_pre_mem = policy_class(C, 'HIST-SYNCLOG', C.st.utxos[op2A])
    C_pre_acc = policy_eval(C, 'HIST-SYNCLOG', stealA)
    emit('HIST-SYNCLOG', 'A_orphan_PREsync', 'C', C_pre_cls, C_pre_mem, C_pre_acc, canon_eq([A, B, C]),
         '[EXTRA ASSUMPTION: observation log as consensus data synced to C] pre-sync')
    C.observed |= set(A.observed)  # the labelled extra assumption, applied explicitly
    C_post_cls, C_post_mem = policy_class(C, 'HIST-SYNCLOG', C.st.utxos[op2A])
    C_post_acc = policy_eval(C, 'HIST-SYNCLOG', stealA)
    emit('HIST-SYNCLOG', 'A_orphan_POSTsync', 'C', C_post_cls, C_post_mem, C_post_acc, canon_eq([A, B, C]),
         '[EXTRA ASSUMPTION applied] post-sync log transfer')
    A_cls, A_mem = policy_class(A, 'HIST-SYNCLOG', A.st.utxos[op2A])
    emit('HIST-SYNCLOG', 'A_orphan_POSTsync', 'A', A_cls, A_mem, policy_eval(A, 'HIST-SYNCLOG', stealA), True, 'log holder')

    # ---- Scenario B: mempool-only reveal ----
    A2, B2, C2, stealB, pkB, op2B, viewB, emptyB, genB = scenario_B('B')
    for pol in ('CUR', 'HIST-OBS', 'HIST-CANON', 'SEP'):
        d, eq = run_eval_matrix(pol, 'B_mempool', [A2, B2, C2], stealB, pkB, op2B, viewB)
        results[(pol, 'B')] = d
        ctrl_ok(f'canoneq_B_{pol}', eq, f'canonical fingerprints equal across A/B/C under {pol} evaluation')

    # ---- Scenario D(i): reveal canonical — agreement expected ----
    A3, B3, C3, stealD1, pkD1, op2D1, viewD1, _ = scenario_Dcontrol('D1', True)
    for pol in ('CUR', 'HIST-OBS', 'HIST-CANON', 'SEP'):
        d, eq = run_eval_matrix(pol, 'D1_canonreveal', [A3, B3, C3], stealD1, pkD1, op2D1, viewD1)
        results[(pol, 'D1')] = d
        ctrl_ok(f'canoneq_D1_{pol}', eq, f'canonical fingerprints equal under {pol}')
    agreed_D1 = all(len(set(results[('CUR', 'D1')].values())) == 1 for _ in [0])
    ctrl_ok('D1_all_agree_reject', all(v is False for v in results[('CUR', 'D1')].values()),
            'canonical reveal: E frozen, steal rejected at all nodes')

    # ---- Scenario D(ii): no reveal anywhere — agreement U expected ----
    A4, B4, C4, stealD2, pkD2, op2D2, viewD2, signed_by = scenario_Dcontrol('D2', False)
    for pol in ('CUR', 'HIST-OBS', 'HIST-CANON', 'SEP'):
        d, eq = run_eval_matrix(pol, 'D2_noreveal', [A4, B4, C4], stealD2, pkD2, op2D2, viewD2)
        results[(pol, 'D2')] = d
        ctrl_ok(f'canoneq_D2_{pol}', eq, f'canonical fingerprints equal under {pol}; tx signed_by={signed_by}')
    ctrl_ok('D2_all_agree_U', all(v is True for v in results[('CUR', 'D2')].values()),
            'no reveal: U class, owner-form tx accepted at all nodes (liveness)')

    # ---- hypothesis summary lines (recorded, not gated on expectation) ----
    for scen in ('A', 'B'):
        ho = results[('HIST-OBS', scen)]
        div = len(set(ho.values())) > 1
        print(f"RESULT hypothesis_HISTOBS_{scen} {'DIVERGENT' if div else 'CONVERGENT'} "
              f"decisions={ho} [same canonical chain, same tx bytes] "
              f"{'HYPOTHESIS CONFIRMED for HIST-OBS' if div else 'no divergence'}", flush=True)
        sep = results[('SEP', scen)]
        cur = results[('CUR', scen)]
        knows = viewA.can_derive(pkA) if scen == 'A' else viewB.can_derive(pkB)
        print(f"RESULT hypothesis_SEP_{scen} validity_agree={len(set(sep.values()))==1} "
              f"accepted_any={any(sep.values())} adversary_knows_pk={knows} "
              f"sep_equals_cur={sep==cur} [validity convergent; soundness: knowing-adversary steal accepted={any(sep.values()) and knows}]", flush=True)
        hc = results[('HIST-CANON', scen)]
        print(f"RESULT hypothesis_HISTCANON_{scen} validity_agree={len(set(hc.values()))==1} "
              f"accepted_any={any(hc.values())} adversary_knows_pk={knows} [deterministic; soundness fails as CUR]", flush=True)

    print(f"RESULT harness_controls {'ALL-PASS' if not FAILURES else 'FAILED:'+','.join(FAILURES)} "
          f"probes_complete exit={'0' if not FAILURES else '1'}", flush=True)
    return 1 if FAILURES else 0

if __name__ == '__main__':
    sys.exit(main())
