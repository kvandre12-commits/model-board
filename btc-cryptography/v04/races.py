"""Theorem-6 race model — SIMULATED evidence class (correction 7).

Probabilities below are outputs of a stochastic MODEL with parameters chosen
by the author (confirmation jitter, fee-race win rate, attacker propagation
delay). They are NOT measurements and NOT predictions. The only claim the
model supports: owner-win probability falls to ~0 when solve-time << confirm
time, and is capped below 1 by the fee race even when solve-time is large.
"""
import random

def race_outcome(solve_s, confirm_s=600, fee_race_win=0.5, trials=10000, seed=7):
    rng = random.Random(seed)
    wins = 0
    for _ in range(trials):
        atk_time = solve_s + rng.uniform(0, 120)
        own_time = confirm_s * rng.uniform(0.7, 1.3)
        if own_time < atk_time and rng.random() < fee_race_win + 0.3:
            wins += 1
    return wins / trials

if __name__ == '__main__':
    print('SIMULATED (model parameters are assumptions, see docstring):')
    for solve_s in [30, 120, 300, 600, 1800, 3600]:
        p = race_outcome(solve_s)
        print(f'solve={solve_s:>5}s  owner-win prob ~ {p:.2f}  salvage_window={solve_s-600:+.0f}s')
