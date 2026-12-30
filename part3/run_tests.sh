#!/bin/sh
# Runs every group of tests, four at a time. No AI, no internet, no cost.
cd "$(dirname "$0")" || exit 1
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
grep -H "^class .*TestCase" tests/test_*.py | sed 's|/|.|; s|\.py:class |.|; s|(.*||' |
    xargs -P 4 -I {} "${PYTHON:-../.venv/bin/python}" -W ignore::ResourceWarning -m unittest {}
