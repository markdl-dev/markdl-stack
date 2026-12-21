# Go topic map

[VERSION](VERSION) identifies the complete baseline. Each link owns its topic.
Related IDs below omit the GO- prefix. Follow the narrower scope for API or
browser details. Spec Kit gates refer back to engineering topics.
Keep IDs stable across renames. Update links when moving sections.

| Stable ID | Owner and section | Related |
| --- | --- | --- |
| GO-SCOPE | [core-go · Scope](standards/core-go.md#scope) |  |
| GO-PRECEDENCE | [core-go · Priority Order](standards/core-go.md#priority-order) |  |
| GO-LAYOUT | [core-go · Project Shape](standards/core-go.md#project-shape) |  |
| GO-CONFIG | [core-go · Configuration](standards/core-go.md#configuration) |  |
| GO-INJECTION | [core-go · Dependency Injection](standards/core-go.md#dependency-injection) |  |
| GO-ERRORS | [core-go · Errors](standards/core-go.md#errors) | RESPONSES |
| GO-LOGGING | [core-go · Logging](standards/core-go.md#logging) |  |
| GO-CONTEXT | [core-go · Context](standards/core-go.md#context) | DATABASE, CRUD |
| GO-TESTS | [core-go · Testing](standards/core-go.md#testing) | HTTP-CHECKS, GATES |
| GO-DEPENDENCIES | [core-go · Dependencies](standards/core-go.md#dependencies) | RESEARCH |
| GO-QUALITY | [core-go · Quality Bar](standards/core-go.md#quality-bar) | HTTP-CHECKS |
| GO-HTTP-SCOPE | [go-backend · Scope](standards/go-backend.md#scope) |  |
| GO-SERVER | [go-backend · HTTP Server](standards/go-backend.md#http-server) |  |
| GO-ROUTING | [go-backend · Routing](standards/go-backend.md#routing) |  |
| GO-HANDLERS | [go-backend · Handlers](standards/go-backend.md#handlers) | REQUESTS, RESPONSES |
| GO-MIDDLEWARE | [go-backend · Middleware](standards/go-backend.md#middleware) |  |
| GO-HTML | [go-backend · Templates And Static Files](standards/go-backend.md#templates-and-static-files) |  |
| GO-FORMS | [go-backend · Forms And Validation](standards/go-backend.md#forms-and-validation) | VALIDATION |
| GO-SESSIONS | [go-backend · Sessions, CSRF, And Auth](standards/go-backend.md#sessions-csrf-and-auth) | AUTHORIZATION |
| GO-DATABASE | [go-backend · Database Use](standards/go-backend.md#database-use) | CRUD |
| GO-OPERATIONS | [go-backend · Security And Operations](standards/go-backend.md#security-and-operations) | METRICS, DEPLOYMENT |
| GO-HTTP-CHECKS | [go-backend · Verification](standards/go-backend.md#verification) |  |
| GO-API-SCOPE | [go-json-api · Scope](standards/go-json-api.md#scope) |  |
| GO-CONTRACTS | [go-json-api · API Shape](standards/go-json-api.md#api-shape) |  |
| GO-RESPONSES | [go-json-api · JSON Responses](standards/go-json-api.md#json-responses) |  |
| GO-REQUESTS | [go-json-api · JSON Requests](standards/go-json-api.md#json-requests) | VALIDATION |
| GO-VALIDATION | [go-json-api · Validation](standards/go-json-api.md#validation) |  |
| GO-CRUD | [go-json-api · Persistence And CRUD](standards/go-json-api.md#persistence-and-crud) |  |
| GO-LISTS | [go-json-api · Filtering, Sorting, And Pagination](standards/go-json-api.md#filtering-sorting-and-pagination) |  |
| GO-AUTHORIZATION | [go-json-api · Auth And Authorization](standards/go-json-api.md#auth-and-authorization) |  |
| GO-CORS | [go-json-api · CORS](standards/go-json-api.md#cors) |  |
| GO-LIMITS | [go-json-api · Rate Limiting](standards/go-json-api.md#rate-limiting) |  |
| GO-METRICS | [go-json-api · Metrics And Observability](standards/go-json-api.md#metrics-and-observability) |  |
| GO-DEPLOYMENT | [go-json-api · Build, Quality, And Deployment](standards/go-json-api.md#build-quality-and-deployment) |  |
| GO-SPEC-SCOPE | [spec-kit · Scope](standards/spec-kit.md#scope) |  |
| GO-CONSTITUTION | [spec-kit · Constitution Role](standards/spec-kit.md#constitution-role) |  |
| GO-REFERENCES | [spec-kit · Normative References](standards/spec-kit.md#normative-references) |  |
| GO-GATES | [spec-kit · Constitution Gates](standards/spec-kit.md#constitution-gates) |  |
| GO-RESEARCH | [spec-kit · Plan And Research](standards/spec-kit.md#plan-and-research) |  |
| GO-TASKS | [spec-kit · Tasks](standards/spec-kit.md#tasks) |  |
| GO-OVERRIDES | [spec-kit · Existing Spec Kit Projects](standards/spec-kit.md#existing-spec-kit-projects) |  |

## Profile references

GO-CONTEXT-003 in [Core Go](standards/core-go.md#context) owns database
query timeouts. GO-DATABASE-004 and GO-CRUD-005 remain stable lookup IDs
for references to this policy. Map new timeout evidence to GO-CONTEXT-003.
GO-DATABASE-004 also refers to GO-CONTEXT-002 for the request context.

## Matching new evidence

Look up the behavior and alternatives, then compare its scope and exceptions
with the linked text. A topic groups multiple practices. Search for `<!-- rule-id: … -->` in the linked section for the stable
practice ID. The marker belongs to the preceding list item, including any
nested alternatives. IDs are permanent, independent of list order. Move the
marker with the practice. Allocate the next unused ID for a new practice.
Keep one marker per ID. Spec Kit checklist items govern workflow and point
back to the applicable engineering guidance. Link the same ID to private evidence and validation results.
An ID alone makes no claim about conformance.

Example lookups for testing

| Rule ID | Topic | Practice locator |
| --- | --- | --- |
| GO-TEST-001 | GO-TESTS | Observable behavior |
| GO-TEST-002 | GO-TESTS | Regression coverage |
| GO-TEST-003 | GO-TESTS | Fakes, lightweight implementations and mocks |

For example, a source recommending fakes for simple collaborations reinforces
GO-TEST-003. Record the evidence privately without another rule. A proposal
to ban all mocks conflicts with its interaction-contract exception. Preserve
the exception and flag the conflict for discussion. A useful new example
could clarify the same rule after approval. Assign a new ID only for a
distinct obligation. Record superseded IDs and successors when replacing rules.
