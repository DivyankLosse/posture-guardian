#!/bin/bash
# Runs when Claude wants to stop. Exit 0 = it can stop. Exit 2 = back to work.
input=$(cat)
cd "$CLAUDE_PROJECT_DIR" || exit 1

field() { printf '%s' "$input" | grep -o "\"$1\" *: *\"[^\"]*\"" | head -n 1 | sed 's/.*"\([^"]*\)"$/\1/'; }
session=$(field session_id)
tries="${TMPDIR:-/tmp}/claude-check-${session:-none}.tries"
log="${TMPDIR:-/tmp}/claude-check-${session:-none}.log"

# A new message from you starts the count again
printf '%s' "$input" | grep -q '"stop_hook_active" *: *true' || rm -f "$tries"

# In a git repo, skip the checks if nothing changed since they last passed
now=""
if passed=$(git rev-parse --absolute-git-dir 2>/dev/null); then
  passed="$passed/claude-check-passed"
  now=$({ git rev-parse HEAD; git diff HEAD
          git ls-files -o --exclude-standard | while IFS= read -r f; do cksum "$f"; done
        } 2>/dev/null | cksum)
  [ -f "$passed" ] && [ "$now" = "$(cat "$passed")" ] && exit 0
fi

# The checks pass, so Claude can stop
if bash scripts/check.sh > "$log" 2>&1 < /dev/null; then
  [ -n "$now" ] && printf '%s\n' "$now" > "$passed"
  rm -f "$tries" "$log"
  exit 0
fi

# No Python with the test tools in this folder: the checks cannot run at all,
# so say so instead of sending Claude back to fix something it cannot
if grep -q "No module named pytest" "$log"; then
  rm -f "$tries" "$log"
  echo '{"systemMessage": "Checks did not run: no Python with requirements.txt here. Create .venv (see scripts/check.sh) or set PYTHON."}'
  exit 0
fi

# Sent back and changed nothing since, or sent back three times: let Claude
# stop, because it's stuck or has a question, and warn the person
last=$(tail -n 1 "$tries" 2>/dev/null)
echo "$now" >> "$tries"
if { [ -n "$now" ] && [ "$now" = "$last" ]; } || [ "$(wc -l < "$tries")" -gt 3 ]; then
  rm -f "$tries"
  echo '{"systemMessage": "The checks still fail, so the work is not done yet. Read what Claude said last."}'
  exit 0
fi

# Otherwise show Claude what failed
{
  echo "Not done yet. scripts/check.sh failed:"
  tail -n 60 "$log"
  echo "Fix the cause, not the check. If a check is wrong or you can't reach something, say so."
} >&2
echo "Checks failed"
exit 2
