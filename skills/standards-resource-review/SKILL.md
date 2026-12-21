---
name: standards-resource-review
description: Evaluate external articles, books, docs, repos, pasted notes, or local files before adding them to engineering standards. Use when a user provides a resource and asks an agent to validate legitimacy, compare it with current standards or skills, identify conflicts/improvements/regressions, recommend whether to adopt/adapt/discuss/reject the material, document accepted, avoided, and deferred practices, and explain what an approved adoption concretely added.
---

# Standards Resource Review

## Workflow

1. Locate the current standards surface before judging the resource:
   - The selected maintained bundle or skill, its topic map, and any
     declared conformance catalog. Resolve from project instructions or
     the user's configured roots. Confirm ownership if copies disagree.
   - Shared standards and skills under the configured agents home when used
   - `AGENTS.md`, `CLAUDE.md`, `.claude/rules/**`
   - `docs/**`, `standards/**`, `tmp/standards-build/**`
   - `.agents/skills/**/SKILL.md` and their `references/**`
   - test, lint, CI, or tooling config when the resource affects implementation practice

2. Gather resource evidence:
   - Prefer the canonical URL, upstream repo, official docs, author page, license, and release/update signals.
   - Use web verification for URLs, recent claims, package status, or anything that may have changed.
   - Summarize copyrighted material; do not copy long passages into standards or reports.

3. Read the relevant review lens:
   - For every review, read `references/review-rubric.md`.
   - For Go testing, also read `references/go-testing-lens.md`.

4. Compare the resource to current standards:
   - Match by behavior, scope and synonyms across topics before proposing IDs.
     Use the declared rule catalog or bundled topic index. Follow links to the
     owner and check prior decisions, including avoided and deferred advice.
   - In the review, map each candidate to topic, existing ID (or proposed ID),
     owner and section, version, relationship and evidence. Distinguish
     reinforcement (evidence only), extension (keep the ID for the same
     obligation), new rule, conflict and supersession. A topic ID can group
     several rules. Give distinct normative rules distinct IDs.
   - For an approved replacement, record both IDs and retire the old ID.
     Keep history in the decision. Never silently reassign an ID or edit an
     installed copy. If no map exists, propose the smallest mapping first.
   - Mark each candidate practice as `aligned`, `strengthens`, `conflicts`, `contextual`, `risky`, or `not applicable`.
   - Separate philosophy from enforceable practice. Standards should prefer specific, reviewable rules.
   - Treat missing current standards as a finding, not permission to adopt everything.

5. Run the Integration Consistency Gate before recommending a rule:
   - Give every proposed normative rule a candidate ID, exactly one owning standards file, and explicit platform, profile, tool, and version scope.
   - Check for contradictory guidance, duplicate normative ownership, ambiguous applicability, and unclear precedence across current and proposed standards.
   - State how overlapping guidance is consolidated or referenced without creating a second source of truth.
   - Assign every candidate recommended for adoption one validation class: `executable-fixture`, `static-analysis`, `project-command`, `review-scenario`, or `decision-review`.
   - Give each validation entry a concrete assertion and expected evidence. For `review-scenario` or `decision-review`, explain why automation would be misleading or insufficient.
   - Do not recommend an unresolved candidate for adoption. Mark it `discuss` or defer it; if it is central to the resource, use a `discuss` verdict.

6. Produce a decision report:
   - Give a verdict: `adopt`, `adapt`, `discuss`, or `reject`.
   - Include source links, credibility notes, conflicts, improvements, risks, proposed standards changes, and open questions.
   - Include the Integration Consistency Gate result and the candidate Validation Plan.
   - Do not update standards unless the user explicitly approves adoption.

7. When the user approves adoption, write an adoption decision record before or alongside standards edits:
   - List `Accepted Practices`, `Avoided Practices`, and `Deferred / Tweakable Practices`.
   - Link back to the original review report and source metadata.
   - Include exact standards files changed and the version bump recommendation.
   - Keep avoided items concrete so the user can revisit and tweak them later.
   - Map every accepted candidate ID to its final rule ID and single canonical owner.

8. After applying an approved adoption, rerun the Integration Consistency Gate against the actual diff and execute the Validation Plan:
   - Record each final rule ID, validation class, command or review procedure, expected assertion, result, and evidence location.
   - Check that no unrelated profile or standards surface changed accidentally.
   - In each applicable H2 section write one exact `Standards-Version: <version>` and one outcome. Only after all required checks pass for that section write `Outcome: passed`. Use `Outcome: failed` for a failed run. If a required check could not run, mark the review `Outcome: blocked`, omit unexecuted results and explain the gap outside the evidence sections. Keep any observed failures. Leave pending catalog evidence null.
   - Record actual results, including failures. Replace each placeholder with one observed value. Under `Integration Consistency Gate`, use `Rule: <ID> | Owner: <slug> | Result: <passed or failed>`. Under `Validation And Consistency Evidence`, use `Rule: <ID> | Result: <passed or failed>` and `Command: <exact command> | Result: <passed or failed>`. Include each evaluated rule and executed catalog command once in its applicable section.
   - For generated systems declaring conformance, follow the full-catalog
     evidence rules in the rubric before reporting a passing bundle. Keep
     focused decisions separate from claims about the entire system.
   - Do not wrap IDs, owners, commands, versions, or result values in Markdown code spans on these machine-checkable lines. Put explanatory details and failure history in other sections.
   - A failed validation, missing evidence, duplicate owner, ambiguous scope or precedence, or unresolved contradiction blocks completed adoption and returns the affected rule to `discuss` or deferred status.

9. Only after the approved adoption passes those gates, add `What We Gained` to the adoption record and summarize it to the user:
   - Separate net-new rules from existing rules the resource only reinforced.
   - Name the concrete capabilities improved or risks reduced.
   - Identify the standards files and versions actually changed.
   - State whether the resource materially improved the standards, and why.
   - Name advice intentionally excluded or deferred; do not imply the whole resource was adopted.

## Output Contract

Return or save a concise report with these sections:

- `Verdict`
- `Source Legitimacy`
- `Current Standards Checked`
- `Conflicts`
- `Improvements`
- `Risks / Context Needed`
- `Integration Consistency Gate`
- `Recommended Standard Changes`
- `Validation Plan`
- `Open Questions`
- `Sources`

For adoption decisions, also save a dated record with these sections:

- `Decision`
- `Accepted Practices`
- `Avoided Practices`
- `Deferred / Tweakable Practices`
- `Standards Changes`
- `Versioning`
- `Integration Consistency Gate`
- `Validation And Consistency Evidence`
- `What We Gained`
- `Sources`

The final response for every completed adoption must include a concise user-facing
`What We Gained` summary based on the applied, validated changes rather than the
earlier proposal.

For shared standards use the selected private intake directory or the private bundle’s `intake/reports/`. Keep source registries, local paths and reports outside distributable skills. For project-local standards, prefer the repository's existing intake/report location. If none exists, use a private scratch directory outside published files.
