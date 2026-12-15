"""v0.3 chain model.

Changes from v0.2 (see CORRECTIONS_V03.md):
- Explicit temporal parameters (rules.py): H_ACT (agile outputs active),
  H_REG_CUTOFF (last height at which a commitment may be *mined*),
  BURIAL (required confirmations before a mined commitment is effective),
  H_S (sunset), and an adversary break height T_BREAK that lives ONLY in
  the attacker-view model (adversary.py), never in consensus state.
- Registration validity (R8): an OP_RETURN commitment activates only if
  (a) the leaf binds (scheme, vk-commitment, outpoint, mined height),
  (b) the legacy signature verifies under the canonical coin pubkey,
  (c) the replacement PQ key proves possession by signing the commitment
      txid, and (d) the marker txid is H(b'commit'+leaf).
  Malformed/unclaimable registrations are skipped and NEVER freeze a coin.
- Conflicting registrations (R11): canonical order is (height, tx order);
  the first VALID registration wins; later ones for the same outpoint are
  recorded as conflicts but do not displace it. With no prior valid
  registration, a later valid one is effective.
- Reorganizations (R12): the state is a branch. set_tip() deterministically
  rolls back to a snapshot at the fork point and replays the competing
  branch's blocks. Registration/claim eligibility are always evaluated
  against the CURRENT canonical branch only.
- Attacker-visible information (R10) is a separate view (adversary.py);
  tests that simulate post-break signing pass through adversary.py's
  explicit reveal/break functions.
"""
import hashlib, hmac, random

def H(b: bytes) -> bytes: return hashlib.sha256(b).digest()
def H2(b: bytes) -> bytes: return H(H(b))

def pubkey_from_seed(seed: bytes) -> bytes:
    return H(b'pubkey' + seed)

# v0.4: legacy toy primitives (ecdsa_d break oracle, legacy_sign,
# legacy_verify) moved to crypto_toy.py — audit finding #4. chain.py
# imports ONLY the verify function. Honest boundary (BM v0.4 pass): in a
# single Python process the oracle remains reachable via
# legacy_verify.__globals__/sys.modules introspection — but it is a public
# PBKDF2 formula recomputable with hashlib alone, so it grants no added
# capability; the separation claim is about source structure and import
# graph, not in-process secrecy (impossible for open toy code).
from crypto_toy import legacy_verify

from pq_toy import pq_keypair, pq_sign, pq_verify, _enc as _pq_enc

class UTXO:
    __slots__ = ('txid', 'vout', 'amount', 'kind', 'pubkey', 'pq_commit', 'pq_vk')
    def __init__(self, txid, vout, amount, kind, pubkey=None, pq_commit=None, pq_vk=None):
        self.txid, self.vout, self.amount, self.kind = txid, vout, amount, kind
        self.pubkey, self.pq_commit, self.pq_vk = pubkey, pq_commit, pq_vk
    @property
    def outpoint(self): return (self.txid, self.vout)
    def clone(self):
        return UTXO(self.txid, self.vout, self.amount, self.kind,
                    self.pubkey, self.pq_commit, self.pq_vk)

def _lp(b: bytes) -> bytes:
    return len(b).to_bytes(4, 'big') + b

def _fieldbytes(b) -> bytes:
    return b'' if b is None else (b if isinstance(b, bytes) else str(b).encode())

def canonical_tx_bytes(inputs, outputs) -> bytes:
    parts = [b'TXv3']
    for op in inputs:
        parts.append(b'I' + _lp(str(op[0]).encode()) + _lp(str(op[1]).encode()))
    for o in outputs:
        parts.append(b'O' + _lp(str(o.kind).encode()) + _lp(str(o.amount).encode())
                     + _lp(_fieldbytes(o.pubkey)) + _lp(_fieldbytes(o.pq_commit))
                     + _lp(_fieldbytes(o.pq_vk)))
    return b''.join(parts)

def compute_txid(inputs, outputs) -> str:
    return H(canonical_tx_bytes(inputs, outputs)).hex()[:16]

class Tx:
    __slots__ = ('inputs', 'outputs', 'witnesses', 'txid', 'fee_hint')
    def __init__(self, inputs, outputs, witnesses, fee_hint=0):
        self.inputs, self.outputs, self.witnesses = list(inputs), list(outputs), list(witnesses)
        self.fee_hint = fee_hint
        self.txid = compute_txid(self.inputs, self.outputs)

def merkle_root(leaves):
    lvl = list(leaves)
    if not lvl: return b'\x00' * 32
    while len(lvl) > 1:
        if len(lvl) % 2: lvl.append(lvl[-1])
        lvl = [H2(lvl[i] + lvl[i+1]) for i in range(0, len(lvl), 2)]
    return lvl[0]

def merkle_path(leaves, idx):
    lvl, path = list(leaves), []
    while len(lvl) > 1:
        if len(lvl) % 2: lvl.append(lvl[-1])
        path.append(('R', lvl[idx+1]) if idx % 2 == 0 else ('L', lvl[idx-1]))
        lvl = [H2(lvl[i] + lvl[i+1]) for i in range(0, len(lvl), 2)]
        idx //= 2
    return path

def merkle_verify(leaf, path, root) -> bool:
    cur = leaf
    for side, sib in path:
        cur = H2(cur + sib) if side == 'R' else H2(sib + cur)
    return hmac.compare_digest(cur, root)

class Block:
    __slots__ = ('height', 'txs', 'root', 'prev', 'hash', 'leaves')
    def __init__(self, height, txs, prev_hash):
        self.height, self.txs, self.prev = height, txs, prev_hash
        self.leaves = [bytes.fromhex(t.txid.ljust(64, '0')[:64]) for t in txs] or [b'\x00'*32]
        self.root = merkle_root(self.leaves)
        self.hash = H(b'hdr' + prev_hash.encode() + self.root + str(height).encode()).hex()[:16]

VALID_KINDS = {'P2PK', 'P2PKH', 'P2TR', 'P'}

class ChainState:
    """A single canonical branch plus per-height snapshots for reorgs."""
    def __init__(self, genesis_utxos=()):
        self.utxos = {}
        self.exposed = set()
        self.commitments = {}       # outpoint -> (leaf, legacy_sig, pq_pop_sig, commit_height)
        self.conflicts = []         # (outpoint, leaf, height, txid) losing registrations
        self.headers = []
        self.height = 0
        self.issued = 0
        self.burned_fees = 0
        self._snapshots = {}
        self._snapshots[0] = self._snapshot()
        for u in genesis_utxos:
            self.add_genesis(u)
        self._snapshots[0] = self._snapshot()

    def _snapshot(self):
        return (dict(self.utxos), set(self.exposed), dict(self.commitments),
                list(self.conflicts), list(self.headers), self.height,
                self.issued, self.burned_fees)

    def _restore(self, snap):
        (self.utxos, self.exposed, self.commitments, self.conflicts,
         self.headers, self.height, self.issued, self.burned_fees) = snap

    def set_tip(self, fork_height, new_block_txs_list):
        """Deterministic reorg: roll back to snapshot before fork_height,
        then apply new_block_txs_list (one tx-list per block)."""
        self._snapshots[self.height] = self._snapshot()  # BMv3: tip snapshot exists
        if fork_height not in self._snapshots:
            raise ValueError(f'no snapshot at fork height {fork_height}')
        self._snapshots = {h: s for h, s in self._snapshots.items() if h <= fork_height}
        self._restore(self._snapshots[fork_height])
        self._snapshots[fork_height] = self._snapshot()
        for txs in new_block_txs_list:
            self.mine_block(txs)
        self._assert_invariants('reorg')

    def add_genesis(self, u: UTXO):
        if type(u.amount) is not int or u.amount <= 0: raise ValueError('genesis amount must be positive int')
        assert u.kind in VALID_KINDS, f'invalid genesis kind {u.kind}'
        assert u.outpoint not in self.utxos, 'duplicate genesis outpoint'
        self.utxos[u.outpoint] = u.clone()
        self.issued += u.amount
        self._assert_invariants('genesis')
        self._snapshots[self.height] = self._snapshot()

    def header_at(self, h):
        return self.headers[h] if type(h) is int and 0 <= h < len(self.headers) else None

    def reveal(self, pubkey):
        if pubkey: self.exposed.add(pubkey)

    def coin_class(self, u: UTXO) -> str:
        if u.kind == 'P': return 'P'
        if u.kind == 'P2PK': return 'E'
        if u.kind == 'P2PKH': return 'E' if u.pubkey in self.exposed else 'U'
        if u.kind == 'P2TR': return 'E'
        return 'U'

    def _assert_invariants(self, where):
        total = sum(u.amount for u in self.utxos.values())
        assert total + self.burned_fees == self.issued, \
            f'INVARIANT conservation violated at {where}: utxo={total} fees={self.burned_fees} issued={self.issued}'
        assert all(type(u.amount) is int and u.amount > 0 for u in self.utxos.values()), f'INVARIANT amounts at {where}'
        assert all(u.kind in VALID_KINDS for u in self.utxos.values()), f'INVARIANT kinds at {where}'

    def _structural_ok(self, tx):
        if not isinstance(tx.inputs, list) or not isinstance(tx.witnesses, list) or not isinstance(tx.outputs, list):
            return False
        if len(tx.inputs) == 0 or len(tx.outputs) == 0:
            return False
        if len(tx.witnesses) != len(tx.inputs):
            return False
        for op in tx.inputs:
            if not (isinstance(op, tuple) and len(op) == 2): return False
            if not isinstance(op[0], str) or type(op[1]) is not int or op[1] < 0: return False
        if len(set(tx.inputs)) != len(tx.inputs):
            return False
        for w in tx.witnesses:
            if not isinstance(w, dict) or not isinstance(w.get('type'), str): return False
            if 'sig' in w and not isinstance(w['sig'], bytes): return False
            if w['type'] == 'claim':
                if len(tx.inputs) != 1: return False
                if not isinstance(w.get('vk'), str): return False
                if not isinstance(w.get('leaf'), bytes): return False
                if type(w.get('commit_tx_height')) is not int: return False
                sid = w.get('scheme_id', 1)
                if type(sid) is not int or not (0 <= sid <= 255): return False
                mp = w.get('merkle_path')
                if not isinstance(mp, list): return False
                for step in mp:
                    if not (isinstance(step, tuple) and len(step) == 2 and step[0] in ('L', 'R') and isinstance(step[1], bytes)): return False
        for o in tx.outputs:
            if not isinstance(o.kind, str) or o.kind not in VALID_KINDS: return False
            if type(o.amount) is not int or o.amount <= 0: return False
            if o.kind == 'P':
                from rules import H_ACT
                if self.height < H_ACT: return False  # BMv3: no P-output creation pre-activation
                if not (isinstance(o.pq_commit, bytes) and len(o.pq_commit) == 32): return False
            if o.kind in ('P2PK', 'P2PKH', 'P2TR') and not (isinstance(o.pubkey, bytes) and len(o.pubkey) > 0): return False
            if o.pq_vk is not None and not isinstance(o.pq_vk, str): return False
            if o.pubkey is not None and not isinstance(o.pubkey, bytes): return False
            if isinstance(o.pq_vk, str) and '|' in o.pq_vk: return False
        try:
            if compute_txid(tx.inputs, tx.outputs) != tx.txid: return False
        except Exception:
            return False
        new_ops = {(tx.txid, j) for j in range(len(tx.outputs))}
        if new_ops & set(self.utxos.keys()): return False
        if new_ops & set(tx.inputs): return False
        return True

    def spend(self, tx: Tx) -> bool:
        snap = self._snapshot()
        try:
            from rules import authorize
            if not self._structural_ok(tx):
                return False
            if any(op not in self.utxos for op in tx.inputs):
                return False
            in_total = sum(self.utxos[op].amount for op in tx.inputs)
            out_total = sum(o.amount for o in tx.outputs)
            fee = in_total - out_total
            if fee < 0: return False
            if tx.fee_hint not in (None, 0, fee): return False
            for op, w in zip(tx.inputs, tx.witnesses):
                if not authorize(self, tx, self.utxos[op], w):
                    return False
            for op in tx.inputs:
                u = self.utxos.pop(op)
                if u.pubkey: self.exposed.add(u.pubkey)
                self.commitments.pop(op, None)  # BMv3: no ghost commitments for spent coins
            self.burned_fees += fee
            for j, o in enumerate(tx.outputs):
                no = o.clone(); no.txid, no.vout = tx.txid, j
                self.utxos[no.outpoint] = no
            self._assert_invariants('spend')
            return True
        except Exception:
            self._restore(snap)
            return False

    def _try_register(self, tx):
        """True iff tx is a VALID effective registration. Malformed or
        unclaimable markers return False and NEVER freeze the coin (R8)."""
        from rules import H_REG_CUTOFF
        w = tx.witnesses[0] if isinstance(getattr(tx, 'witnesses', None), list) and len(tx.witnesses) == 1 else None
        if not isinstance(w, dict) or w.get('type') != 'opreturn': return False
        if not isinstance(w.get('leaf'), str) or not isinstance(w.get('target'), list): return False
        if not isinstance(w.get('legacy_sig_commit'), bytes): return False
        if not isinstance(w.get('pq_pop_sig'), bytes): return False
        if not isinstance(w.get('vk'), str): return False
        sid = w.get('scheme_id', 1)
        if type(sid) is not int or not (0 <= sid <= 255): return False  # BMv3: range BEFORE bytes()
        if type(w.get('commit_height')) is not int: return False
        if w['commit_height'] != self.height: return False
        if self.height > H_REG_CUTOFF: return False
        try:
            leaf = bytes.fromhex(w['leaf']); target = tuple(w['target']); vk = bytes.fromhex(w['vk'])
        except Exception:
            return False
        if len(target) != 2 or not isinstance(target[0], str) or type(target[1]) is not int: return False
        if tx.txid != H(b'commit' + leaf).hex()[:16]: return False
        coin = self.utxos.get(target)
        if coin is None or not coin.pubkey: return False
        if commitment_leaf(sid, vk, target, self.height) != leaf: return False
        if not legacy_verify(coin.pubkey, leaf, w['legacy_sig_commit']): return False
        if not pq_verify(vk, tx.txid.encode(), w['pq_pop_sig']): return False
        if target in self.commitments:
            self.conflicts.append((target, leaf, self.height, tx.txid))
            return False
        self.commitments[target] = (leaf, w['legacy_sig_commit'], w['pq_pop_sig'], self.height)
        return True

    def mine_block(self, txs):
        self._snapshots[self.height] = self._snapshot()
        snap = self._snapshot()
        try:
            applied = []
            for tx in txs:
                try:
                    n_in = len(tx.inputs)
                except Exception:
                    continue
                if n_in == 0:
                    if self._try_register(tx):
                        applied.append(tx)
                    continue
                if self.spend(tx):
                    applied.append(tx)
            prev = self.headers[-1].hash if self.headers else '0' * 16
            blk = Block(self.height, applied, prev)
            self.headers.append(blk)
            self.height += 1
            self._assert_invariants('block')
            return applied
        except Exception:
            self._restore(snap)
            raise

def commitment_leaf(scheme_id: int, pq_vk: bytes, outpoint, commit_height: int) -> bytes:
    return H(b'AGILITY-V3' + bytes([scheme_id]) + H(b'pqvk' + pq_vk)
             + outpoint[0].encode() + int(outpoint[1]).to_bytes(8, 'big')
             + int(commit_height).to_bytes(8, 'big'))

def commitment_tx_for_leaf(leaf: bytes, target_outpoint, legacy_sig_commit: bytes,
                           commit_height: int, pq_vk: bytes, pq_pop_sig: bytes, scheme_id: int = 1):
    tx = Tx([], [], [{'type': 'opreturn', 'leaf': leaf.hex(),
                      'target': list(target_outpoint),
                      'legacy_sig_commit': legacy_sig_commit,
                      'pq_pop_sig': pq_pop_sig,
                      'vk': pq_vk.hex(),
                      'scheme_id': scheme_id,
                      'commit_height': commit_height}])
    tx.txid = H(b'commit' + leaf).hex()[:16]
    return tx
