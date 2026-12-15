"""Toy PQ signature stand-in for v0.2: a real Schnorr scheme over P-256.

This is NOT post-quantum. It exists for one purpose only: verification needs
nothing but the public key, and the public key is the discrete-log binding of
the secret. A wrong secret with the right public key fails — the property
v0.1's HMAC stand-in lacked. Deterministic signing (RFC6979-style HMAC-DRBG
nonce) so tests are reproducible. Stdlib only.
"""
import hashlib, hmac, random

def H(b: bytes) -> bytes:
    return hashlib.sha256(b).digest()

# NIST P-256 parameters
_p = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
_a = _p - 3
_b = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
Gx = 0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296
Gy = 0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5
G = (Gx, Gy)
_n = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551

def _add(P, Q):
    if P is None: return Q
    if Q is None: return P
    x1, y1 = P; x2, y2 = Q
    if x1 == x2 and (y1 + y2) % _p == 0: return None
    if P == Q:
        lam = (3 * x1 * x1 + _a) * pow(2 * y1, -1, _p) % _p
    else:
        lam = (y2 - y1) * pow(x2 - x1, -1, _p) % _p
    x3 = (lam * lam - x1 - x2) % _p
    y3 = (lam * (x1 - x3) - y1) % _p
    return (x3, y3)

def _mul(k, P):
    R = None; Q = P
    while k:
        if k & 1: R = _add(R, Q)
        Q = _add(Q, Q); k >>= 1
    return R

def _enc(P) -> bytes:
    x, y = P
    return x.to_bytes(32, 'big') + y.to_bytes(32, 'big')

def _dec(b: bytes):
    if len(b) != 64: return None
    x = int.from_bytes(b[:32], 'big'); y = int.from_bytes(b[32:], 'big')
    if not (0 <= x < _p and 0 <= y < _p): return None
    if (y * y - (x ** 3 + _a * x + _b)) % _p != 0: return None
    return (x, y)

def pq_keypair(rng: random.Random):
    """Returns (secret_scalar_bytes32, verification_key64). vk IS x*G."""
    sk = (int.from_bytes(rng.randbytes(32), 'big') % (_n - 1)) + 1
    return sk.to_bytes(32, 'big'), _enc(_mul(sk, G))

def _nonce(sk_int: int, msg: bytes) -> int:
    # deterministic nonce: HMAC(sk, msg || counter)
    ctr = 0
    while True:
        material = hmac.new(sk_int.to_bytes(32, 'big'), b'toypq-nonce' + msg + ctr.to_bytes(4, 'big'), hashlib.sha256).digest()
        k = int.from_bytes(material, 'big') % (_n - 1) + 1
        return k

def pq_sign(sk: bytes, msg: bytes) -> bytes:
    """Schnorr sign. Sig = (R_enc64 || s32)."""
    d = int.from_bytes(sk, 'big')
    if not (1 <= d < _n): raise ValueError('invalid PQ secret scalar')
    k = _nonce(d, msg)
    R = _mul(k, G)
    vk = _enc(_mul(d, G))
    e = int.from_bytes(H(b'toypq-chal' + vk + _enc(R) + msg), 'big') % _n
    s = (k + e * d) % _n
    return _enc(R) + s.to_bytes(32, 'big')

def pq_verify(vk: bytes, msg: bytes, sig: bytes) -> bool:
    """Verify with PUBLIC KEY ONLY. No secret material is accepted here."""
    Q = _dec(vk)
    if Q is None or len(sig) != 96: return False
    R = _dec(sig[:64]); s = int.from_bytes(sig[64:], 'big')
    if R is None or not (0 <= s < _n): return False
    e = int.from_bytes(H(b'toypq-chal' + vk + sig[:64] + msg), 'big') % _n
    # check s*G == R + e*Q
    return _add(R, _mul(e, Q)) == _mul(s, G)
