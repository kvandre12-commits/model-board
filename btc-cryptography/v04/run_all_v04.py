"""Fail-closed v0.4 harness. Exact counts, determinism x2, v0.1 preserved.
Note: historical auxiliaries (test_agility.py, brokenmind_v02/v03 scripts)
import ecdsa_d from chain and now fail loudly under v0.4 — by design
(fail-closed import breakage, not silent wrong behavior). They are part
of the preserved historical record, not the maintained v0.4 suites.
"""
import subprocess, sys, pathlib

HERE = pathlib.Path(__file__).resolve().parent
EXPECT = {
    'test_agility_v03.py': ('33 passed, 0 failed', 0),
    'test_agility_v04.py': ('7 passed, 0 failed', 0),
    'brokenmind_v04_attacks.py': ('BLOCKED', 17),  # measured: 17 BLOCKED + OK-ACCEPTED/introspection lines (correct behavior)
}

def run(script):
    p = subprocess.run([sys.executable, str(HERE / script)],
                       capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout + p.stderr

def main():
    failures = []
    for script, (needle, want) in EXPECT.items():
        outs = []
        for trial in (1, 2):
            rc, out = run(script); outs.append(out)
            if rc != 0: failures.append(f'{script} trial{trial} exit={rc}')
            if needle == 'BLOCKED':
                n = sum(1 for ln in out.splitlines() if ln.startswith('RESULT') and ' BLOCKED' in ln)
                if n != want: failures.append(f'{script} trial{trial} BLOCKED {n} != {want}')
            elif needle not in out:
                failures.append(f'{script} trial{trial} missing "{needle}"')
        if outs[0] != outs[1]: failures.append(f'{script} NON-DETERMINISTIC')
        else: print(f'OK {script}: exact + deterministic')
    repro = HERE.parent / 'reproduction-v01' / 'repro_review_counterexamples.py'
    if repro.exists():
        p = subprocess.run([sys.executable, str(repro)], capture_output=True, text=True,
                           timeout=180, cwd=str(HERE.parent))
        falsified = p.stdout.count('accepted? True') + p.stdout.count('accepted=True')
        if falsified < 5: failures.append(f'v0.1 preservation weakened: {falsified}')
        else: print(f'OK v0.1 reproduction preserved ({falsified} falsifying lines)')
    if failures:
        print('FAIL-CLOSED FAILURES:'); [print(' -', f) for f in failures]; sys.exit(1)
    print('ALL V0.4 HARNESS CHECKS PASSED')

if __name__ == '__main__':
    main()
