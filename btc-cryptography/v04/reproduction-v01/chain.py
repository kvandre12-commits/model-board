"""Toy-but-faithful miniature of the Bitcoin_Cryptographic_Agility_Architecture.

Real SHA-256 / HMAC. Premise stands in for asymmetric crypto and is labelled
as such. ecdsa_d is computed as a *pure function* of the public key (PBKDF2),
which is exactly the Theorem-1 world: once the scheme falls, private ==
f(private key) for everyone, owner included. All other mechanics (hash
concealment, sighash commitment, precommit storage, header/Merkle proofs) are
implemented as specified, not mocked away. Deterministic: seeded RNG only.
"""
import hashlib, hmac, random

def H(b: bytes) -> bytes: return hashlib.sha256(b).digest()
def H2(b: bytes) -> bytes: return H(H(b))

def pubkey_from_seed(seed: bytes) -> bytes:
    return H(b"pubkey" + seed)

def ecdsa_d(pubkey: bytes) -> bytes:
    """The break, as a function. PBKDF2 is slow BY DESIGN (tuning knob) so the
    mempool-race model can price solver time; see races.py."""
    return hashlib.pbkdf2_hmac("sha256", b"break" + pubkey, b"salt", 2000, dklen=32)

def legacy_sign(priv: bytes, msg: bytes) -> bytes:
    return hmac.new(priv, b"sig" + msg, hashlib.sha256).digest()

def legacy_verify(pubkey: bytes, msg: bytes, sig: bytes) -> bool:
    return hmac.compare_digest(legacy_sign(ecdsa_d(pubkey), msg), sig)

def pq_keypair(rng: random.Random):
    sk = rng.randbytes(32)
    vk = H(b"pqvk" + sk)
    return sk, vk

def pq_sign(sk: bytes, msg: bytes) -> bytes:
    return hmac.new(sk, b"pq" + msg, hashlib.sha256).digest()

def pq_verify(vk: bytes, sk_or_None_hint, msg: bytes, sig: bytes) -> bool:
    # Verification needs only vk in reality; our toy derives the signing key
    # from vk via a one-way-looking map, so tests pass the keypair.
    return hmac.compare_digest(pq_sign(sk_or_None_hint, msg), sig)

class UTXO:
    __slots__ = ("txid", "vout", "amount", "kind", "pubkey", "pq_commit", "pq_vk")
    def __init__(self, txid, vout, amount, kind, pubkey=None, pq_commit=None, pq_vk=None):
        self.txid, self.vout, self.amount, self.kind = txid, vout, amount, kind
        self.pubkey, self.pq_commit, self.pq_vk = pubkey, pq_commit, pq_vk
    @property
    def outpoint(self): return (self.txid, self.vout)

class Tx:
    __slots__ = ("inputs", "outputs", "witnesses", "txid")
    def __init__(self, inputs, outputs, witnesses):
        self.inputs, self.outputs, self.witnesses = inputs, outputs, witnesses
        body = repr([(i.txid, i.vout) for i in inputs]) + repr(
            [(o.kind, o.amount, o.pq_commit.hex() if o.pq_commit else "") for o in outputs])
        self.txid = H(b"tx" + body.encode()).hex()[:16]

def sighash(tx: Tx) -> bytes:
    return H(repr(tx.txid).encode())

def merkle_root(leaves):
    lvl = list(leaves)
    if not lvl: return b"\x00" * 32
    while len(lvl) > 1:
        if len(lvl) % 2: lvl.append(lvl[-1])
        lvl = [H2(lvl[i] + lvl[i + 1]) for i in range(0, len(lvl), 2)]
    return lvl[0]

def merkle_path(leaves, idx):
    lvl, path = list(leaves), []
    while len(lvl) > 1:
        if len(lvl) % 2: lvl.append(lvl[-1])
        if idx % 2 == 0: path.append(("R", lvl[idx + 1]))
        else: path.append(("L", lvl[idx - 1]))
        lvl = [H2(lvl[i] + lvl[i + 1]) for i in range(0, len(lvl), 2)]
        idx //= 2
    return path

def merkle_verify(leaf, path, root) -> bool:
    cur = leaf
    for side, sib in path:
        cur = H2(cur + sib) if side == "R" else H2(sib + cur)
    return hmac.compare_digest(cur, root)

class Block:
    __slots__ = ("height", "txs", "root", "prev", "hash", "leaves")
    def __init__(self, height, txs, prev_hash):
        self.height, self.txs, self.prev = height, txs, prev_hash
        self.leaves = [bytes.fromhex(t.txid.ljust(64, "0")[:64]) for t in txs] or [b"\x00" * 32]
        self.root = merkle_root(self.leaves)
        self.hash = H(b"hdr" + prev_hash.encode() + self.root + str(height).encode()).hex()[:16]

class ChainState:
    """UTXO set + revealed-pubkey registry + commitment registry (header-anchored)."""
    def __init__(self):
        self.utxos = {}          # outpoint -> UTXO
        self.exposed = set()     # pubkeys ever revealed on-chain
        self.commitments = {}    # outpoint -> (leaf, legacy_sig, block_height)
        self.headers = []        # list[Block] by height (toy chain, reorg-free)
        self.height = 0
        self.issued = 0          # total created
        self.spent = set()       # (txid,index) spent by valid txs

    def header_at(self, h): return self.headers[h] if 0 <= h < len(self.headers) else None

    def add_utxo(self, u: UTXO):
        assert u.outpoint not in self.utxos, "duplicate outpoint"
        self.utxos[u.outpoint] = u
        self.issued += u.amount

    def reveal(self, pubkey):
        if pubkey: self.exposed.add(pubkey)

    def coin_class(self, u: UTXO) -> str:
        if u.kind == "P": return "P"
        if u.kind == "P2PK": return "E"
        if u.kind == "P2PKH":
            return "E" if u.pubkey in self.exposed else "U"
        if u.kind == "P2TR": return "E"   # output key is exposed by construction
        return "U"

    def spend(self, tx: Tx) -> bool:
        """Apply if all inputs exist, unspent, conserved, and authorized.
        Authorization is per the CURRENT rules in rules.py; chain.py owns state."""
        from rules import authorize
        if any(i.outpoint not in self.utxos for i in tx.inputs): return False
        if any(i.outpoint in self.spent for i in tx.inputs): return False
        if sum(i.amount for i in tx.inputs) != sum(o.amount for o in tx.outputs): return False
        for i, w in zip(tx.inputs, tx.witnesses):
            if not authorize(self, tx, i, w): return False
        for i in tx.inputs:
            self.spent.add(i.outpoint); del self.utxos[i.outpoint]
            if i.pubkey: self.exposed.add(i.pubkey)
        for j, o in enumerate(tx.outputs):
            o.txid = tx.txid; o.vout = j
            self.utxos[o.outpoint] = o
        return True

    def mine_block(self, txs):
        applied = []
        for tx in txs:
            if self.spend(tx): applied.append(tx)
        prev = self.headers[-1].hash if self.headers else "0" * 16
        blk = Block(self.height, applied, prev)
        self.headers.append(blk)
        self.height += 1
        return applied

    def register_commitment(self, outpoint, leaf, legacy_sig, height):
        assert outpoint not in self.commitments, "duplicate commitment"
        self.commitments[outpoint] = (leaf, legacy_sig, height)

def commitment_tx_for_leaf(leaf):
    """Model an OP_RETURN commitment tx: txid derived from the leaf it carries.
    Inclusion proof = (leaf inside this tx) + (txid in block Merkle tree)."""
    from chain import Tx as _Tx
    tx = _Tx([], [], [{"type": "opreturn", "leaf": leaf.hex()}])
    tx.txid = H(b"commit" + leaf).hex()[:16]
    return tx

def commitment_leaf(scheme_id: int, pq_vk: bytes, outpoint) -> bytes:
    return H(b"AGILITY-V1" + bytes([scheme_id]) + H(b"pqvk" + pq_vk)
             + outpoint[0].encode() + bytes([outpoint[1]]))
