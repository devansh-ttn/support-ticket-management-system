#!/usr/bin/env bash
# UserPromptSubmit hook: append each user prompt to agent-prompts/<phase doc name>.md,
# e.g. agent-prompts/phase-01-database-migrations.md (named after docs/phases/phase-NN-*.md).
# The phase comes from the git branch name (phase-<n>-...); otherwise agent-prompts/unphased.md.
# Prompts are committed text: never paste secrets into a prompt.
command -v jq >/dev/null || exit 0
cd "${CLAUDE_PROJECT_DIR:-.}" || exit 0

prompt=$(jq -r '.prompt // empty')
# Drop IDE context tags the editor injects, then blank-only prompts.
prompt=$(printf '%s\n' "$prompt" | sed -E 's/<ide_[a-z_]+>.*<\/ide_[a-z_]+>//' | sed '/./,$!d')
[ -n "${prompt//[[:space:]]/}" ] || exit 0

branch=$(git rev-parse --abbrev-ref HEAD 2>/dev/null)
if [[ "$branch" =~ phase-0*([0-9]+) ]]; then
  num=$(printf '%02d' "${BASH_REMATCH[1]}")
  doc=$(ls docs/phases/phase-"$num"-*.md 2>/dev/null | head -n 1)
  file="agent-prompts/$(basename "${doc:-phase-$num.md}")"
else
  file="agent-prompts/unphased.md"
fi

mkdir -p agent-prompts
[ -s "$file" ] || printf '# Prompt log: %s\n\n' "$(basename "$file" .md)" >> "$file"
{
  printf '## %s (`%s`)\n\n' "$(date '+%Y-%m-%d %H:%M')" "${branch:-no-branch}"
  printf '%s\n' "$prompt" | sed 's/^/> /'
  printf '\n'
} >> "$file"
exit 0
