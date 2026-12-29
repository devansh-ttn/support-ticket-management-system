---
name: refactoring
description: Safely restructure existing code without changing behaviour. Use when asked to clean up, simplify, extract or rename code in this repo.
---

# Refactoring

1. Confirm the goal and its boundary. Refactor only what was asked, never mix in feature or behaviour changes.
2. Ensure tests cover the code first. If they don't, add characterization tests before changing anything.
3. Run the tests to get a green baseline.
4. Make small, behaviour-preserving steps, re-running tests after each. Preserve public API shapes, the response envelope and migration history.
5. Keep layer direction (routers -> services -> repositories -> models). Prefer reusing existing helpers over new abstractions.
6. Run lint (`./scripts/lint.sh`) and the full relevant tests. The diff should show moved/simplified code only.
7. Don't touch applied migrations. Don't reformat unrelated files.
