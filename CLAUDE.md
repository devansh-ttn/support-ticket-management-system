## Prompt logging
After completing each phase or significant task, append an entry to the matching
file in `agent-prompts/` using the format in `agent-prompts/README.md`:
Prompt (summary) → AI response → Accepted → Changed → Rejected → Why.
- Number entries sequentially (P1, P2, ...).
- Be honest: record what I corrected or rejected, not only what worked.
- Never include secrets, tokens, or personal data.
- Group by activity (planning, tooling, implementation, UI, testing, git/PR).