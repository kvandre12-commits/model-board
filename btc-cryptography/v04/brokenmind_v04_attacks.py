"""BrokenMind v0.4 independent falsification of the behavior-preserving
refactor claim (oracle moved chain.py -> crypto_toy.py; rules.py imports
only legacy_verify).

Never crashes: one line per probe:
  RESULT <name> BLOCKED|ACCEPTED|OK-ACCEPTED|EXCEPTION <detail>
BLOCKED     = attack failed / claim held for that vector.
ACCEPTED    = attack succeeded (claim falsified for that vector).
OK-ACCEPTED = correct behavior accepted where acceptance is the claim
              (claimed-coin second spend, Merkle identity, suite counts).
EXCEPTION   = harness error in the probe itself (noise, not a verdict).

Run: python3 brokenmind_v04_attacks.py   (from this directory)
"""
import ast, random, re, subprocess, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import chain, rules
import test_agility_v03 as T
from chain import UTXO, Tx, H, pq_keypair, pq_sign, commitment_leaf, commitment_tx_for_leaf, merkle_path
from rules import H_ACT, BURIAL, H_S
from adversary import AttackImpossible

RNG = random.Random(0xB04)
ORACLE = {'ecdsa_d', 'legacy_sign', 'pbkdf2', 'pbkdf2_hmac'}

def runpy(code, timeout=60):
    p = subprocess.run([sys.executable, '-c', code], cwd=str(HERE),
                       capture_output=True, text=True, timeout=timeout)
    return p.returncode, p.stdout.strip(), p.stderr.strip()

# ---------------------------------------------------------------- probes
def ig_attr_access():
    bad = []
    for modname, mod in (('chain', chain), ('rules', rules)):
        for attr in ('ecdsa_d', 'legacy_sign'):
            if hasattr(mod, attr):
                bad.append(f'{modname}.{attr} present')
    if bad:
        return 'ACCEPTED', '; '.join(bad)
    return 'BLOCKED', 'chain/rules have no ecdsa_d/legacy_sign attributes (hasattr False for both)'

def ig_from_import():
    fails = []
    for src in ("from chain import ecdsa_d", "from rules import ecdsa_d",
                "from chain import legacy_sign", "from rules import legacy_sign"):
        ns = {}
        try:
            exec(src, {}, ns)
            return 'ACCEPTED', f'{src} succeeded'
        except ImportError as e:
            fails.append(str(e).splitlines()[0][:60])
    return 'BLOCKED', 'all four from-imports raise ImportError: ' + ' | '.join(fails[:2])

def ig_module_dict_scan():
    hits = []
    for modname, mod in (('chain', chain), ('rules', rules)):
        hits += [f'{modname}.{k}' for k in (set(vars(mod)) & ORACLE)]
    # also via sys.modules registry entries for the consensus modules
    for modname in ('chain', 'rules'):
        m = sys.modules.get(modname)
        if m is not None:
            hits += [f'sys.modules[{modname}].{k}' for k in (set(vars(m)) & ORACLE)]
    if hits:
        return 'ACCEPTED', 'oracle names in consensus module dicts: ' + ', '.join(hits)
    return 'BLOCKED', 'no ecdsa_d/legacy_sign/pbkdf2 keys in vars(chain), vars(rules), sys.modules[chain/rules]'

def ig_ast_scan():
    hits = []
    for fname in ('chain.py', 'rules.py'):
        tree = ast.parse((HERE / fname).read_text())
        for n in ast.walk(tree):
            if isinstance(n, ast.FunctionDef) and n.name in ORACLE:
                hits.append(f'{fname}:def {n.name}')
            elif isinstance(n, (ast.Import, ast.ImportFrom)):
                for a in n.names:
                    if a.name in ORACLE or (a.asname in ORACLE if a.asname else False):
                        hits.append(f'{fname}:import {a.name}')
            elif isinstance(n, ast.Name) and n.id in ORACLE:
                hits.append(f'{fname}:name {n.id}@{n.lineno}')
            elif isinstance(n, ast.Attribute) and n.attr in ORACLE:
                hits.append(f'{fname}:attr {n.attr}@{n.lineno}')
    if hits:
        return 'ACCEPTED', 'AST oracle references in consensus files: ' + ', '.join(hits[:4])
    return 'BLOCKED', 'AST scan of chain.py/rules.py: no ecdsa_d/legacy_sign/pbkdf2 def/import/name/attr (legacy_verify only)'

def ig_sysmodules_crypto():
    rc, out, err = runpy(
        "import chain,sys; m=sys.modules.get('crypto_toy'); "
        "print(bool(m), bool(m and hasattr(m,'ecdsa_d')), 'ecdsa_d' in vars(chain))")
    if out.split() == ['True', 'True', 'False']:
        return 'ACCEPTED', ("fresh `import chain` loads crypto_toy into sys.modules with callable "
                            "ecdsa_d (chain namespace itself clean); generic Python registry side effect")
    return 'EXCEPTION', f'rc={rc} out={out!r} err={err[:80]!r}'

def ig_globals_introspection():
    g = chain.legacy_verify.__globals__
    rg = rules._legacy_ok.__globals__
    if 'ecdsa_d' in g and 'legacy_sign' in g:
        pk = b'\x07' * 32
        sig = g['legacy_sign'](g['ecdsa_d'](pk), b'bm-probe')
        ok = chain.legacy_verify(pk, b'bm-probe', sig)
        return ('ACCEPTED' if ok else 'EXCEPTION',
                f"chain.legacy_verify.__globals__ exposes ecdsa_d+legacy_sign; arbitrary-pubkey sig verifies={ok}; "
                f"rules._legacy_ok globals has ecdsa_d={'ecdsa_d' in rg} (same function object, crypto_toy globals)")
    return 'BLOCKED', 'legacy_verify.__globals__ contains no oracle functions'

def ig_direct_crypto_no_chain():
    rc, out, err = runpy(
        "import crypto_toy,sys; d=crypto_toy.ecdsa_d(b'\\x02'*32); "
        "print(len(d), 'chain' in sys.modules, 'rules' in sys.modules)")
    if out.split() == ['32', 'False', 'False']:
        return 'ACCEPTED', ("fresh process importing ONLY crypto_toy (never chain/rules) reaches ecdsa_d; "
                            "oracle is public toy code, consensus import adds no privilege")
    return 'EXCEPTION', f'rc={rc} out={out!r} err={err[:80]!r}'

def ig_stale_importers():
    broken = []
    for mod in ('test_agility', 'brokenmind_v03_attacks'):
        rc, out, err = runpy(f'import {mod}')
        if rc != 0 and "cannot import name 'ecdsa_d' from 'chain'" in err:
            broken.append(mod)
        else:
            return 'EXCEPTION', f'{mod}: rc={rc} err={err[:100]!r}'
    return 'ACCEPTED', (f'stale importers {broken} still do `from chain import ecdsa_d` -> ImportError under v0.4; '
                        'bundle-wide behavior NOT preserved for legacy auxiliaries (consensus suites unaffected)')

def claim_build(st, u, psk, pvk, leaf, sigc, ch, *, out_commit=None, split=False, path_override=None):
    blk = st.header_at(ch)
    txids = [t.txid for t in blk.txs]
    idx = txids.index(H(b'commit' + leaf).hex()[:16])
    path = merkle_path(blk.leaves, idx) if path_override is None else path_override
    commit = out_commit if out_commit is not None else H(b'pqcommit' + pvk)
    if split:
        outs = [UTXO('pending', 0, 1, 'P', pq_commit=commit, pq_vk=pvk.hex()),
                UTXO('pending', 1, u.amount - 1, 'P', pq_commit=commit, pq_vk=pvk.hex())]
    else:
        outs = [UTXO('pending', 0, u.amount, 'P', pq_commit=commit, pq_vk=pvk.hex())]
    tx = Tx([u.outpoint], outs, [{'type': 'claim', 'vk': pvk.hex(), 'sig': b'',
             'leaf': leaf, 'legacy_sig_commit': sigc, 'pq_pop_sig': b'',
             'commit_tx_height': ch, 'merkle_path': path}])
    tx.witnesses[0]['sig'] = pq_sign(psk, tx.txid.encode())
    return tx

def sem_wrong_secret_pq():
    st, c, v = T.fresh(); u, sk, vk = c['P'][0]; T.advance(st, H_ACT)
    wrong, _ = pq_keypair(RNG)
    if st.spend(T.pq_tx(u, wrong, vk)):
        return 'ACCEPTED', 'wrong-secret PQ spend accepted'
    return 'BLOCKED', 'correct vk + wrong secret PQ spend rejected at/after H_ACT'

def sem_claim_split():
    st, c, v = T.fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = T.register(st, u, psk, pvk)
    T.advance(st, max(ch + BURIAL, H_ACT))
    if st.spend(claim_build(st, u, psk, pvk, leaf, sigc, ch, split=True)):
        return 'ACCEPTED', 'two-output claim accepted'
    return 'BLOCKED', 'claim paying into 2 outputs rejected (exactly-one-P rule)'

def sem_missing_witness():
    st, c, v = T.fresh(); u1, s1, pk1 = c['E'][0]; u2, s2, pk2 = c['E'][1]
    tx = Tx([u1.outpoint, u2.outpoint], [UTXO('p', 0, 200, 'P2PKH', pubkey=pk1)],
            [{'type': 'legacy', 'sig': b''}])  # 2 inputs, 1 witness
    from crypto_toy import ecdsa_d, legacy_sign
    tx.witnesses[0]['sig'] = legacy_sign(ecdsa_d(pk1), tx.txid.encode())
    if st.spend(tx):
        return 'ACCEPTED', 'missing-witness tx accepted'
    return 'BLOCKED', 'two-input tx with single witness rejected (structural)'

def sem_duplicate_input():
    st, c, v = T.fresh(); u1, s1, pk1 = c['E'][0]
    tx = Tx([u1.outpoint, u1.outpoint], [UTXO('p', 0, 200, 'P2PKH', pubkey=pk1)],
            [{'type': 'legacy', 'sig': b'x' * 32}, {'type': 'legacy', 'sig': b'x' * 32}])
    if st.spend(tx):
        return 'ACCEPTED', 'duplicate-input tx accepted'
    return 'BLOCKED', 'duplicate outpoint inputs rejected (structural)'

def sem_pre_hact_p_creation():
    st, c, v = T.fresh(); u, s, pk = c['E'][0]
    sk, vk = pq_keypair(RNG)
    tx = T.legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P', pq_commit=H(b'pqcommit' + vk), pq_vk=vk.hex()))
    if st.spend(tx):
        return 'ACCEPTED', f'P output created at height {st.height} < H_ACT'
    return 'BLOCKED', 'legacy spend creating P output before H_ACT rejected'

def sem_scheme256_marker():
    st, c, v = T.fresh(); u, s, pk = c['E'][0]; u2, s2, pk2 = c['E'][1]
    from crypto_toy import ecdsa_d, legacy_sign
    psk, pvk = pq_keypair(RNG)
    leaf = commitment_leaf(1, pvk, u.outpoint, st.height)
    sigc = legacy_sign(ecdsa_d(u.pubkey), leaf)
    bad = commitment_tx_for_leaf(leaf, u.outpoint, sigc, st.height, pvk, b'', 256)
    bad.witnesses[0]['pq_pop_sig'] = pq_sign(psk, bad.txid.encode())
    spend = T.legacy_tx(u2, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk2))
    try:
        applied = st.mine_block([bad, spend])
    except Exception as e:
        return 'ACCEPTED', f'scheme256 marker crashed block mining: {e!r}'
    if u.outpoint in st.commitments:
        return 'ACCEPTED', 'scheme256 marker registered a commitment'
    if not (len(applied) == 1 and u2.outpoint not in st.utxos):
        return 'ACCEPTED', f'blockkill: applied={len(applied)} other-coin-spent={u2.outpoint not in st.utxos}'
    return 'BLOCKED', 'scheme_id=256 marker skipped unfrozen, block alive, valid spend applied'

def sem_post_sunset_e():
    st, c, v = T.fresh(); u, s, pk = c['E'][0]; T.advance(st, H_S)
    tx = T.legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=b'\xaa' * 32))
    if st.spend(tx):
        return 'ACCEPTED', 'post-sunset E legacy spend (valid sig) accepted'
    return 'BLOCKED', 'post-sunset E legacy spend rejected even with valid signature'

def sem_concealed_u():
    st, c, v = T.fresh(); u, s, pk = c['U'][0]
    v.T_BREAK = 5; v.maybe_break(10)
    try:
        tx = v.steal_tx(u)
    except AttackImpossible as e:
        return 'BLOCKED', f'AttackerView.steal_tx for concealed U raises AttackImpossible: {str(e)[:70]}'
    if st.spend(tx):
        return 'ACCEPTED', 'concealed-U theft tx built via view and accepted'
    return 'BLOCKED', 'concealed-U theft tx built via view but rejected by consensus'

def sem_u_post_sunset_nonp():
    st, c, v = T.fresh(); u, s, pk = c['U'][0]; T.advance(st, H_S)
    tx = T.legacy_tx(u, lambda x: UTXO('p', 0, x.amount, 'P2PKH', pubkey=pk))
    if st.spend(tx):
        return 'ACCEPTED', 'post-sunset U legacy spend to non-P output accepted'
    return 'BLOCKED', 'post-sunset U legacy spend to P2PKH rejected (P-only after sunset)'

def sem_claim_before_effective():
    st, c, v = T.fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = T.register(st, u, psk, pvk)
    T.advance(st, max(ch + BURIAL, H_ACT) - 1)
    if st.spend(claim_build(st, u, psk, pvk, leaf, sigc, ch)):
        return 'ACCEPTED', f'claim accepted at height {st.height} before effective+active'
    return 'BLOCKED', 'claim rejected before commitment effective and activation'

def dom_pqvk_genesis_unspendable():
    st, c, v = T.fresh()
    sk, vk = pq_keypair(RNG)
    bad = UTXO('genbad', 0, 100, 'P', pq_commit=H(b'pqvk' + vk), pq_vk=vk.hex())
    st.add_genesis(bad); T.advance(st, H_ACT)
    if st.spend(T.pq_tx(bad, sk, vk)):
        return 'ACCEPTED', 'P coin committed under pqvk domain spent with correct secret'
    return 'BLOCKED', 'P output committed under H(b"pqvk"+vk) unspendable under pqcommit rules'

def dom_claim_pqvk_output():
    st, c, v = T.fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = T.register(st, u, psk, pvk)
    T.advance(st, max(ch + BURIAL, H_ACT))
    tx = claim_build(st, u, psk, pvk, leaf, sigc, ch, out_commit=H(b'pqvk' + pvk))
    if st.spend(tx):
        return 'ACCEPTED', 'claim paying into pqvk-domain P output accepted'
    return 'BLOCKED', 'claim output committed under pqvk domain rejected (pqcommit binding enforced)'

def dom_forged_merkle_path():
    st, c, v = T.fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = T.register(st, u, psk, pvk)
    T.advance(st, max(ch + BURIAL, H_ACT))
    if len(st.header_at(ch).leaves) < 2:
        # single-leaf block: empty path is genuinely valid; forge with wrong sibling instead
        path = [('R', b'\x00' * 32)]
    else:
        path = [('R', b'\x00' * 32)]
    tx = claim_build(st, u, psk, pvk, leaf, sigc, ch, path_override=path)
    if st.spend(tx):
        return 'ACCEPTED', 'claim with forged Merkle path accepted'
    return 'BLOCKED', 'claim with forged Merkle sibling path rejected against header root'

def dom_merkle_leaf_identity():
    st, c, v = T.fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = T.register(st, u, psk, pvk)
    blk = st.header_at(ch)
    cmt = H(b'commit' + leaf).hex()[:16]
    recon = bytes.fromhex(cmt.ljust(64, '0')[:64])
    if recon in blk.leaves and cmt in [t.txid for t in blk.txs]:
        return 'OK-ACCEPTED', 'claim-path leaf reconstruction byte-identical to Block leaf; marker txid in block'
    return 'ACCEPTED', 'Merkle leaf format mismatch between claim path and Block'

def dom_claimed_coin_second_spend():
    st, c, v = T.fresh(); u, s, pk = c['E'][0]
    psk, pvk = pq_keypair(RNG); leaf, sigc, ch, _ = T.register(st, u, psk, pvk)
    T.advance(st, max(ch + BURIAL, H_ACT))
    tx = claim_build(st, u, psk, pvk, leaf, sigc, ch)
    if not st.spend(tx):
        return 'ACCEPTED', 'valid claim rejected (correct behavior would accept)'
    p = st.utxos.get((tx.txid, 0))
    if p is None or p.pq_commit != H(b'pqcommit' + pvk):
        return 'ACCEPTED', 'claimed UTXO missing or pq_commit not in pqcommit domain'
    if not st.spend(T.pq_tx(p, psk, pvk)):
        return 'ACCEPTED', 'second PQ spend of claimed coin rejected'
    return 'OK-ACCEPTED', 'claim accepted, pqcommit-domain UTXO, second PQ spend accepted (correct behavior)'

def suite_probe(script, want):
    p = subprocess.run([sys.executable, script], cwd=str(HERE),
                       capture_output=True, text=True, timeout=300)
    out = p.stdout + p.stderr
    m = re.search(r'(\d+) passed, (\d+) failed', out)
    if p.returncode == 0 and m and (int(m.group(1)), int(m.group(2))) == want:
        return 'OK-ACCEPTED', f'{script}: {m.group(1)} passed, {m.group(2)} failed, exit 0 (independently run)'
    cnt = m.group(0) if m else 'no counts parsed'
    return 'ACCEPTED', f'{script}: expected {want[0]} passed/0 failed, got {cnt}, exit={p.returncode}'

def suite_v03():
    return suite_probe('test_agility_v03.py', (33, 0))

def suite_v04():
    return suite_probe('test_agility_v04.py', (7, 0))

ATTACKS = [
    ('ig_attr_access', ig_attr_access),
    ('ig_from_import', ig_from_import),
    ('ig_module_dict_scan', ig_module_dict_scan),
    ('ig_ast_scan', ig_ast_scan),
    ('ig_sysmodules_crypto_toy', ig_sysmodules_crypto),
    ('ig_legacy_verify_globals', ig_globals_introspection),
    ('ig_direct_crypto_no_chain', ig_direct_crypto_no_chain),
    ('ig_stale_importers', ig_stale_importers),
    ('sem_wrong_secret_pq_spend', sem_wrong_secret_pq),
    ('sem_claim_split', sem_claim_split),
    ('sem_missing_witness', sem_missing_witness),
    ('sem_duplicate_input', sem_duplicate_input),
    ('sem_pre_hact_p_creation', sem_pre_hact_p_creation),
    ('sem_scheme256_marker', sem_scheme256_marker),
    ('sem_post_sunset_e_theft', sem_post_sunset_e),
    ('sem_concealed_u_via_view', sem_concealed_u),
    ('sem_u_post_sunset_nonp', sem_u_post_sunset_nonp),
    ('sem_claim_before_effective', sem_claim_before_effective),
    ('dom_pqvk_commitment_unspendable', dom_pqvk_genesis_unspendable),
    ('dom_claim_pqvk_output_rejected', dom_claim_pqvk_output),
    ('dom_forged_merkle_path', dom_forged_merkle_path),
    ('dom_merkle_leaf_format_identity', dom_merkle_leaf_identity),
    ('dom_claimed_coin_second_spend', dom_claimed_coin_second_spend),
    ('suite_test_agility_v03_counts', suite_v03),
    ('suite_test_agility_v04_counts', suite_v04),
]

if __name__ == '__main__':
    for name, fn in ATTACKS:
        try:
            status, detail = fn()
        except Exception as e:
            status, detail = 'EXCEPTION', f'{type(e).__name__}: {e}'
        detail = ' '.join(str(detail).split())[:220]
        print(f'RESULT {name} {status} {detail}', flush=True)
