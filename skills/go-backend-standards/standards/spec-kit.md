# Spec Kit Integration Standards

Source: go-backend-standards (see VERSION)

## Scope

Use these standards when a Go backend/API project uses GitHub Spec Kit or another
Specify-style workflow with `.specify/`, a constitution, specs, plans, tasks, and
implementation commands.

Spec Kit references used for this baseline:

- https://github.com/github/spec-kit
- https://raw.githubusercontent.com/github/spec-kit/main/templates/commands/constitution.md
- https://raw.githubusercontent.com/github/spec-kit/main/templates/commands/plan.md

## Constitution Role

The constitution is the governance layer. Keep it short, testable, and durable.
Do not put every Go implementation detail into the constitution.

The constitution should:

- Name the Go standards as normative references. <!-- rule-id: GO-CONSTITUTION-001 -->
- Define non-negotiable production backend principles. <!-- rule-id: GO-CONSTITUTION-002 -->
- Require plan gates for Go backend/API work. <!-- rule-id: GO-CONSTITUTION-003 -->
- Define how exceptions are recorded and approved. <!-- rule-id: GO-CONSTITUTION-004 -->

Detailed rules belong in `docs/standards/*.md` and plan/task template overrides.

## Normative References

For Go backend/API projects, add a section like this to
`.specify/memory/constitution.md`:

```md
## Normative References

For Go backend or API work, these documents are part of this constitution:

- `docs/standards/core-go.md`
- `docs/standards/go-backend.md`
- `docs/standards/go-json-api.md`

Agents MUST read the relevant standard before planning or implementing Go backend
changes. If a standard conflicts with this constitution, the constitution wins.
If a standard conflicts with explicit project-local guidance, record the conflict
and ask before changing the project rule.
```

## Constitution Gates

Every Go backend/API plan should record PASS/FAIL/N/A for:

- Project structure and package boundaries. <!-- rule-id: GO-GATES-001 -->
- Explicit configuration and dependency injection. <!-- rule-id: GO-GATES-002 -->
- Structured logging and centralized error handling. <!-- rule-id: GO-GATES-003 -->
- Request parsing, validation, and safe response formats. <!-- rule-id: GO-GATES-004 -->
- Database migrations and query timeouts where persistence exists. <!-- rule-id: GO-GATES-005 -->
- Authentication and authorization where protected resources exist. <!-- rule-id: GO-GATES-006 -->
- CSRF for browser form flows. <!-- rule-id: GO-GATES-007 -->
- CORS for browser cross-origin API clients. <!-- rule-id: GO-GATES-008 -->
- Rate limiting for public or abuse-prone endpoints. <!-- rule-id: GO-GATES-009 -->
- Tests covering success, validation failure, auth failure, and persistence paths. <!-- rule-id: GO-GATES-010 -->
- Graceful shutdown and operational checks for services. <!-- rule-id: GO-GATES-011 -->

Failures must either be fixed before implementation or justified in the plan's
complexity/exception section.

## Plan And Research

Spec Kit plans should not silently choose durable packages. Record decisions in
`research.md` or ADRs for:

- Router/web framework. <!-- rule-id: GO-RESEARCH-001 -->
- Database engine and database access pattern. <!-- rule-id: GO-RESEARCH-002 -->
- Migration tool. <!-- rule-id: GO-RESEARCH-003 -->
- Auth and authorization model. <!-- rule-id: GO-RESEARCH-004 -->
- API contract style. <!-- rule-id: GO-RESEARCH-005 -->
- JSON error format. <!-- rule-id: GO-RESEARCH-006 -->
- Validation strategy. <!-- rule-id: GO-RESEARCH-007 -->
- Observability, rate limiting, CORS, background jobs, and deployment model. <!-- rule-id: GO-RESEARCH-008 -->

## Tasks

Task generation should include implementation and verification tasks for standards
that apply to the feature. Examples:

- Add or update migrations before persistence code. <!-- rule-id: GO-TASKS-001 -->
- Add handler tests for validation and authorization failures. <!-- rule-id: GO-TASKS-002 -->
- Add integration tests for database behavior. <!-- rule-id: GO-TASKS-003 -->
- Update API contracts and quickstart examples. <!-- rule-id: GO-TASKS-004 -->
- Run formatting, tests, and the project audit command. <!-- rule-id: GO-TASKS-005 -->

## Existing Spec Kit Projects

When `.specify/` already exists:

- Preserve the existing constitution and templates. <!-- rule-id: GO-OVERRIDES-001 -->
- Add concise normative references and Go gates instead of replacing the
  constitution. <!-- rule-id: GO-OVERRIDES-002 -->
- Use `.specify/templates/overrides/` for project-local template changes when
  available. <!-- rule-id: GO-OVERRIDES-003 -->
- If overrides already exist, merge the Go gates into them. <!-- rule-id: GO-OVERRIDES-004 -->
