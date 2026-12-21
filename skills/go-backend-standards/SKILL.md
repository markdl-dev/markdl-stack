---
name: go-backend-standards
description: Review Go HTTP services and JSON APIs against Mark DL's defaults while respecting project decisions. Use to apply or refresh standards, evaluate packages, integrate Spec Kit, or propose improvements to the guidance.
---

# Go Backend Standards

Use Mark DL's Go standards as a starting point. Follow the
[priority order](standards/core-go.md#priority-order) and keep established
project choices that work. If a convention creates a correctness, security,
or reliability risk, show the failure, explain its impact, and recommend a
fix. Ask before changing a project rule.

The skill works offline. Resolve paths from this directory. Read `VERSION`
for the guidance version and [the topic map](TOPICS.md) to find each rule.

## Select the work

1. Inspect the repository, instructions, Go modules, CI, Makefiles, ADRs,
   existing snapshots and local deviations. Flag conflicts with project
   decisions before proposing changes.
2. Read [Core Go](standards/core-go.md) and [Web Backend](standards/go-backend.md)
   for Go services. Add [JSON API](standards/go-json-api.md) for JSON endpoints
   and [Spec Kit](standards/spec-kit.md) for .specify projects or on request.
   For a mixed repository limit the review to applicable services.
3. For advice or review, cite the relevant topic ID, observed code or decision,
   impact and verification. Only write snapshots for an explicit apply or
   refresh request. Report unsupported project shapes.

For GO-LAYOUT-001, a module may have no `go.sum` when the Go toolchain has
no checksums to record. Preserve generated files and never invent an empty one.

## Apply To A Repo

When asked to apply the standards to a project:

1. Copy the selected files from `standards/` into the project as regular files:
   - `docs/standards/core-go.md`
   - `docs/standards/go-backend.md`
   - `docs/standards/go-json-api.md` when relevant
   - `docs/standards/spec-kit.md` when `.specify/` exists or Spec Kit is requested
2. Record the skill name, guidance version from the bundled `VERSION` file,
   apply date and local deviations in each source header. Label any optional
   Go toolchain version separately. Keep rule markers. Never symlink project snapshots
   or replace an existing snapshot without the refresh comparison below.
3. If `AGENTS.md` exists, merge a short pointer section. Do not replace the file.
4. If `AGENTS.md` does not exist, adapt the selected references in
   `templates/AGENTS.go-backend.md`.
5. If `.specify/` exists or integration is requested, wire the standards into:
   - `.specify/memory/constitution.md`
   - `.specify/templates/overrides/` or existing project overrides
6. For package choices, use the project's existing package first. For new projects,
   present a short decision menu with tradeoffs and record durable choices in an ADR
   or Spec Kit `research.md`.
7. Show a dry-run style summary before large rewrites.

## Existing AGENTS.md

Never overwrite existing agent instructions.

Merge strategy:

1. Read the whole file.
2. Add one section named `Go Backend Standards` if compatible.
3. If the file is already crowded or conflicts are likely, create
   `AGENTS.go-backend.md` and add one pointer line from `AGENTS.md`.
4. Flag conflicts where existing guidance contradicts canonical standards.
5. Treat the project-specific instruction as authoritative until the user decides.

## Spec Kit Integration

If `.specify/` exists, make the constitution operational instead of merely linked.

1. Add normative references to the relevant `docs/standards/*.md` files.
2. Add concise, testable Go backend principles to
   `.specify/memory/constitution.md`.
3. Update or add project-local template overrides so `/speckit.plan` and task
   generation read the Go standards and record PASS/FAIL/N/A gates.
4. Keep detailed implementation guidance in `docs/standards/`, not in the
   constitution.

Use the constitution, plan and tasks snippets in `templates/` as merge
inputs. Include references only to files actually selected.

## Refresh

Compare the recorded guidance version, project snapshot, documented deviations
and current bundled text. Use the previous version from history when
available. Show the proposed diff. Keep local edits and ask about ambiguous
changes before replacement. Avoid duplicate pointers and leave unchanged
snapshots alone. A skill update never refreshes projects automatically.

## Improve the baseline

Use [the topic map](TOPICS.md) to match new evidence. Propose a change
against the maintained package, preserving exceptions and decision menus.
Keep a dated private review with source, scope, ID, validation and proposed
diff. Without evidence, record inspiration only. Require explicit approval
before adoption. Record accepted, avoided and deferred practices and verify
the change. Use PATCH for clarification, MINOR for additive guidance and
MAJOR for incompatible defaults or governance. Never edit an installed copy.

## Package Decisions

Use the approved menus below. Follow the narrower guidance in the selected
standard, including the JSON API authentication preference. An item in a
menu alone does not make it the default.

- Router: project existing router, `http.ServeMux`, `chi`, `httprouter`
- Database access: project existing approach, `database/sql`, `pgx`, `sqlc`
- Migrations: project existing tool, `goose`, `golang-migrate`, `tern`
- Validation: internal validators, `go-playground/validator`, generated validation
- Auth: cookie sessions, opaque bearer tokens, JWT, external IdP/OIDC
- CORS: small middleware, `rs/cors`, gateway/proxy config
- Rate limiting: `x/time/rate`, Redis-backed limiter, gateway/proxy limiter

Require ADRs or Spec Kit `research.md` entries for durable choices: router,
database strategy, migrations, auth, authorization, API contract style, JSON error
format, validation, observability, rate limiting, CORS, background jobs, deployment,
or constitution exceptions.

## Validation

Check that all snapshot links resolve and existing governance and deviations
survive. Run the project's applicable formatting, lint and test commands
for Go changes. Report changes, checks, skipped checks and unresolved conflicts.
