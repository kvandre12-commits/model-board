"""Blockspace + validation cost model. Pure arithmetic over published scheme
sizes; no crypto library needed. Weight convention: segwit-style
weight = 4*base_bytes + witness_bytes  (BIP141), block limit 4,000,000 WU.
"""
import json

BLOCK_WU = 4_000_000
BLOCKS_PER_YEAR = 52_560

# (sig_bytes, vk_bytes) — published parameter sets, approximate mid-tier params
SCHEMES = {
    "ML-DSA-44":   (2420, 1312),
    "ML-DSA-65":   (3309, 1952),
    "ML-DSA-87":   (4627, 2592),
    "FN-DSA-512":  (666, 897),
    "FN-DSA-1024": (1280, 1793),
    "SLH-DSA-128s": (7856, 32),
    "SLH-DSA-128f": (17088, 32),
    "SLH-DSA-192s": (16224, 48),
    "SLH-DSA-256s": (29792, 64),
    "SLH-DSA-256f": (49856, 64),
    "ECDSA (legacy, for scale)": (71, 33),
    "Schnorr (legacy, for scale)": (64, 32),
}

def tx_weight(sig, vk, n_inputs_out_overhead=0):
    witness = 1 + 1 + len_sig(sig) + len_varint(vk) + vk
    return 4 * 10 + witness  # toy: minimal base

def len_sig(s): return s
def len_varint(v): return 1 if v < 253 else 3

def migration_report(n_utxos, exposed_share, scheme):
    sig, vk = SCHEMES[scheme]
    w_per = tx_weight(sig, vk)
    # batched: one tx, many inputs — witness per input, one base overhead each tx
    # simple model: one input per tx (pessimistic for base overhead, fine for order-of-magnitude)
    total_wu = w_per * n_utxos
    blocks = total_wu / BLOCK_WU
    return {
        "scheme": scheme, "sig_B": sig, "vk_B": vk,
        "weight_per_input": w_per,
        "inputs_per_block": BLOCK_WU // w_per,
        "blocks_for_n": round(blocks, 1),
        "years_at_full_blocks": round(blocks / BLOCKS_PER_YEAR, 3),
        "exposed_inputs": int(n_utxos * exposed_share),
        "blocks_exposed_only": round(blocks * exposed_share, 1),
    }

def val_cost_model(scheme, verify_us, n_sigs):
    return verify_us * n_sigs / 1e6  # seconds of CPU

if __name__ == "__main__":
    print(json.dumps(migration_report(100_000, 0.35, "ML-DSA-44"), indent=2))
