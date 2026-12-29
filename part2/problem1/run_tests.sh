#!/bin/sh
# Runs each group of tests side by side. Usage: sh run_tests.sh
cd "$(dirname "$0")" || exit 1
PY="$(pwd)/../../.venv/bin/python"; export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
logs=$(mktemp -d); pids=""; bad=0
for group in $(grep -ho "^class [A-Za-z]*(.*Test" tests/test_*.py -H | sed "s/tests.\(test_[a-z_]*\).py:class \([A-Za-z]*\)(.*/\1.\2/"); do
  "$PY" -m unittest -v "tests.$group" > "$logs/$group" 2>&1 & pids="$pids $!"
done
for pid in $pids; do wait "$pid" || bad=1; done
cat "$logs"/*; echo; echo "tests run: $(cat "$logs"/* | grep -c "\.\.\. ")"; rm -r "$logs"
[ $bad = 0 ] && echo "ALL TEST GROUPS PASSED" || echo "SOME TESTS FAILED"
exit $bad
