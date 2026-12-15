"""Temporal parameters, single source of truth (R9).

Consensus-visible boundaries:
  H_ACT        agile P outputs/spends valid from this height.
  H_REG_CUTOFF last height a commitment may be mined.
  BURIAL       confirmations before a mined commitment is effective.
  H_S          sunset height.

Adversary-only parameter (never imported by chain.py/rules.py):
  T_BREAK      height at which the simulated break becomes available to
               the attacker view. Consensus rules cannot read it — that
               asymmetry IS Theorem 3, made executable.
"""
from rules import H_ACT, H_REG_CUTOFF, BURIAL, H_S

PARAMETERS = {
    'H_ACT': H_ACT,
    'H_REG_CUTOFF': H_REG_CUTOFF,
    'BURIAL': BURIAL,
    'H_S': H_S,
}

# effectiveness deadline for the latest-mined valid commitment
def latest_effective_height():
    return H_REG_CUTOFF + BURIAL

assert latest_effective_height() < H_S, 'design invariant: all valid registrations effective before sunset'
assert H_ACT < H_REG_CUTOFF < H_S
