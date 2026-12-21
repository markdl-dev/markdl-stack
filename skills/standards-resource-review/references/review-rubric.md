# Standards Resource Review Rubric

Use this rubric when evaluating whether a candidate resource should influence engineering standards.

## Contents

- [Source Legitimacy](#source-legitimacy)
- [Standards Fit](#standards-fit)
- [Integration Consistency Gate](#integration-consistency-gate)
- [Validation Plan](#validation-plan)
- [Decision Rules](#decision-rules)
- [Report Template](#report-template)
- [Adoption Decision Record](#adoption-decision-record)

## Source Legitimacy

Check:

- Canonical source: original site, upstream repo, official docs, or recognized maintainer channel.
- Authorship: identifiable author or organization with relevant experience.
- Maintenance: recent updates, active repository/issues, compatible versions, or stable evergreen guidance.
- License: whether material can be referenced, summarized, copied, or adapted.
- Community signal: adoption, citations, stars/forks, package downloads, or known ecosystem usage.
- Scope honesty: whether the resource is tutorial, opinion, official standard, benchmark, or production case study.
- Version fit: whether examples target the project's language/runtime/tooling versions.

Classify legitimacy:

- `strong`: canonical, maintained, clear author/license, and aligns with ecosystem practice.
- `usable`: credible but needs adaptation or freshness checks.
- `weak`: unclear provenance, stale code, narrow anecdote, or unverified claims.
- `reject`: misleading, unsafe, incompatible, license-problematic, or contradicts stronger sources.

## Standards Fit

Extract concrete practices, then evaluate each one:

- Does it improve correctness, feedback speed, maintainability, readability, security, or operability?
- Can it be expressed as a rule, checklist item, example, lint/test requirement, or architecture preference?
- Is it compatible with the current repo's structure, tooling, team skill level, and delivery constraints?
- Does it add a useful distinction the current standards lack?
- Does it duplicate existing rules without improving clarity?

Use these classifications:

- `aligned`: already consistent with current standards.
- `strengthens`: improves or clarifies current standards.
- `conflicts`: contradicts an existing rule or tool.
- `contextual`: useful only under named conditions.
- `risky`: may create cost, flakiness, dependency burden, or over-abstraction.
- `not applicable`: outside the project's domain or maturity level.

## Integration Consistency Gate

Run this gate on the proposal and again on the applied diff. For every proposed
normative rule, require:

- A candidate ID and exactly one canonical owning standards file.
- Explicit applicability across platform, profile, tool, runtime, and version
  boundaries.
- A precedence statement when user instructions, repository governance, related
  standards, profiles, or local deviations can overlap.
- No contradiction with current standards or another accepted candidate.
- No duplicate normative ownership. Other files may link to the canonical rule
  but must not independently redefine it.
- No unintended change outside the approved standards surface.

Document how each apparent overlap was consolidated, scoped, superseded, or
rejected. An unresolved contradiction, duplicate owner, scope ambiguity, or
precedence ambiguity cannot enter `Accepted Practices`: mark the affected
candidate `discuss` or deferred. When that candidate is central to the resource,
the review verdict must be `discuss`.

## Validation Plan

Every candidate recommended for adoption needs a concrete validation entry:

| Field | Requirement |
| --- | --- |
| Candidate ID | Stable within the proposal; map it to a final rule ID on adoption |
| Canonical owner | Exactly one standards file |
| Applicability | Named profiles, platforms, tools, and conditions |
| Validation class | One of the five classes below |
| Assertion | Observable condition that must be true |
| Evidence | Planned command, fixture, static check, scenario, or decision artifact |
| Non-automation rationale | Required for `review-scenario` and `decision-review` |

Use exactly one primary validation class:

- `executable-fixture`: a focused test or fixture directly exercises the rule.
- `static-analysis`: a deterministic schema, lint, type, source, or structural check
  verifies the rule without running the application.
- `project-command`: an existing project-level test, lint, type-check, build, or
  security command supplies the evidence.
- `review-scenario`: a repeatable human or agent review with explicit setup,
  observations, and pass/fail criteria covers a contextual quality.
- `decision-review`: an ADR, decision record, or checklist proves an intentional
  architecture choice; explain why executable proof would not validate the
  decision itself.

A command name alone is not a validation plan. State the assertion it proves.
Automation is preferred when it represents the rule faithfully, but do not
manufacture a code fixture for architectural judgment.

## Decision Rules

Recommend `adopt` when the practice is credible, concrete, low-risk, and clearly improves the standards.

Recommend `adapt` when the idea is valuable but must be narrowed, reworded, made project-specific, or guarded by context.

Recommend `discuss` when the tradeoff changes architecture, process, dependencies, CI time, or team workflow.

Recommend `reject` when the practice is stale, harmful, vague, already covered, license-problematic, or conflicts with stronger sources.

## Report Template

```md
# Resource Review: <title>

## Verdict
<adopt/adapt/discuss/reject with 2-4 sentence rationale>

## Source Legitimacy
- Source:
- Author/owner:
- License:
- Maintenance signal:
- Credibility:

## Current Standards Checked
- <file/skill/config checked and version>

| Candidate | Topic | Existing or proposed rule | Owner and section | Relationship | Evidence |
| --- | --- | --- | --- | --- | --- |
| <ID> | <topic> | <ID or gap> | <location> | <reinforces, extends, new, conflicts, supersedes> | <source locator> |

## Conflicts
- <none, or specific conflict with current standard>

## Improvements
- <candidate practice and why it helps>

## Risks / Context Needed
- <limits, tradeoffs, adoption conditions>

## Integration Consistency Gate
- Result: <pass/discuss>
- Ownership: <candidate ID -> one standards file>
- Duplication/contradiction check:
- Scope/precedence check:
- Unresolved items: <none, discuss, or deferred>

## Recommended Standard Changes
- <exact draft bullets or sections to add, or "none">

## Validation Plan
| Candidate | Owner | Applicability | Class | Assertion | Evidence / rationale |
| --- | --- | --- | --- | --- | --- |
| <ID> | <file> | <scope> | <class> | <observable pass condition> | <planned proof; include non-automation rationale when required> |

## Open Questions
- <questions for the user/team>

## Sources
- <links>
```

## Adoption Decision Record

When the user approves adopting some or all recommendations, save a separate
dated decision record. Use the standards bundle's intake area when reviewing a
shared standard, for example:

`<private-bundle>/intake/reports/YYYY-MM-DD-source-slug-adoption.md`

Use this template:

```md
# Adoption Decision: <title>

Date: <YYYY-MM-DD>
Source review: <relative path or link>

## Decision
<adopt/adapt/discuss/reject and scope of approval>

## Accepted Practices
- <practice promoted into standards and why>

## Avoided Practices
- <practice intentionally not promoted and why>

## Deferred / Tweakable Practices
- <practice to revisit, decision needed, or project-specific option>

## Standards Changes
- <file changed>
- <summary of exact standard language added or changed>

## Versioning
- Recommended bump: <PATCH/MINOR/MAJOR>
- Reason:

## Integration Consistency Gate

Standards-Version: <exact bundle version>
Outcome: <passed, failed or blocked>

Rule: <final rule ID> | Owner: <canonical owner slug> | Result: <passed or failed>

Check: duplication-and-contradiction | Result: <passed or failed>
Check: scope-and-precedence | Result: <passed or failed>
Check: diff-scope | Result: <passed or failed>

## Validation And Consistency Evidence

Standards-Version: <exact bundle version>
Outcome: <passed, failed or blocked>

Rule: <final rule ID> | Result: <passed or failed>
Command: <exact catalog command> | Result: <passed or failed>

## What We Gained

- Net-new rules: <rules that did not previously exist>
- Reinforced guidance: <existing rules the resource validated or clarified>
- Improved capabilities / reduced risks: <concrete effects>
- Standards impact: <files and versions actually changed>
- Material improvement: <yes/no/mixed, with a brief reason>
- Intentionally excluded or deferred: <specific advice not adopted>

## Sources
- <links>
```

Rules:

- Keep `Accepted Practices` and `Avoided Practices` in the record even if one is
  empty.
- Do not collapse avoided items into vague warnings; make them specific enough to
  reverse or soften later.
- Preserve candidate-to-final rule mappings and one canonical owner for every
  accepted normative rule.
- Keep the `Integration Consistency Gate` and `Validation And Consistency
  Evidence` headings and their exact machine-checkable fields stable so a
  conformance catalog can link to the adoption report as historical proof.
- In each evidence section include one Standards-Version and one Outcome.
  List each accepted rule once per section, including its owner in the gate.
  In validation list each executed catalog command once. For a review-only
  case omit the command. Put its class, procedure, assertion, evidence and
  rationale in a separate notes section. Keep machine fields free of backticks.
- When a record supplies current conformance evidence for a generated system,
  cover every current rule in both sections and run every declared catalog
  command. Use `Outcome: failed` for an executed draft review that failed
  and record actual passed or failed results, including the failure. Only
  complete records matching the declared status can supply catalog evidence.
  Active systems require a pass. If a required check could not run, mark
  the review blocked, omit unexecuted results and explain the gap outside
  the evidence sections. Leave pending catalog evidence null. A focused record cannot
  establish a catalog-wide pass. Never claim results for unexecuted checks.
- Do not mark adoption complete while validation evidence is missing or failed,
  or while the Integration Consistency Gate has unresolved items.
- Complete `What We Gained` after the standards edits are applied and validated;
  distinguish actual net-new value from reinforcement.
- Treat the adoption record as historical context, not as the canonical standard.
  The canonical rule must still live in the relevant standards file.
