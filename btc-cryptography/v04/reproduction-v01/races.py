"""Theorem-6 race model: post-break, pre-sunset legacy spend.
Owner broadcasts at t=0 revealing pubkey. Attacker observes, needs `solve_s`
seconds to derive d, then races on fee. Owner confirmed after `confirm_s`
unless attacker's tx lands first. Sweep salvage window = solve_s - confirm_s
must be > 0 AND owner pays a winning fee. Probabilistic, never guaranteed."""
import random
from benchmarks import SCHEMES

def race_outcome(solve_s, confirm_s=600, fee_race_win=0.5, trials=10000, seed=7):
    rng = random.Random(seed)
    wins = 0
    for _ in range(trials):
        # attacker transaction lands solve_s after owner's broadcast if it wins fee race
        atk_time = solve_s + rng.uniform(0, 120)
        own_time = confirm_s * rng.uniform(0.7, 1.3)
        if own_time < atk_time and rng.random() < fee_race_win + 0.3:  # head start helps
            wins += 1
    return wins / trials

if __name__ == "__main__":
    for solve_s in [30, 120, 300, 600, 1800, 3600]:
        p = race_outcome(solve_s)
        print(f"solve={solve_s:>5}s  owner-win prob ~ {p:.2f}  salvage_window={solve_s-600:+.0f}s")
    print("As solve_s -> 0 (instant break), owner win -> ~0. Race is a lottery, not a guarantee.")
