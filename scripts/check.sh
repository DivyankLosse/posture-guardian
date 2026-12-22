#!/bin/bash
# Everything that has to pass before work counts as done.
# Needs an interpreter with requirements.txt installed: $PYTHON, else
# ./.venv, else python3.
cd "$(dirname "$0")/.." || exit 1
if [ -z "$PYTHON" ]; then
  if [ -x .venv/bin/python ]; then PYTHON=.venv/bin/python; else PYTHON=python3; fi
fi
export QT_QPA_PLATFORM=offscreen

failed=""
check() {
  name="$1"; shift
  echo "== $name"
  "$@" || failed="$failed $name"
}

# The whole suite as one command, per CLAUDE.md.
check tests "$PYTHON" -m pytest -q common/tests client/tests yoga/tests tests
check engine "$PYTHON" apps/engine/acceptance/check_engine.py
check camera "$PYTHON" apps/engine/acceptance/check_camera.py
check compile "$PYTHON" -m compileall -q align client common poise src yoga

if [ -n "$failed" ]; then
  echo "FAILED:$failed"
  exit 1
fi
echo "All checks passed"
