---
name: log-prompts
description: Record this session's key prompts and outcomes in agent-prompts/. Use after finishing a phase, before a PR, or when asked to log prompts.
---

# Log prompts

Log only meaningful prompts. There is no hook that records every turn: this skill is the only way entries are written.

1. Read `agent-prompts/README.md` and the latest entry number in the target file (`agent-prompts/<phase doc name>.md`, e.g. `phase-02-authentication.md`).
2. Review this conversation and pick the 3–8 most meaningful prompts. Keep a prompt only if it did one of these:
   - planned or implemented a phase or significant feature;
   - corrected, redirected or rejected the AI's output;
   - debugged a real failure (error, failing test, bad behaviour);
   - made a decision (deviation from the docs, scope, trade-off).
3. Skip: "yes", "save", "commit", "push", `/log-prompts` itself, repeats, questions answered in one line, and pasted logs or stack traces on their own. Fold a trivial approval into the entry it approves (for example, the PR entry).
4. Merge related prompts into one entry. Do not add an entry whose Changed and Rejected are both empty unless it records a decision.
5. For each, append:

   ## P<n> — <short title>
   **Prompt (summary):** > ...
   **AI response:** - bullets of what was delivered
   **Accepted:** ...
   **Changed:** ... (what I edited after review)
   **Rejected:** ... (what I declined and why)
   **Why:** one line on the lesson or decision

6. Put each entry in the right phase file and update the index table in `agent-prompts/README.md` if you add a new file.
7. Redact secrets and personal data. Show me the entries before saving.
