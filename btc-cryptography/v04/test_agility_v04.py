"""v0.4 regression suite: module separation (audit finding #4) +
domain-binding probes from the external audit (pqcommit vs pqvk,
Merkle leaf format, claim checklist). Deterministic (seeded).
Run: python3 test_agility_v04.py
"""
import random, sys, pathlib
import test_agility_v03 as T
from chain import UTXO, Tx, H, pq_keypair, commitment_leaf
from crypto_toy import ecdsa_d, legacy_sign
from rules import H_ACT, BURIAL, H_S

RNG = T.RNG
PASS, FAIL = [], []

def check(name, cond, detail=''):
    (PASS if cond else FAIL).append(name)
    print(('PASS  ' if cond else 'FAIL  ') + name + (f'  -- {detail}' if detail else ''))
    return cond

def code_only(path):
    src = pathlib.Path(path).read_text()
    lines = [ln for ln in src.splitlines() if not ln.strip().startswith('#')]
    code = '\n'.join(lines)
    return code.split('"""', 2)[-1] if code.count('"""') >= 2 else code

def t_module_separation():
    here = pathlib.Path(__file__).parent
    chain_code = code_only(here / 'chain.py')
    rules_code = code_only(here / 'rules.py')
    ok = ('pbkdf2' not in chain_code and 'pbkdf2' not in rules_code
          and 'def ecdsa_d' not in chain_code and 'def ecdsa_d' not in rules_code
          and 'ecdsa_d' not in rules_code
          and 'T_BREAK' not in rules_code and 'T_BREAK' not in chain_code)
    check('[V04-sep] chain.py/rules.py contain no PBKDF2, no ecdsa_d def/use, no T_BREAK', ok)

def t_break_oracle_only_in_crypto_toy_and_adversary():
    here = pathlib.Path(__file__).parent
    toy = (here / 'crypto_toy.py').read_text()
    adv = (here / 'adversary.py').read_text()
    check('[V04-sep] break oracle defined in crypto_toy.py; imported by adversary view only (consensus files import legacy_verify only)',
          'def ecdsa_d' in toy and 'from crypto_toy import ecdsa_d' in adv
          and 'from crypto_toy import legacy_verify' in (here / 'chain.py').read_text()
          and 'from crypto_toy import legacy_verify' in (here / 'rules.py').read_text())

def t_claimed_coin_spendable_end_to_end():
    # Audit probe #1: claimed coin must land in a spendable Class-P UTXO
    # committed under pqcommit domain, then PQ-spend successfully.
    st, c, v = T.fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG)
    leaf, sigc, ch, _ = T.register(st, u, psk, pvk)
    T.advance(st, max(ch + BURIAL, H_ACT))
    tx = T.claim_tx(st, u, psk, pvk, leaf, sigc, ch)
    ok_claim = st.spend(tx)
    p = st.utxos.get((tx.txid, 0))
    domain_ok = p is not None and p.pq_commit == H(b'pqcommit' + pvk) and p.pq_commit != H(b'pqvk' + pvk)
    second = st.spend(T.pq_tx(p, psk, pvk)) if p is not None else False
    check('[AUDIT-1] claimed coin: pqcommit-domain P UTXO, second PQ spend accepted',
          ok_claim and domain_ok and second)

def t_wrong_domain_p_output_unspendable():
    # Negative control: a P output committed under pqvk domain (leaf domain)
    # must NOT be spendable under cls=='P' pq rules.
    st, c, v = T.fresh()
    sk, vk = pq_keypair(RNG)
    bad = UTXO('genbad', 0, 100, 'P', pq_commit=H(b'pqvk' + vk), pq_vk=vk.hex())
    st.add_genesis(bad)
    T.advance(st, H_ACT)
    tx = T.pq_tx(bad, sk, vk)
    check('[AUDIT-1] wrong-domain (pqvk) P commitment is unspendable', not st.spend(tx))

def t_merkle_leaf_format_identity():
    # Audit probe #3: claim-path leaf reconstruction == Block leaf format.
    st, c, v = T.fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG)
    leaf, sigc, ch, _ = T.register(st, u, psk, pvk)
    blk = st.header_at(ch)
    cmt = H(b'commit' + leaf).hex()[:16]
    reconstructed = bytes.fromhex(cmt.ljust(64, '0')[:64])
    check('[AUDIT-3] Merkle leaf reconstruction matches Block leaves; marker in block',
          reconstructed in blk.leaves and cmt in [t.txid for t in blk.txs]
          and st.commitments[u.outpoint][0] == leaf)

def t_claim_checklist_temporal():
    # Audit probe #2: effectiveness + activation gates, single P output.
    st, c, v = T.fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG)
    leaf, sigc, ch, _ = T.register(st, u, psk, pvk)
    T.advance(st, max(ch + BURIAL, H_ACT) - 1)
    early = st.spend(T.claim_tx(st, u, psk, pvk, leaf, sigc, ch))
    T.advance(st, max(ch + BURIAL, H_ACT))
    tx = T.claim_tx(st, u, psk, pvk, leaf, sigc, ch)
    single_p = len(tx.outputs) == 1 and tx.outputs[0].kind == 'P' \
        and tx.outputs[0].pq_commit == H(b'pqcommit' + pvk)
    ontime = st.spend(tx)
    check('[AUDIT-2] claim rejected before effective+active; single P output to pqcommit dest on time',
          not early and single_p and ontime)

def t_u_post_sunset_line_present():
    # Audit probe #4: the U-class sunset restriction line exists in shipped rules.
    src = pathlib.Path(__file__).parent.joinpath('rules.py').read_text()
    check("[AUDIT-4] U post-sunset P-only restriction present verbatim",
          "if cls == 'U' and not all(o.kind == 'P' for o in tx.outputs): return False" in src)

if __name__ == '__main__':
    fns = [fn for name, fn in sorted(globals().items()) if name.startswith('t_')]
    for fn in fns: fn()
    print(f'\n{len(PASS)} passed, {len(FAIL)} failed')
    if FAIL:
        print('FAILED:', FAIL); sys.exit(1)
    print('ALL V0.4 ASSERTIONS HELD')
