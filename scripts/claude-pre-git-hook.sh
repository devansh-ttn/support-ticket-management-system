#!/usr/bin/env bash
# Claude Code PreToolUse hook (Bash). Runs lint before `git commit` / `git push`.
# Reads the tool-call JSON on stdin. Exit 2 blocks the command and shows stderr to Claude.
input="$(cat)"
if printf '%s' "$input" | grep -Eq 'git[[:space:]]+(-[^[:space:]]+[[:space:]]+)*(commit|push)\b'; then
  cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0
  if ! out="$(./scripts/lint.sh 2>&1)"; then
    printf '%s\n\nLint failed. Fix the issues before committing or pushing.\n' "$out" >&2
    exit 2
  fi
fi
exit 0
