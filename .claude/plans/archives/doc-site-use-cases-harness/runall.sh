#!/usr/bin/env bash
# runall.sh <bin-tag>... — extract every marked fragment, then run gen.sh on each line of runs.txt for each binary.
# Compare two binaries with: diff -r $AUDIT/out-old $AUDIT/out-new -x '*.log'
set -uo pipefail
H=$(cd "$(dirname "$0")" && pwd)
W=$(cd "$H/../../.." && pwd)
: "${AUDIT:?set AUDIT to a scratch dir}" "${BIN:?set BIN to a dir holding swagger-<tag> binaries}"
export AUDIT BIN
cd "$AUDIT" && python3 -I "$H/extract.py" "$W/docs/doc-site/use-cases" >/dev/null
for t in "$@"; do
  rm -rf "out-$t"
  while IFS='|' read -r f suf flags; do
    [ -n "$f" ] || continue
    [ -f "$f" ] || { echo "MISSING $f"; continue; }
    read -ra fl <<< "$flags"
    "$H/gen.sh" "$t" "$f" "$suf" "${fl[@]}" | sed "s/^/$t /" &
    while [ "$(jobs -rp | wc -l)" -ge 8 ]; do wait -n; done
  done < <(for f in examples/*.yaml; do echo "$f|"; done; cat "$H/runs.txt")
done
wait
