"""Run only with copied v0.1 in ./reproduction.
Uses imports from that copy. Intentionally exposes defects."""
import sys, copy
sys.path.insert(0, 'reproduction')
import random
from chain import UTXO, Tx, ChainState, H, pubkey_from_seed, ecdsa_d, legacy_sign, pq_keypair, pq_sign, commitment_leaf
from rules import H_S

RNG=random.Random(9917)

def fresh():
    st=ChainState(); coins={}
    for label,kind,exposed in [('E','P2PK',True),('U','P2PKH',False)]:
        seed=RNG.randbytes(32); pk=pubkey_from_seed(seed)
        u=UTXO(f'cov-{label}-{RNG.randrange(10**9)}',0,100,kind,pubkey=pk)
        st.add_utxo(u)
        if exposed: st.reveal(pk)
        coins[label]=(u,seed,pk)
    sk,vk=pq_keypair(RNG)
    pu=UTXO(f'cov-P-{RNG.randrange(10**9)}',0,100,'P',pq_commit=H(b'pqcommit'+vk),pq_vk=vk.hex())
    st.add_utxo(pu); coins['P']=(pu,sk,vk)
    return st,coins

def legacy_tx(u, amt=None, out_pk=None, fake_amt=None, fake_pubkey=None):
    out=UTXO('pending',0,u.amount if amt is None else amt,'P2PKH',pubkey=out_pk or u.pubkey)
    inp=copy.copy(u)
    if fake_amt is not None: inp.amount=fake_amt
    if fake_pubkey is not None: inp.pubkey=fake_pubkey
    tx=Tx([inp],[out],[{'type':'legacy','sig':b''}])
    tx.witnesses[0]['sig']=legacy_sign(ecdsa_d(u.pubkey),tx.txid.encode())
    return tx

def mine_to(st,h):
    while st.height<h: st.mine_block([])

def precommit(st,u,psk,pvk):
    leaf=commitment_leaf(1,pvk,u.outpoint)
    sigc=legacy_sign(ecdsa_d(u.pubkey),leaf)
    marker=Tx([],[],[{'type':'opreturn','leaf':leaf.hex()}])
    marker.txid=H(b'commit'+leaf).hex()[:16]
    st.mine_block([marker]); h=st.height-1
    st.register_commitment(u.outpoint,leaf,sigc,h)
    return leaf,sigc,h

def claim(st,u,sk,vk,leaf,sigc,ch,path_override=None,outputs_override=None):
    from chain import merkle_path
    blk=st.header_at(ch); idx=[t.txid for t in blk.txs].index(H(b'commit'+leaf).hex()[:16]); path=path_override if path_override is not None else merkle_path(blk.leaves,idx)
    out=UTXO('pending',0,u.amount,'P',pq_commit=H(b'pqcommit'+vk),pq_vk=vk.hex())
    tx=Tx([u], outputs_override or [out], [{'type':'claim','vk':vk.hex(),'sk':sk,'sig':b'','leaf':leaf,'legacy_sig_commit':sigc,'commit_tx_height':ch,'merkle_path':path}])
    tx.witnesses[0]['sig']=pq_sign(sk,tx.txid.encode())
    return tx

print('REPRODUCTION SCRIPT: each ACCEPTED line is a falsification of a v0.1 security assertion.')

# 1a Correct P vk but wrong signer secret on ordinary spend
st,c=fresh(); u,sk,vk=c['P']; wrong=RNG.randbytes(32)
out=UTXO('pending',0,u.amount,'P',pq_commit=H(b'pqcommit'+vk),pq_vk=vk.hex())
tx=Tx([u],[out],[{'type':'pq','vk':vk.hex(),'sk':wrong,'sig':b''}]); tx.witnesses[0]['sig']=pq_sign(wrong,tx.txid.encode())
print('1a WRONG PQ SECRET, ordinary spend accepted?', st.spend(tx))

# 1b Correct claim vk but wrong signer secret
st,c=fresh(); u,s,pk=c['E']; psk,pvk=pq_keypair(RNG); leaf,sigc,ch=precommit(st,u,psk,pvk); mine_to(st,H_S+1)
tx=claim(st,u,RNG.randbytes(32),pvk,leaf,sigc,ch)
print('1b WRONG PQ SECRET, claim accepted?', st.spend(tx))

# 2a Missing witness on second input: zip truncates; canonical amounts balance
st,c=fresh(); u1,s1,pk1=c['E']; u2,s2,pk2=c['U']
out=UTXO('pending',0,200,'P2PKH',pubkey=pk1)
tx=Tx([u1,u2],[out],[{'type':'legacy','sig':legacy_sign(ecdsa_d(pk1),b'placeholder')}])
tx.witnesses[0]['sig']=legacy_sign(ecdsa_d(pk1),tx.txid.encode())
print('2a MISSING SECOND WITNESS accepted?', st.spend(tx), 'issued',st.issued,'utxo total',sum(x.amount for x in st.utxos.values()))

# 2b Surplus witness ignored
st,c=fresh(); u,s,pk=c['E']; tx=legacy_tx(u); tx.witnesses.append({'type':'legacy','sig':b'junk'})
print('2b SURPLUS WITNESS accepted?', st.spend(tx))

# 2c Malformed coverage: first input authorized, second has no well-formed witness entry at all
st,c=fresh(); u1,s1,pk1=c['E']; u2,s2,pk2=c['U']; out=UTXO('pending',0,200,'P2PKH',pubkey=pk1)
tx=Tx([u1,u2],[out],[{'type':'legacy','sig':b''}]); tx.witnesses[0]['sig']=legacy_sign(ecdsa_d(pk1),tx.txid.encode())
print('2c MISSING/MALFORMED SECOND AUTHORIZATION accepted?', st.spend(tx))

# 3a Duplicate input (same UTXO object twice): v0.1 may crash mid-transition; preserve that outcome
st,c=fresh(); u,s,pk=c['E']; out=UTXO('pending',0,200,'P2PKH',pubkey=pk)
w={'type':'legacy','sig':b''}; tx=Tx([u,u],[out],[w,w]); w['sig']=legacy_sign(ecdsa_d(pk),tx.txid.encode())
try:
    accepted=st.spend(tx); outcome=f'accepted={accepted}'
except Exception as e:
    outcome=f'EXCEPTION {type(e).__name__}: {e}'
print('3a DUPLICATE INPUT outcome:', outcome, 'issued',st.issued,'utxo total',sum(x.amount for x in st.utxos.values()), 'canonical coin remains?', u.outpoint in st.utxos)

# 3b Fake pubkey/amount on input copy
stode=None
st,c=fresh(); u,s,pk=c['E']; fake_pk=pubkey_from_seed(RNG.randbytes(32))
# To sign fake_pk input, signature check uses fake object's pubkey; derive its d
out=UTXO('pending',0,999999,'P2PKH',pubkey=fake_pk); inp=copy.copy(u); inp.amount=999999; inp.pubkey=fake_pk
tx=Tx([inp],[out],[{'type':'legacy','sig':b''}]); tx.witnesses[0]['sig']=legacy_sign(ecdsa_d(fake_pk),tx.txid.encode())
print('3b CALLER-FABRICATED INPUT accepted?', st.spend(tx), 'issued',st.issued,'utxo total',sum(x.amount for x in st.utxos.values()))

# 3c Negative output amount (with copied input amount lowered to match)
st,c=fresh(); u,s,pk=c['E']; inp=copy.copy(u); inp.amount=-50; out=UTXO('pending',0,-50,'P2PKH',pubkey=pk)
tx=Tx([inp],[out],[{'type':'legacy','sig':b''}]); tx.witnesses[0]['sig']=legacy_sign(ecdsa_d(pk),tx.txid.encode())
print('3c NEGATIVE AMOUNTS accepted?', st.spend(tx), 'issued',st.issued,'utxo total',sum(x.amount for x in st.utxos.values()))

# 4 Pre-sunset legacy-theft of precommitted E coin (strict reading: precommit should preserve owner-only control)
st,c=fresh(); u,s,pk=c['E']; psk,pvk=pq_keypair(RNG); leaf,sigc,ch=precommit(st,u,psk,pvk)
tx=legacy_tx(u,out_pk=H(b'attackerpub'))
print('4 PRE-SUNSET LEGACY SPEND ON PRECOMMITTED COIN accepted?', st.spend(tx), '(scope note: this tests strict freeze-on-precommit reading)')

# 5a Claim pays 1 to authorized P destination and 99 to attacker destination
st,c=fresh(); u,s,pk=c['E']; psk,pvk=pq_keypair(RNG); leaf,sigc,ch=precommit(st,u,psk,pvk); mine_to(st,H_S+1)
o1=UTXO('pending',0,1,'P',pq_commit=H(b'pqcommit'+pvk),pq_vk=pvk.hex()); atk_sk,atk_vk=pq_keypair(RNG); o2=UTXO('pending',1,99,'P',pq_commit=H(b'pqcommit'+atk_vk),pq_vk=atk_vk.hex())
tx=claim(st,u,psk,pvk,leaf,sigc,ch,outputs_override=[o1,o2])
print('5a CLAIM SPLIT 1/99 accepted?', st.spend(tx))

# 5b Claim pays full amount to WRONG destination (any P) with only tiny fee illusion? Actually conservation forces full; wrong-dest full amount:
st,c=fresh(); u,s,pk=c['E']; psk,pvk=pq_keypair(RNG); leaf,sigc,ch=precommit(st,u,psk,pvk); mine_to(st,H_S+1)
atk_sk,atk_vk=pq_keypair(RNG); wrong=UTXO('pending',0,u.amount,'P',pq_commit=H(b'pqcommit'+atk_vk),pq_vk=atk_vk.hex())
tx=claim(st,u,psk,pvk,leaf,sigc,ch,outputs_override=[wrong])
print('5b CLAIM FULL AMOUNT TO WRONG P DEST accepted?', st.spend(tx))

# 5c claim input fake amount (conservation on caller copy)
st,c=fresh(); u,s,pk=c['E']; psk,pvk=pq_keypair(RNG); leaf,sigc,ch=precommit(st,u,psk,pvk); mine_to(st,H_S+1)
inp=copy.copy(u); inp.amount=999999; good=UTXO('pending',0,999999,'P',pq_commit=H(b'pqcommit'+pvk),pq_vk=pvk.hex())
tx=claim(st,inp,psk,pvk,leaf,sigc,ch,outputs_override=[good])
print('5c CLAIM FAKE INPUT AMOUNT accepted?', st.spend(tx), 'issued',st.issued,'utxo total',sum(x.amount for x in st.utxos.values()))
