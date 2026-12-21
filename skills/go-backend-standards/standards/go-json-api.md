# Go JSON API Standards

Source: go-backend-standards (see VERSION)

## Scope

Use these standards for Go services that expose JSON APIs to browsers, services,
mobile clients, CLIs, or third parties.

## API Shape

- Version public APIs deliberately. URL version prefixes such as `/v1/` are a good
  default for developer-visible REST APIs. <!-- rule-id: GO-CONTRACTS-001 -->
- Use resource-oriented routes unless the domain clearly calls for commands or RPC. <!-- rule-id: GO-CONTRACTS-002 -->
- Keep endpoint tables or contracts close to the implementation plan. <!-- rule-id: GO-CONTRACTS-003 -->
- Prefer clean path parameters for resource identity and query parameters for
  filtering, sorting, pagination, and projections. <!-- rule-id: GO-CONTRACTS-004 -->

## JSON Responses

- Centralize JSON response helpers. <!-- rule-id: GO-RESPONSES-001 -->
- Use explicit envelopes where they make client handling clearer. <!-- rule-id: GO-RESPONSES-002 -->
- Keep success and error response formats consistent across endpoints. <!-- rule-id: GO-RESPONSES-003 -->
- Set correct content type and status codes. <!-- rule-id: GO-RESPONSES-004 -->
- Do not expose internal errors, SQL details, stack traces, or sensitive auth data
  in JSON responses. <!-- rule-id: GO-RESPONSES-005 -->

## JSON Requests

- Centralize JSON decoding. <!-- rule-id: GO-REQUESTS-001 -->
- Reject malformed JSON with clear client-safe errors. <!-- rule-id: GO-REQUESTS-002 -->
- Consider rejecting unknown fields for public APIs when strict contracts matter. <!-- rule-id: GO-REQUESTS-003 -->
- Limit request body sizes where untrusted clients can send payloads. <!-- rule-id: GO-REQUESTS-004 -->
- Validate decoded input before calling application or persistence logic. <!-- rule-id: GO-REQUESTS-005 -->

## Validation

- Validate required fields, ranges, enums, lengths, formats, and cross-field rules. <!-- rule-id: GO-VALIDATION-001 -->
- Keep validation errors structured enough for clients to map them to fields. <!-- rule-id: GO-VALIDATION-002 -->
- Prefer project-existing validation patterns. For new projects, choose among small
  internal validators, `go-playground/validator`, or generated contract validation. <!-- rule-id: GO-VALIDATION-003 -->

## Persistence And CRUD

- Keep persistence operations context-aware. <!-- rule-id: GO-CRUD-001 -->
- Use transactions for multi-step mutations. <!-- rule-id: GO-CRUD-002 -->
- Use optimistic concurrency when clients can update stale records. <!-- rule-id: GO-CRUD-003 -->
- Support partial updates deliberately. Distinguish omitted fields from zero values. <!-- rule-id: GO-CRUD-004 -->
- For JSON storage timeouts, follow [GO-CONTEXT-003](core-go.md#context). <!-- rule-id: GO-CRUD-005 -->

## Filtering, Sorting, And Pagination

- Parse query parameters through typed helpers. <!-- rule-id: GO-LISTS-001 -->
- Validate filters, sort fields, sort directions, page sizes, and cursor/page
  bounds. <!-- rule-id: GO-LISTS-002 -->
- Return pagination metadata when list endpoints are client-facing. <!-- rule-id: GO-LISTS-003 -->
- Protect list endpoints from unbounded result sets. <!-- rule-id: GO-LISTS-004 -->
- Treat full-text search as a documented capability with database-specific behavior. <!-- rule-id: GO-LISTS-005 -->

## Auth And Authorization

- For APIs, prefer opaque bearer tokens by default unless JWT or external IdP/OIDC
  has a concrete reason. <!-- rule-id: GO-AUTHORIZATION-001 -->
- Keep token generation, hashing/storage, expiry, and revocation behavior explicit. <!-- rule-id: GO-AUTHORIZATION-002 -->
- Separate authentication from authorization. <!-- rule-id: GO-AUTHORIZATION-003 -->
- Model permissions in data or policy code where the project needs roles or
  feature-level access. <!-- rule-id: GO-AUTHORIZATION-004 -->
- Test inactive, missing-token, expired-token, malformed-token, and insufficient
  permission paths. <!-- rule-id: GO-AUTHORIZATION-005 -->

## CORS

- Configure CORS only when browser clients from other origins need access. <!-- rule-id: GO-CORS-001 -->
- Keep allowed origins, methods, headers, and credentials behavior explicit. <!-- rule-id: GO-CORS-002 -->
- Prefer simple middleware for simple cases, a vetted package for complex cases, or
  gateway/proxy config when that is the deployment standard. <!-- rule-id: GO-CORS-003 -->
- Test preflight behavior when non-simple requests are expected. <!-- rule-id: GO-CORS-004 -->

## Rate Limiting

- Add rate limiting for public or abuse-prone APIs. <!-- rule-id: GO-LIMITS-001 -->
- Choose limiter storage based on deployment shape:
  - in-process limiter for single-instance or low-risk services
  - Redis or shared storage for multi-instance service-level limits
  - gateway/proxy limits when the platform owns edge policy <!-- rule-id: GO-LIMITS-002 -->
- Return client-safe rate-limit errors and avoid leaking internal limiter state. <!-- rule-id: GO-LIMITS-003 -->

## Metrics And Observability

- Expose health and operational metrics appropriate to the deployment. <!-- rule-id: GO-METRICS-001 -->
- Track request counts, status codes, latencies, in-flight requests, and application
  counters where useful. <!-- rule-id: GO-METRICS-002 -->
- Protect debug or metrics endpoints when they expose sensitive data. <!-- rule-id: GO-METRICS-003 -->

## Build, Quality, And Deployment

- Use Makefile or equivalent project commands for audit, tests, builds, and
  migrations when the project is more than a toy. <!-- rule-id: GO-DEPLOYMENT-001 -->
- Inject version/build metadata at build time when useful. <!-- rule-id: GO-DEPLOYMENT-002 -->
- Use module mirrors, vendoring, or pinned dependencies deliberately for supply
  chain and deployment needs. <!-- rule-id: GO-DEPLOYMENT-003 -->
- Document deployment prerequisites and migration execution. <!-- rule-id: GO-DEPLOYMENT-004 -->
