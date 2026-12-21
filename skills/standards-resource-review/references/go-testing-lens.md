# Go Testing Review Lens

Use this alongside `review-rubric.md` when reviewing Go testing resources.

## Baseline Sources

Prefer official Go documentation for mechanics:

- `go test`, `_test.go` files, `TestXxx`, examples, benchmarks, and fuzzing from the Go `testing` package.
- Go tutorials and package docs for test naming, failure output, and command behavior.
- Project-local conventions and CI config override generic style preferences.

## Evaluation Points

Look for guidance that improves:

- Fast local feedback with package-level and targeted `go test` loops.
- Clear failure messages: `got`, `want`, input/context, and meaningful scenario names.
- Table-driven tests and subtests where they reduce duplication and improve case clarity.
- Tests that verify behavior instead of implementation details.
- Small interfaces and dependency injection at boundaries, especially for time, I/O, network, randomness, and external services.
- Appropriate use of `httptest`, `iotest`, `fstest`, `testing/quick`, fuzz tests, benchmarks, `t.Helper`, `t.Cleanup`, `t.TempDir`, and `t.Setenv`.
- Deterministic tests with explicit timeouts and no reliance on sleeps unless unavoidable and bounded.
- External black-box tests (`package x_test`) when testing public API behavior; same-package tests when internals genuinely need coverage.
- Acceptance/integration tests that run locally, are separated from unit tests when expensive, and are not the only safety net.

## Common Adoption Cautions

Flag these as contextual or risky:

- Treating TDD as mandatory for all changes instead of a strong default for behavior changes and design exploration.
- Overusing mocks or requiring a mocking framework by default.
- Creating interfaces before there is a consumer or test seam that justifies them.
- Large acceptance-test suites that are slow, flaky, environment-coupled, or hard to debug.
- Depending on Docker/Testcontainers for ordinary unit tests.
- Copying tutorial package layouts into production standards without fitting the repo's architecture.
- Requiring one assertion per test as a strict rule; prefer one behavior per test, with multiple assertions allowed when they explain one behavior.

## Candidate Standards Language

Prefer wording like:

- "Write tests around observable behavior; avoid coupling tests to incidental implementation details."
- "Use table tests and subtests when they make cases easier to scan or failures easier to localize."
- "Use fakes or real lightweight implementations before mocks when collaboration behavior is simple."
- "Keep acceptance tests black-box and behavior-focused; isolate drivers/adapters so implementation changes do not rewrite specifications."
- "Use integration and acceptance tests deliberately because they cost more to run and debug than unit tests."
- "Every new bug fix should normally include a regression test at the lowest useful level."
