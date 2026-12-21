---
name: standards-system-creator
description: Create, bootstrap, validate, activate, install, or repair reusable engineering coding-standards systems modeled on the shared Go and React lifecycle. Use when an agent needs to build standards for another language, framework, platform, or architecture such as Rust, Python, Kotlin, React Native, data engineering, or infrastructure; generate the paired operator skill and versioned canonical bundle; define portable cores and selectable profiles; add source intake, apply, refresh, Spec Kit, decision, validation, and forward-test workflows; or audit an existing standards system against that contract.
---

# Standards System Creator

Create a governed standards system without turning model memory or tutorial
preferences into doctrine. Produce two separate artifacts:

```text
~/.agents/skills/<domain>-standards/   # thin operator skill
~/.agents/standards/<domain>/          # versioned canonical bundle
```

Project repositories receive copied, versioned snapshots. They never link to
the canonical bundle.

## Requirements

Run commands from this skill directory with Python 3.11+ and PyYAML.
Use OpenAI's complete official skill-creator. Its scripts directory must include
`init_skill.py`, `quick_validate.py`, and `generate_openai_yaml.py`.
Set SKILL_CREATOR_ROOT to that trusted skill
directory on any host, or pass --skill-creator-root to both scripts.
The flag takes precedence, followed by the environment, then the Codex
installation under CODEX_HOME (default ~/.codex). Check prerequisites
before writing. Install standards-resource-review for source review.
Use --skill-root and --standards-root for custom destinations.

## Read First

Read the references needed for the operation:

- `references/system-blueprint.md` for the artifact contract, manifest, profile
  model, precedence, and lifecycle invariants.
- `references/authoring-and-activation.md` before researching sources,
  promoting any draft, testing an active system, or repairing provenance.

Use `scripts/create_standards_system.py` for a new system and
`scripts/validate_standards_system.py` for every generated or edited system.

## Classify The Request

Choose and report one completion level:

1. **Scaffolded draft**: structure and safety gates exist; no technical rules
   are adopted and the system cannot be applied.
2. **Reviewed proposal**: sources and candidate rules were evaluated; adoption
   still awaits explicit user approval.
3. **Active baseline**: adopted standards, provenance, stable version,
   validation, and forward tests are complete.

Do not call a scaffold or proposal “ready,” “installed standards,” or an active
baseline. If the user supplied no standards sources and did not authorize a
research-and-approval cycle, stop at a scaffolded draft and say so.

For an existing system, do not run the creator over it. Inspect and update it in
place, preserving its history and refusing silent collision replacement.

## Define The Domain Before Generation

1. Inspect the intended project shapes and any existing related standards.
2. Give the domain a narrow lowercase hyphen slug and an explicit display name.
3. Define a portable core only where semantics genuinely transfer.
4. Model application or platform shapes as optional profiles.
5. Model cross-cutting subjects as topics and tool integrations separately.
6. Record unsupported shapes instead of manufacturing empty claims of support.
7. Treat packages, frameworks, runtimes, toolchains, compatibility floors, and
   deployment platforms as decisions until approved evidence establishes a
   default.

When two targets share React syntax but differ in browser, DOM, native bridge,
accessibility, navigation, storage, styling, or release semantics, share only a
portable React core and create separate web/native profiles. Apply this same
boundary test in other domains.

## Create A Governed Draft

Always dry-run first. Use custom roots for disposable or forward tests.

```bash
python scripts/create_standards_system.py rust \
  --display-name Rust \
  --profile 'library=Library crates' \
  --profile 'cli=CLI applications' \
  --profile 'backend-service=Backend services' \
  --topic 'testing-quality=Testing and quality' \
  --topic 'unsafe-code=Unsafe code' \
  --dry-run --json
```

Review destinations, profile boundaries, and collisions. Then rerun without
`--dry-run`. Add discovery links only when requested or when installing the
shared skill:

```bash
  --link-root ~/.codex/skills \
  --link-root ~/.claude/skills
```

The creator uses the official `skill-creator` initializer, stages both
artifacts, validates them, refuses every existing path or symlink, and uses a
transactional commit with rollback if either destination or a discovery link
fails. It intentionally emits `STATUS=draft` and a draft SemVer. It has no force
mode. The draft includes an empty `conformance/rules.json` catalog and its
`README.md` contract, but no domain code, fixture, or claimed verification. The
generated operator carries the structural validator it was created with, so its
documented validation command does not depend on the creator's original path.

## Bootstrap The Technical Baseline

This phase requires current evidence; browse current primary or official sources
when facts, versions, recommendations, or ecosystems may have changed.

1. Use `$standards-resource-review` for every user-supplied or discovered source.
2. Separate normative specifications and official guidance from ecosystem
   conventions, tutorials, opinion, and example repositories.
3. Record source ownership, kind, locator, license, checked date, freshness,
   scope, topics, review report, and adoption status in `sources.yml`.
4. Save dated review reports under `intake/reports/`.
5. Compare candidates with current project practice and any related standards.
6. Propose concrete rules, profiles, defaults, decision menus, avoided practices,
   and deferrals. Do not edit adopted content yet.
7. Match by meaning and scope before assigning IDs. Use the existing
   conformance catalog as the concept map. Group rules by owner and section,
   retain IDs across moves or refinements, and record related or superseded
   IDs in decisions. Avoid a parallel copy of definitions.
   Give each proposed normative rule a candidate ID, one owner, source and
   applicability boundaries, and a validation plan.
8. Request explicit user approval for the proposal.

Unsupported, stale, conflicting, or incomplete evidence remains contextual or
deferred. Do not fill gaps or write domain conformance code from intuition.

## Author And Activate After Approval

Follow `references/authoring-and-activation.md` exactly.

For each adopted file:

- state scope and applicability;
- preserve the precedence contract;
- express enforceable guidance and its verification;
- distinguish defaults from decision menus;
- document exceptions and platform boundaries;
- list approved `source_ids` in `SYSTEM.json`;
- catalog every normative rule with one owner and an approved validation method;
- remove draft scaffolding and placeholder language.

Record a baseline adoption decision containing accepted, adapted, avoided,
deferred, and contextual practices; exact files changed; unresolved gaps; and
version rationale. Update `STATUS`, `VERSION`, `SYSTEM.json`, `sources.yml`,
standards headers, templates, and `CHANGELOG.md` as one coherent change.

An active system requires stable SemVer, at least one adopted non-integration
standard, repository detection signals, executable verification commands,
forward-test cases, approved source traceability, and an existing baseline
decision record. When the manifest declares conformance, activation also
requires complete rule coverage and recorded passing conformance results.

## Validate

Validate draft structure during authoring:

```bash
python scripts/validate_standards_system.py \
  ~/.agents/standards/rust \
  --operator ~/.agents/skills/rust-standards
```

Before activation or application, require active mode and strict diagnostics:

```bash
python scripts/validate_standards_system.py \
  ~/.agents/standards/rust \
  --operator ~/.agents/skills/rust-standards \
  --require-active --strict
```

Also run the official `skill-creator` `quick_validate.py` on the operator. If its
PyYAML dependency is unavailable, report that check as skipped and restore it before creation or strict validation. Never represent
the custom structural fallback as the official validator.

Fix every error. Resolve warnings before using `--strict`; do not weaken the
validator to make a bundle pass.

After changing this creator or validator, run its bundled regression suite:

```bash
python scripts/test_standards_system.py
```

## Validate Adopted Rules

Keep three evidence layers distinct:

1. Structural validation checks the bundle, operator, provenance, lifecycle,
   ownership, and catalog integrity.
2. Conformance cases test adopted engineering rules through an executable
   fixture, project command, review scenario, or decision review.
3. Forward tests exercise the operator's apply, refresh, conflict, profile, and
   intake behavior.

After approval, the domain operator authors the smallest useful cases and runs
them. Every adopted normative rule needs a unique stable ID, exactly one owning
standards file, approved sources, explicit applicability, and one cataloged
validation kind. A case may cover related rules, but a passing forward test
cannot substitute for rule conformance. Record commands, assertions, results,
justified non-automatable reviews, and a passed integration-consistency review
in the adoption evidence. Use the exact version, outcome, per-rule owner/result,
and per-command result lines defined in the generated `conformance/README.md`;
the validator must not infer success from narrative text. Any incomplete
coverage or failed result blocks activation.

## Forward-Test An Active System

Use fresh agents or isolated contexts so tests do not inherit the expected
answer. Exercise at least:

- apply to a minimal clean repository;
- apply where `AGENTS.md`, packages, or tool configuration already conflict;
- refresh a snapshot with documented local deviations;
- integrate a repository containing `.specify/` when Spec Kit is enabled;
- select at least one optional profile;
- decline an unsupported profile or unevidenced package default;
- intake a stale or conflicting source and produce a proposal without adoption.

Verify file contents and diffs, not only the agent’s narrative. Preserve test
evidence or summarize exact prompts, assertions, and results in the baseline
decision. A failed forward test blocks activation.

## Install And Report

Canonical ownership defaults to `~/.agents` or the configured roots. Codex and Claude discovery entries are
symlinks to the shared operator skill. Before linking, inspect directories,
working links, broken links, and divergent targets. Never replace one silently.

At the end report:

- completion level and why;
- operator and bundle paths;
- core, topic, and profile standards adopted, draft, and deferred;
- sources and decisions added;
- validation and forward tests run or skipped;
- installation links created;
- unresolved conflicts and project snapshots needing deliberate refresh.

## Non-Negotiable Safety Rules

- Explicit user instructions and viable project governance outrank reusable
  standards; reusable standards outrank tutorial examples.
- Never apply or refresh when bundle `STATUS` is not `active`.
- Apply only manifest entries marked `adopted`.
- Never overwrite an existing standards system, `AGENTS.md`, constitution, ADR,
  package choice, or local deviation without comparison and approval.
- Never auto-refresh projects after a canonical update.
- Never fabricate citations, source approval, portability, verification, or
  profile completeness.
- Never invent domain conformance fixtures before the rules and validation plans
  are approved.
- Existing schema-1 systems without a conformance declaration remain valid;
  migrate them deliberately rather than changing their lifecycle silently.
- Never copy long or unlicensed source material into standards.
- PATCH clarifies; MINOR adds compatible guidance or profiles; MAJOR changes
  defaults, removes principles, or changes governance incompatibly.
