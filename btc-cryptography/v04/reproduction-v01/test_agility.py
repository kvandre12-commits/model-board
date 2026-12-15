"""Executable assertions for the agility architecture + deliberate break attempts.

Run: python3 test_agility.py   (deterministic, seeded)
Every guarantee from the doc becomes an assert. BrokenMind tries to falsify
each one. Known-findings are printed, not hidden: if reality diverges from the
doc, the test says so LOUDLY and the run fails.
"""
import random, sys
from chain import (UTXO, Tx, ChainState, H, pubkey_from_seed, ecdsa_d,
                   legacy_sign, pq_keypair, pq_sign, commitment_leaf, merkle_path)
from rules import H_S, BURIAL
import attackers

RNG = random.Random(20261214)
PASS, FAIL = [], []

def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(("PASS  " if cond else "FAIL  ") + name + (f"  -- {detail}" if detail else ""))
    return cond

def make_legacy(kind):
    seed = RNG.randbytes(32)
    return seed, pubkey_from_seed(seed)

def fresh_state_with_coins(n_e=3, n_u=3, n_p=2, amt=100):
    st = ChainState()
    coins = {"E": [], "U": [], "P": []}
    for _ in range(n_e):
        s, pk = make_legacy("E")
        u = UTXO(f"gen{RNG.randrange(10**6)}", 0, amt, "P2PK", pubkey=pk)
        st.add_utxo(u); st.reveal(pk); coins["E"].append((u, s, pk))
    for _ in range(n_u):
        s, pk = make_legacy("U")
        u = UTXO(f"gen{RNG.randrange(10**6)}", 0, amt, "P2PKH", pubkey=pk)
        st.add_utxo(u); coins["U"].append((u, s, pk))   # pk NOT revealed
    for _ in range(n_p):
        sk, vk = pq_keypair(RNG)
        u = UTXO(f"gen{RNG.randrange(10**6)}", 0, amt, "P",
                 pq_commit=H(b"pqcommit" + vk), pq_vk=vk.hex())
        st.add_utxo(u); coins["P"].append((u, sk, vk))
    return st, coins

def advance_to(st, target_h):
    while st.height < target_h:
        st.mine_block([])

def legacy_spend(utxo, seed, out_kind="P2PKH", out_pk=None, out_commit=None, out_vk=None):
    if out_kind == "P":
        out = UTXO("pending", 0, utxo.amount, "P", pq_commit=out_commit, pq_vk=out_vk)
    else:
        out = UTXO("pending", 0, utxo.amount, out_kind, pubkey=out_pk)
    tx = Tx([utxo], [out], [{"type": "legacy", "sig": b""}])
    tx.witnesses[0]["sig"] = legacy_sign(ecdsa_d(utxo.pubkey), tx.txid.encode())
    return tx

def pq_spend(utxo, sk, vk):
    out = UTXO("pending", 0, utxo.amount, "P",
               pq_commit=H(b"pqcommit" + vk), pq_vk=vk.hex())
    tx = Tx([utxo], [out], [{"type": "pq", "vk": vk.hex(), "sk": sk, "sig": b""}])
    tx.witnesses[0]["sig"] = pq_sign(sk, tx.txid.encode())
    return tx

def precommit(st, utxo, seed, pq_sk, pq_vk, commit_height=None):
    """Owner precommits at current height: leaf in OP_RETURN-ish tx, then register."""
    leaf = commitment_leaf(1, pq_vk, utxo.outpoint)
    sig_commit = legacy_sign(ecdsa_d(utxo.pubkey), leaf)
    # commitment publication tx (fee input = the coin itself is NOT spent;
    # toy: a zero-amount marker tx is mined so the header contains the leaf)
    marker = Tx([], [], [{"type": "opreturn", "leaf": leaf.hex()}])
    marker.txid = H(b"commit" + leaf).hex()[:16]
    applied = st.mine_block([marker])
    h = st.height - 1
    # store leaf in header leaves for merkle proof: rebuild path from block txs
    st.register_commitment(utxo.outpoint, leaf, sig_commit, h)
    return leaf, sig_commit, h

def claim_tx(st, utxo, pq_sk, pq_vk, leaf, sig_commit, commit_h):
    blk = st.header_at(commit_h)
    idx = [t.txid for t in blk.txs].index(H(b"commit" + leaf).hex()[:16]) if blk else -1
    path = merkle_path(blk.leaves, idx) if idx >= 0 else []
    out = UTXO("pending", 0, utxo.amount, "P",
               pq_commit=H(b"pqcommit" + pq_vk), pq_vk=pq_vk.hex())
    tx = Tx([utxo], [out], [{"type": "claim", "vk": pq_vk.hex(), "sk": pq_sk,
                             "sig": b"", "leaf": leaf,
                             "legacy_sig_commit": sig_commit,
                             "commit_tx_height": commit_h, "merkle_path": path}])
    tx.witnesses[0]["sig"] = pq_sign(pq_sk, tx.txid.encode())
    return tx

# ---------------------------------------------------------------- scenarios
def s_pre_sunset_legacy_ok():
    st, c = fresh_state_with_coins()
    u, s, pk = c["E"][0]
    tx = legacy_spend(u, s)
    check("pre-sunset: owner legacy spend of E coin works", st.spend(tx))

def s_pq_spend_ok():
    st, c = fresh_state_with_coins()
    u, sk, vk = c["P"][0]
    check("P-coin PQ spend works (any height)", st.spend(pq_spend(u, sk, vk)))

def s_post_sunset_e_legacy_dead():
    st, c = fresh_state_with_coins()
    u, s, pk = c["E"][0]
    advance_to(st, H_S)
    tx = legacy_spend(u, s, out_kind="P2PKH", out_pk=pk)
    check("post-sunset: E legacy spend REJECTED (freeze engages)", not st.spend(tx))

def s_post_sunset_u_to_p_ok():
    st, c = fresh_state_with_coins()
    u, s, pk = c["U"][0]
    advance_to(st, H_S)
    sk, vk = pq_keypair(RNG)
    tx = legacy_spend(u, s, out_kind="P", out_commit=H(b"pqcommit" + vk), out_vk=vk.hex())
    check("post-sunset: U legacy spend into P output allowed", st.spend(tx))

def s_post_sunset_u_to_legacy_rejected():
    st, c = fresh_state_with_coins()
    u, s, pk = c["U"][0]
    advance_to(st, H_S)
    newpk = pubkey_from_seed(RNG.randbytes(32))
    tx = legacy_spend(u, s, out_kind="P2PKH", out_pk=newpk)
    check("post-sunset: U legacy spend into legacy output REJECTED", not st.spend(tx))

def s_precommit_claim_works():
    st, c = fresh_state_with_coins()
    u, s, pk = c["E"][0]
    psk, pvk = pq_keypair(RNG)
    leaf, sigc, ch = precommit(st, u, s, psk, pvk)
    advance_to(st, H_S + 5)
    tx = claim_tx(st, u, psk, pvk, leaf, sigc, ch)
    check("post-sunset: precommitted claim succeeds (owner liveness P2)", st.spend(tx))

def s_attacker_cannot_claim():
    st, c = fresh_state_with_coins()
    u, s, pk = c["E"][0]
    psk, pvk = pq_keypair(RNG)
    leaf, sigc, ch = precommit(st, u, s, psk, pvk)
    advance_to(st, H_S + 5)
    # attacker knows d post-break, leaf, sigc (all public) — but not pq_sk.
    atk_sk, atk_vk = pq_keypair(RNG)
    tx = claim_tx(st, u, atk_sk, atk_vk, leaf, sigc, ch)
    check("ATTACK: wrong PQ key claim REJECTED (non-owner exclusion P3)", not st.spend(tx))

def s_attacker_legacy_theft_blocked_at_sunset():
    st, c = fresh_state_with_coins()
    u, s, pk = c["E"][0]
    psk, pvk = pq_keypair(RNG)
    leaf, sigc, ch = precommit(st, u, s, psk, pvk)
    advance_to(st, H_S + 5)
    tx = attackers.breaker(u)
    check("ATTACK: post-sunset derived-key theft REJECTED (no windfall P6)", not st.spend(tx))

def s_backdating_fails():
    st, c = fresh_state_with_coins()
    u, s, pk = c["E"][0]
    psk, pvk = pq_keypair(RNG)
    leaf, sigc, ch = precommit(st, u, s, psk, pvk)
    advance_to(st, H_S + 5)
    forged = attackers.backdating_attacker(st, u, fake_height=H_S - BURIAL - 1)
    # attacker forges path against a real early header but with wrong leaf index data
    out = UTXO("pending", 0, u.amount, "P",
               pq_commit=H(b"pqcommit" + pvk), pq_vk=pvk.hex())
    tx = Tx([u], [out], [{"type": "claim", "vk": pvk.hex(), "sk": psk, "sig": b"",
                         "leaf": leaf, "legacy_sig_commit": sigc,
                         "commit_tx_height": H_S - BURIAL - 1,
                         "merkle_path": forged["merkle_path"]}])
    tx.witnesses[0]["sig"] = pq_sign(psk, tx.txid.encode())
    check("ATTACK: backdated/forged inclusion proof REJECTED", not st.spend(tx))

def s_double_claim_conservation():
    st, c = fresh_state_with_coins()
    u, s, pk = c["E"][0]
    psk, pvk = pq_keypair(RNG)
    leaf, sigc, ch = precommit(st, u, s, psk, pvk)
    advance_to(st, H_S + 5)
    t1 = claim_tx(st, u, psk, pvk, leaf, sigc, ch)
    ok1 = st.spend(t1)
    # second claim of same UTXO (attacker replays even with correct PQ key)
    t2 = claim_tx(st, u, psk, pvk, leaf, sigc, ch)
    ok2 = st.spend(t2)
    check("conservation: exactly one claim of a UTXO succeeds (P1)", ok1 and not ok2)

def s_forfeiture_unprepared_e():
    st, c = fresh_state_with_coins()
    u, s, pk = c["E"][0]   # never precommitted, never migrated
    advance_to(st, H_S + 10)
    tx = legacy_spend(u, s, out_kind="P2PKH", out_pk=pk)
    blocked = not st.spend(tx)
    still_there = u.outpoint in st.utxos
    check("UNPREPARED E coin: frozen post-sunset (forfeiture is REAL, by design)",
          blocked and still_there,
          "doc §5 priority order: P6 no-windfall > P4 no-forfeiture")

def s_conservation_global():
    st, c = fresh_state_with_coins(n_e=5, n_u=5, n_p=5)
    advance_to(st, 50)
    total_in_utxo = sum(u.amount for u in st.utxos.values())
    check("conservation: sum(UTXO)==issued at all times (P1 cap intact)",
          total_in_utxo == st.issued, f"issued={st.issued} utxo={total_in_utxo}")

def s_cross_coin_replay():
    st, c = fresh_state_with_coins()
    u1, s1, pk1 = c["E"][0]; u2, s2, pk2 = c["E"][1]
    psk, pvk = pq_keypair(RNG)
    leaf1, sigc1, ch1 = precommit(st, u1, s1, psk, pvk)
    advance_to(st, H_S + 5)
    blk = st.header_at(ch1)
    path = merkle_path(blk.leaves, 0)
    out = UTXO("pending", 0, u2.amount, "P",
               pq_commit=H(b"pqcommit" + pvk), pq_vk=pvk.hex())
    tx = Tx([u2], [out], [{"type": "claim", "vk": pvk.hex(), "sk": psk, "sig": b"",
                          "leaf": leaf1, "legacy_sig_commit": sigc1,
                          "commit_tx_height": ch1, "merkle_path": path}])
    tx.witnesses[0]["sig"] = pq_sign(psk, tx.txid.encode())
    check("ATTACK: donor-coin commitment replayed on victim coin REJECTED",
          not st.spend(tx))

# ---------------------------------------------------------------- run
if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("s_")]
    for fn in fns:
        fn()
    print(f"\n{PASS.__len__()} passed, {FAIL.__len__()} failed")
    if FAIL:
        print("FAILED:", FAIL); sys.exit(1)
    print("ALL GUARANTEES HELD UNDER ATTACK (toy-scale model)")
