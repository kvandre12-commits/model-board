"""v0.2 cost model with evidence classes (correction 7).

Every number now carries its epistemic class:
  MEASURED   — timed on this device with the toy code (labelled toy).
  ARITHMETIC — pure arithmetic over published parameter sizes (no timing claim).
  SIMULATED  — stochastic model output (races.py); probabilities are assumptions.
  PUBLISHED  — cited literature values (verify times); not re-measured here.

Blockspace arithmetic: segwit-style weight = 4*base + witness, 4,000,000 WU
blocks, one input per tx (pessimistic base overhead).
"""
import json, time, hashlib

BLOCK_WU = 4_000_000
BLOCKS_PER_YEAR = 52_560

SCHEMES = {  # sig, vk bytes — PUBLISHED parameter sets
    'ML-DSA-44':   (2420, 1312), 'ML-DSA-65':   (3309, 1952), 'ML-DSA-87':   (4627, 2592),
    'FN-DSA-512':  (666, 897),   'FN-DSA-1024': (1280, 1793),
    'SLH-DSA-128s': (7856, 32),  'SLH-DSA-128f': (17088, 32),
    'SLH-DSA-192s': (16224, 48), 'SLH-DSA-256s': (29792, 64), 'SLH-DSA-256f': (49856, 64),
    'ECDSA (legacy, for scale)': (71, 33), 'Schnorr (legacy, for scale)': (64, 32),
}

def tx_weight(sig, vk):
    witness = 1 + 1 + sig + (1 if vk < 253 else 3) + vk
    return 4 * 10 + witness

def migration_report(n_utxos, exposed_share, scheme):
    sig, vk = SCHEMES[scheme]
    w_per = tx_weight(sig, vk)
    blocks = w_per * n_utxos / BLOCK_WU
    return {
        'evidence_class': 'ARITHMETIC over PUBLISHED sizes',
        'scheme': scheme, 'sig_B': sig, 'vk_B': vk,
        'weight_per_input': w_per, 'inputs_per_block': BLOCK_WU // w_per,
        'blocks_for_n': round(blocks, 1),
        'years_at_full_blocks': round(blocks / BLOCKS_PER_YEAR, 3),
        'exposed_inputs': int(n_utxos * exposed_share),
        'blocks_exposed_only': round(blocks * exposed_share, 1),
    }

def measure_toy_break_us(n=200):
    """MEASURED (toy): PBKDF2x2000 'break' cost on this device. NOT a
    prediction about any real ECDLP solver."""
    t0 = time.perf_counter()
    for _ in range(n):
        hashlib.pbkdf2_hmac('sha256', b'x' * 32, b'salt', 2000, dklen=32)
    return (time.perf_counter() - t0) / n * 1e6

PUBLISHED_VERIFY_US = {  # rough literature ranges, NOT measured here
    'ML-DSA-44 verify': 60, 'FN-DSA-512 verify': 90,
    'SLH-DSA-128s verify': 150, 'SLH-DSA-128f verify': 80, 'ECDSA verify (real)': 65,
}

if __name__ == '__main__':
    print(json.dumps(migration_report(100_000, 0.35, 'ML-DSA-44'), indent=2))
    print(f"MEASURED toy-break: {measure_toy_break_us():.0f} us/op (toy only)")
