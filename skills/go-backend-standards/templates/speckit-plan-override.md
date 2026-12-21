# Spec Kit Plan Override Snippet

Merge this into `.specify/templates/overrides/plan-template.md` or the active plan
template for Go backend/API projects.

## Go Backend Standards Check

Before Phase 0 research:

- Read `.specify/memory/constitution.md`.
- If this is a Go backend/API project, also read:
  - `docs/standards/core-go.md`
  - `docs/standards/go-backend.md`
  - `docs/standards/go-json-api.md` when JSON APIs are involved
  - `docs/standards/spec-kit.md`
- Record PASS/FAIL/N/A separately for every gate in the Constitution Gates
  section of `docs/standards/spec-kit.md`. Use each GO-GATES ID and keep
  CSRF, CORS and rate limiting separate.
- ERROR on unresolved FAIL items unless the plan records an explicit exception.

During Phase 0 research:

- Resolve durable package choices with options, recommendation, rationale, and
  alternatives considered.
- Record decisions in `research.md` or an ADR.

After Phase 1 design:

- Re-run the Go Backend Standards Check.
- Add missing design or task work before implementation.
