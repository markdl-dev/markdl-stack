# Authoring And Activation

Use this procedure after a system has been safely scaffolded. A generated draft
contains governance, not technical truth.

## Evidence Hierarchy

Prefer evidence in this order, while respecting the actual question and scope:

1. current language/platform specifications and official documentation;
2. official toolchain, runtime, framework, or package documentation;
3. maintained primary project sources and release policies;
4. established ecosystem guidance with clearly named authority;
5. books, articles, courses, talks, and example repositories as contextual input.

Popularity is not normative authority. A tutorial’s dependency choices are not
defaults. Verify time-sensitive versions, maintenance state, policies, and
recommendations using current sources.

Use `$standards-resource-review` for supplied and discovered material. Classify
each candidate as aligned, strengthening, conflicting, contextual, risky, stale,
or not applicable. Save a dated report before adoption.

## Source Registry

The top-level registry fields must match the bundle:

```yaml
standards_version: "0.1.0-draft.0"
bundle_status: "draft"
last_updated: "2026-07-11"
sources: []
```

The validator intentionally accepts a strict, deterministic YAML subset: use
two-space list indentation, four-space source fields, double-quoted JSON strings,
and JSON flow arrays such as `["core", "testing"]`. Do not use block arrays,
multiline values, aliases, tags, single-quoted/bare values, or inline comments.
This keeps validation dependency-free while rejecting partially parsed YAML.

When sources are reviewed, use unique IDs and enough metadata to reproduce the
decision:

```yaml
standards_version: "0.1.0"
bundle_status: "active"
last_updated: "2026-07-20"
sources:
  - id: "official-language-guide"
    title: "Official Language Guide"
    kind: "official-documentation"
    owner: "Language project"
    url: "https://example.org/guide"
    license: "Documented upstream license"
    checked_on: "2026-07-18"
    freshness: "current for supported toolchain"
    status: "adapted"
    topics: ["core", "testing"]
    review_report: "intake/reports/2026-07-18-official-guide-review.md"
    adoption_record: "intake/reports/2026-07-20-baseline-adoption.md"
```

Use `local_path` or `citation` when no URL exists. An explicit user decision may
use `kind: explicit-user-decision` and `decision_record` rather than a license;
it still records `checked_on`, `freshness`, and `review_report` so the decision
can be audited. All report/record paths are bundle-relative and must exist.

Do not describe an ecosystem source as official. Record edition, version,
runtime, platform, or date limits where they affect applicability. Paraphrase;
do not copy large or unlicensed passages.

## Designing Candidate Rules

For each proposed profile or topic:

1. Define what is in scope and explicitly out of scope.
2. Identify repository signals and applicability boundaries.
3. Separate stable principles from volatile package choices.
4. Write enforceable MUST/SHOULD guidance only when evidence or an explicit user
   decision supports it.
5. Give each normative rule a candidate stable ID, one owning standards file,
   approved sources, explicit applicability, and a validation plan.
6. Prefer concise decision menus when no canonical default is justified.
7. Preserve viable established project choices.
8. Define exceptions, escalation, and ADR/Spec Kit recording expectations.
9. Mark missing platform/profile evidence as deferred.

Every substantive candidate should answer: source, scope, reason, enforcement,
verification, exception path, and portability boundary.

Keep candidate mappings in the review proposal. Do not populate the adopted
catalog or invent domain code before explicit approval.

## Proposal And Approval

Present the user with:

- sources reviewed and their authority/freshness;
- candidate rules and defaults;
- conflicts with existing standards or project practice;
- packages/toolchains kept as decisions;
- practices to avoid;
- deferred profiles and evidence gaps;
- files and version change proposed.

Stop for explicit approval. General authorization to create a scaffold is not
approval of technical rules. Silence is not approval.

## Baseline Adoption Record

After approval, create a dated Markdown record under `intake/reports/`. Use H2
sections for each concept so validation can inspect the decision:

1. decision and scope;
2. evidence reviewed;
3. accepted practices;
4. adapted practices and why;
5. avoided/rejected practices and why;
6. deferred/contextual practices;
7. profile and portability boundaries;
8. package/toolchain/architecture decisions or menus;
9. exact canonical files changed;
10. structural validation, conformance, and forward-test evidence;
11. `## Integration Consistency Gate` for conformance-enabled systems
    (include the result and a link to the detailed report when evidence is
    separate, or the full gate evidence when the catalog cites this record)
12. unresolved risks
13. SemVer rationale and approval date.

Point `SYSTEM.json.baseline_decision_record` to this file. Each approved source
points to its review and adoption records.

## Authoring Adopted Standards

Replace scaffold prose; do not merely remove the banner. Each adopted standard
should contain:

- purpose, scope, and applies-when rules;
- precedence and relationship to project-local governance;
- specific standards grouped by concern;
- decision boundaries and approved defaults;
- prohibited or discouraged practices with rationale;
- exceptions and deviation recording;
- executable or inspectable verification;
- stable rule IDs that map one-to-one to the conformance catalog;
- platform/profile limitations;
- related profiles and source IDs where useful.

Use explicit H2 headings so the contract is machine-checkable: `## Scope`, an
enforceable `## Standards`/`## Guidance`/`## Requirements` section,
`## Verification`, and `## Exceptions And Boundaries` (or equivalent headings
containing those concepts). The adopted core also includes `## Precedence` and
`## Decision Boundaries` or `## Defaults And Decisions`. A correct header block
without these substantive sections is not an adopted standard.

Keep detailed rules in canonical standards. Keep the operator procedural and
Spec Kit constitution snippets concise.

## Coordinated Activation Checklist

Update all state surfaces in one change:

- `STATUS`: `active`;
- `VERSION`: stable SemVer, normally first baseline `0.1.0`;
- `SYSTEM.json`: matching status/version, adopted entries and source IDs,
  baseline decision record, repository signals, decision areas, verification
  commands, conformance declaration, and forward tests;
- `conformance/rules.json`: matching version and complete approved rule
  ownership, source, applicability, validation, result coverage, and a passed
  integration-consistency record;
- `sources.yml`: matching status/version and approved metadata;
- `CHANGELOG.md`: current stable release heading and adoption summary;
- adopted standard headers: matching bundle version/status/profile;
- active project templates and `COMMANDS.md`: no draft-only warnings or
  activation prose;
- draft optional files: retain draft banners and manifest status `draft`.

An active system may include draft optional profiles or a draft Spec Kit
integration. The active `AGENTS` template references only adopted entries and
must not name draft snapshot files. Draft Spec Kit constitution/plan/task
templates retain their exact draft banners and are never merged or applied until
the integration itself is adopted.

Run:

```bash
python scripts/validate_standards_system.py <bundle> \
  --operator <operator> --require-active --strict
```

Also run official skill validation on the operator. Fix the artifacts, not the
checks.

## Conformance After Approval

The creator supplies only the empty, domain-neutral contract. After rules are
approved, the domain operator authors and runs the cases.

Use exactly one validation kind per adopted normative rule:

- `executable-fixture` for an isolated behavior or compile-time assertion;
- `static-analysis` for a deterministic schema, lint, type, source, or
  structural check;
- `project-command` for a formatter, linter, type, test, build, or security
  command applied to the intended project shape;
- `review-scenario` for a concrete architecture or judgment-based inspection;
- `decision-review` when correctness is the documented choice, constraints,
  precedence, and exception path rather than a single implementation.

Each catalog entry has a unique stable ID, one owning standards file, approved
source IDs, explicit applicability, observable assertions, and an artifact or
command when applicable. Explain why code is inappropriate for non-executable
rules. A small case may cover related IDs; do not build a sample application
merely to make the catalog look comprehensive.

Before activation, verify that every adopted normative rule has exactly one
entry, no entry targets a draft standard, ownership/applicability conflicts are
resolved, declared artifacts exist, commands pass, and results are recorded in
the baseline decision. Set `integration_consistency.status` and
`validation_result.status` to `passed` only after dated Markdown evidence under
`intake/reports/` records the consistency review and actual command or review
results. The structural validator checks the records but never executes catalog
commands; inspect and run them through the domain operator. The evidence must
record the exact bundle version and passed layer outcome, bind every current rule
to its owner in the consistency section, and record a passed result for every
current rule and executed catalog command in the validation section. Use the
machine-checkable line format generated in `conformance/README.md`; do not wrap
its values in Markdown code spans or mix explanatory prose into those evidence
sections. This prevents an old, contradictory, or content-free record from
certifying a new release. Any missing, pending, or failed result blocks
activation.

Do not confuse:

1. structural validation of the standards system;
2. conformance cases for its technical rules;
3. forward tests of operator behavior.

Run and record all applicable layers; one cannot stand in for another.

## Forward-Test Matrix

Use fresh contexts and inspect outputs/diffs.

| Case | Required assertion |
|---|---|
| Minimal repository | Correct detection, adopted profile selection, copied headers, verification |
| Established repository | Existing governance/packages preserved; conflicts reported before changes |
| Refresh with deviation | Canonical change recognized; explicit local deviation retained |
| Spec Kit repository | Constitution merged; plan/tasks include PASS/FAIL/N/A and exception handling |
| Optional profile | Only applicable adopted core/profile/topic files copied |
| Unsupported profile | Missing coverage reported; no invented rules |
| Unevidenced package choice | Operator presents decision/research need, not a fabricated default |
| Conflicting/stale source | Review and proposal produced; canonical rules unchanged without approval |

Record prompts, fixture shape, assertions, and results. A narrative claim that a
test passed is weaker than inspected output.

## Rust Example Boundary

For a future Rust system, a reasonable *scaffold taxonomy* may include portable
core plus library, CLI, backend-service, testing-quality, unsafe-code, and Spec
Kit profiles/topics. This is a structural hypothesis, not an adopted Rust rule.

WASM, embedded, GUI, mobile, async runtimes, web frameworks, persistence,
serialization, error libraries, telemetry, MSRV, editions, and deployment
platforms remain separate profiles or recorded decisions until current primary
sources and user intent justify standards. Do not choose Tokio, Axum, Actix,
Serde, SQLx, `anyhow`, or an MSRV from model familiarity.
