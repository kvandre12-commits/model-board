#!/bin/sh
set -eu
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
echo "== integrity =="
if ! sha256sum -c MANIFEST.sha256 > manifest_check.log 2>&1; then
  echo "FAIL: manifest mismatch:"; cat manifest_check.log; exit 1
fi
echo "MANIFEST OK ($(wc -l < MANIFEST.sha256) files)"
echo "== fail-closed harness =="
python3 run_all_v04.py
echo "DONE. Expected: 33/0 + 7/0 deterministic; BMv04 counts exact; v0.1 falsifications preserved."
