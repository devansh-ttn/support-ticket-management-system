---
name: log-prompts
description: Record this session's key prompts and outcomes in agent-prompts/. Use after finishing a phase, before a PR, or when asked to log prompts.
---

# Log prompts

1. Read `agent-prompts/README.md` and the latest entry number in the target file.
2. Review this conversation. Pick the 3–8 most meaningful prompts
   (planning, corrections, rejections, debugging), not every turn.
3. For each, append:

   ## P<n> — <short title>
   **Prompt (summary):** > ...
   **AI response:** - bullets of what was delivered
   **Accepted:** ...
   **Changed:** ... (what I edited after review)
   **Rejected:** ... (what I declined and why)
   **Why:** one line on the lesson or decision

4. Put each entry in the right activity file and update the index table in
   `agent-prompts/README.md` if you add a new file.
5. Redact secrets. Show me the entries before saving.