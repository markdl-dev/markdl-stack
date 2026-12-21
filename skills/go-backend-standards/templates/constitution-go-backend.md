# Go Backend Constitution Snippet

Merge this snippet into the existing Spec Kit constitution. Use Mark DL's
Go Backend Standards as defaults where the project leaves a choice open.
Preserve existing decisions and document approved exceptions in the plan.

## Normative References

For Go backend or API work, these documents are part of this constitution:

- `docs/standards/core-go.md`
- `docs/standards/go-backend.md`
- `docs/standards/go-json-api.md`
- `docs/standards/spec-kit.md`

Agents MUST read the relevant standard before planning or implementing Go backend
changes. If a standard conflicts with this constitution, the constitution wins. If
a standard conflicts with explicit project-local guidance, record the conflict and
ask before changing the project rule.

## Production Go Backend Discipline

Go backend/API features MUST satisfy the relevant Go standards before
implementation. Plans MUST account for project structure, explicit configuration,
dependency injection, structured logging, centralized error handling, request
validation, safe responses, migrations where persistence exists, auth where
protected resources exist, tests, timeouts, graceful shutdown, and operational
checks.

## Package Choice Governance

Durable package and architecture choices MUST be recorded in an ADR or Spec Kit
`research.md`. This includes router/web framework, database access pattern,
migration tool, auth strategy, authorization model, API contract style, JSON error
format, validation strategy, observability, rate limiting, CORS, background jobs,
deployment model, and exceptions to this constitution.

## Exception Rule

Any violation of the Go backend standards MUST be marked in the implementation
plan with the reason, the simpler compliant alternative considered, and the
approval path.
