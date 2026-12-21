# Go Web Backend Standards

Source: go-backend-standards (see VERSION)

## Scope

Use these standards for Go services that expose HTTP endpoints, server-rendered
HTML, forms, sessions, APIs, static files, or background server work.

## HTTP Server

- Prefer an explicit `http.Server` over bare `http.ListenAndServe` in production
  services. <!-- rule-id: GO-SERVER-001 -->
- Set sensible `ReadTimeout`, `WriteTimeout`, `IdleTimeout`, and error logging. <!-- rule-id: GO-SERVER-002 -->
- Keep server startup in `cmd/<app>` and keep route registration isolated in a
  testable function or method. <!-- rule-id: GO-SERVER-003 -->
- Log startup address, environment, and version. <!-- rule-id: GO-SERVER-004 -->
- Support graceful shutdown for long-running services. <!-- rule-id: GO-SERVER-005 -->

## Routing

- Use the project's existing router when present. <!-- rule-id: GO-ROUTING-001 -->
- For new projects, choose deliberately:
  - `http.ServeMux` for standard-library simplicity.
  - `chi` for composable middleware and idiomatic routing.
  - `httprouter` where explicit method/path routing and custom JSON 404/405/OPTIONS
    behavior are important. <!-- rule-id: GO-ROUTING-002 -->
- Keep all routes visible in one place or a small set of cohesive route files. <!-- rule-id: GO-ROUTING-003 -->
- Use method-correct routes. GET reads, POST creates or triggers non-idempotent
  work, PUT/PATCH update, DELETE deletes. <!-- rule-id: GO-ROUTING-004 -->

## Handlers

- Handlers should parse input, call application/domain services, and write
  responses. Avoid embedding database logic directly in large handlers unless the
  project is intentionally tiny. <!-- rule-id: GO-HANDLERS-001 -->
- Keep handler dependencies explicit through receiver structs or constructors. <!-- rule-id: GO-HANDLERS-002 -->
- Centralize helpers for decoding, validation, error responses, and common
  response data. <!-- rule-id: GO-HANDLERS-003 -->
- Return appropriate status codes. Do not send success codes for validation,
  auth, permission, or not-found failures. <!-- rule-id: GO-HANDLERS-004 -->

## Middleware

- Use middleware for cross-cutting request behavior: security headers, request
  logging, panic recovery, auth checks, session loading, CSRF checks, rate limits,
  and request IDs. <!-- rule-id: GO-MIDDLEWARE-001 -->
- Compose middleware in a predictable order. <!-- rule-id: GO-MIDDLEWARE-002 -->
- Recovery middleware should log the panic and return a generic server error. <!-- rule-id: GO-MIDDLEWARE-003 -->
- Security headers should be deliberate and documented. <!-- rule-id: GO-MIDDLEWARE-004 -->

## Templates And Static Files

- Use template inheritance or layouts to avoid duplicated HTML boilerplate. <!-- rule-id: GO-HTML-001 -->
- Cache parsed templates in production paths. <!-- rule-id: GO-HTML-002 -->
- Keep custom template functions explicit and testable. <!-- rule-id: GO-HTML-003 -->
- Serve static assets through a constrained file server path. <!-- rule-id: GO-HTML-004 -->
- Use embedding when it improves deployment simplicity, while preserving local
  development ergonomics. <!-- rule-id: GO-HTML-005 -->

## Forms And Validation

- Parse and validate form data explicitly. <!-- rule-id: GO-FORMS-001 -->
- Preserve user-entered fields when redisplaying validation errors, except for
  secrets and sensitive values. <!-- rule-id: GO-FORMS-002 -->
- Use small validation helpers or a project-standard validation package. <!-- rule-id: GO-FORMS-003 -->
- Keep validation messages user-safe and actionable. <!-- rule-id: GO-FORMS-004 -->

## Sessions, CSRF, And Auth

- Use cookie sessions for server-rendered web applications when server-side state
  and browser flows are appropriate. <!-- rule-id: GO-SESSIONS-001 -->
- Set secure cookie attributes appropriate to the environment. <!-- rule-id: GO-SESSIONS-002 -->
- Rotate or renew session state across login/logout boundaries when supported. <!-- rule-id: GO-SESSIONS-003 -->
- Protect state-changing browser form routes with CSRF defenses. <!-- rule-id: GO-SESSIONS-004 -->
- Store password hashes using a modern password hashing package and parameters
  appropriate to the project. <!-- rule-id: GO-SESSIONS-005 -->
- Keep authentication and authorization checks explicit and covered by tests. <!-- rule-id: GO-SESSIONS-006 -->

## Database Use

- Configure database connection pools explicitly. <!-- rule-id: GO-DATABASE-001 -->
- Keep database models or repositories behind small interfaces only when that
  simplifies testing or boundaries. <!-- rule-id: GO-DATABASE-002 -->
- Use transactions for multi-step writes that must succeed or fail together. <!-- rule-id: GO-DATABASE-003 -->
- For queries, apply [GO-CONTEXT-002 and GO-CONTEXT-003](core-go.md#context) for request context and timeout policy. <!-- rule-id: GO-DATABASE-004 -->
- Treat migrations as part of the application lifecycle. Do not rely on manual
  schema edits. <!-- rule-id: GO-DATABASE-005 -->

## Security And Operations

- Prefer TLS at the edge or directly in the service depending on deployment. <!-- rule-id: GO-OPERATIONS-001 -->
- Do not expose debug endpoints in production without access controls. <!-- rule-id: GO-OPERATIONS-002 -->
- Keep secrets in environment, secret stores, or deployment config, not in code. <!-- rule-id: GO-OPERATIONS-003 -->
- Include a health endpoint for services. <!-- rule-id: GO-OPERATIONS-004 -->
- Include operational checks in Makefiles or documented commands. <!-- rule-id: GO-OPERATIONS-005 -->

## Verification

Before shipping backend changes:

- Run formatting and tests. <!-- rule-id: GO-HTTP-CHECKS-001 -->
- Exercise at least one request path locally or through automated tests. <!-- rule-id: GO-HTTP-CHECKS-002 -->
- Check negative cases for validation, auth, not found, and method mismatch when
  relevant. <!-- rule-id: GO-HTTP-CHECKS-003 -->
- Update docs, examples, or Spec Kit artifacts when behavior changes. <!-- rule-id: GO-HTTP-CHECKS-004 -->
