# AI Prompts — Code Review

## Logging Convention
For each review interaction capture: Prompt Text, AI Summary, Findings Accepted/Rejected, Rationale, and links to `code-review-notes.md` / `review-fixes.md`.

---

## Entries

### Entry 0 — 2026-07-24 (Pre-Implementation)
#### Prompt Text
Implicit planning review of artifact completeness and structure compliance.

#### AI Summary
Confirmed required artifacts and directories exist. Noted application source implementation is intentionally pending.

#### Changes Accepted
| Change | Rationale |
|--------|-----------|
| CR-000 informational finding logged | Sets baseline for future reviews |

#### Changes Rejected
| Change | Rationale |
|--------|-----------|
| Fake “all checks passed” review sign-off | No implementation to review yet |

---

### Entry 1 — 2026-07-24 (Final self code review)

#### Prompt Text
Lead Architect & Competency Evaluator mode: full codebase audit, fix issues, finalize
`code-review-notes.md` / `review-fixes.md`, and log in `ai-prompts/code-review.md`.

#### AI Summary
Audited backend and frontend (parallel explore agents + human verification). No critical happy-path blockers. Fixed Important items: structured transition errors, list payload bloat, search escape, CSV formula/charset, UI error/empty/debounce/blob parsing, comment API test, unused-import/typing hygiene. Documented in `code-review-notes.md` and `review-fixes.md`.

#### Findings Accepted
| ID | Action |
|----|--------|
| CR-001 … CR-010 | Fixed or tested as logged in `code-review-notes.md` |

#### Findings Rejected / Deferred
| Finding | Rationale |
|---------|-----------|
| Add JWT / harden CORS for production | Assessment local-demo scope |
| Full api-contract body rewrite | Truth note + `/docs` sufficient for submission |
| URL-persisted filters / full pagination controls | Deferred polish |

#### Verification
- `uv run pytest -q` → 21 passed
- `npm run build` → success

#### Linked artifacts
- `code-review-notes.md`
- `review-fixes.md`
- `debugging-notes.md`
