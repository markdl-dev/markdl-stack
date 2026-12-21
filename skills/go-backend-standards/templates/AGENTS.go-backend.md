# Go Backend Standards

Use Mark DL's Go Backend Standards as defaults where this project hasn't
already made a decision.

Read these files before planning or implementing Go backend/API changes:

- `docs/standards/core-go.md`
- `docs/standards/go-backend.md`
- `docs/standards/go-json-api.md` when JSON APIs are involved
- `docs/standards/spec-kit.md` when `.specify/` is present

Keep established project conventions. If one creates a risk, show where it
occurs and how to verify a fix. Explain any conflict with the defaults and
ask before changing a project rule.

For durable package or architecture choices, record the decision in an ADR or Spec
Kit `research.md` before implementation.

For GO-LAYOUT-001, commit `go.sum` when the Go toolchain generates it.
A standard-library-only module may have no checksum file.

Run `gofmt -w` with the paths of the edited Go files, then check those
same paths with `gofmt -l` and expect no output. Run the module tests:

```bash
go test ./...
```

If the repo documents a stricter Makefile, CI, audit, or lint command, run that
instead or in addition.
