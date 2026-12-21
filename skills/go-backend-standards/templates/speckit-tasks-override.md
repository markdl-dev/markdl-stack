# Spec Kit Tasks Override Snippet

Merge this into the active Spec Kit tasks template for Go backend/API projects.

Read the constitution, applicable Go standards under `docs/standards/`
and the plan. Record PASS/FAIL/N/A separately for each GO-GATES ID in
the Constitution Gates section of `docs/standards/spec-kit.md`. Create
tasks for unresolved checks and carry forward approved exceptions.

Generated tasks MUST include verification work for all applicable Go backend
standards:

- Project structure and package placement.
- Migrations before persistence code.
- Request decoding and validation helpers.
- Centralized JSON or HTML error handling.
- Handler and middleware tests for success and failure paths.
- Auth, authorization, CSRF, CORS, and rate-limit tests where relevant.
- Graceful shutdown or background worker shutdown tests where relevant.
- Formatting, tests, and project audit commands.

Tasks SHOULD be ordered so contracts, migrations, and tests precede or accompany
implementation instead of being left as cleanup.
