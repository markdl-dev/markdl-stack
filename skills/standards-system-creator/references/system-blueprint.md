# Standards System Blueprint

Use this contract for every generated engineering-standards system. Domain
content varies; governance and safety do not.

## Ownership Model

The operator skill owns procedures. The canonical bundle owns versioned rules,
sources, decisions, templates, and history. Repositories own applied snapshots
and local deviations.

```text
~/.agents/skills/<domain>-standards/
├── SKILL.md
├── agents/
│   └── openai.yaml
├── references/
│   └── standards-source.md
└── scripts/
    └── validate_standards_system.py

~/.agents/standards/<domain>/
├── STATUS
├── VERSION
├── SYSTEM.json
├── CHANGELOG.md
├── COMMANDS.md
├── sources.yml
├── conformance/
│   ├── README.md
│   └── rules.json
├── standards/
│   ├── core-<domain>.md
│   ├── <profile>.md
│   ├── <topic>.md
│   └── spec-kit.md                 # configurable
├── templates/
│   ├── AGENTS.<domain>.md
│   ├── constitution-<domain>.md    # with Spec Kit
│   ├── speckit-plan-override.md    # with Spec Kit
│   └── speckit-tasks-override.md   # with Spec Kit
└── intake/
    ├── README.md
    └── reports/
```

Codex and Claude may discover the operator through symlinks. Canonical bundles
and repository snapshots are real directories/files, not discovery links.
Every path declared in `discovery_links` is validated after transactional commit
and must be a working symlink to the canonical operator skill.

## Artifact Responsibilities

### Operator skill

The operator must contain:

- canonical path and ownership rules;
- hard draft/apply gate;
- repository inspection and precedence;
- core, topic, and profile selection;
- copied snapshot apply and three-way-style refresh;
- existing `AGENTS.md` and Spec Kit merge behavior;
- source intake with `$standards-resource-review` and approval;
- package/architecture decision governance;
- coherent version/update workflow;
- validation, forward-test, and reporting requirements.

Keep detailed rules, history, and command recipes out of `SKILL.md`. Keep the
generated validator copy under `scripts/` and invoke it through the operator's
documented source reference so the system does not depend on a generation-time
checkout.

### Canonical bundle

`STATUS` is `draft` or `active`. `VERSION` is SemVer. `SYSTEM.json` is the
machine inventory and lifecycle state. `sources.yml` is the provenance registry.
`COMMANDS.md` contains user prompt recipes. `CHANGELOG.md` records released
canonical changes. Standards contain guidance; templates integrate it without
duplicating it. The conformance catalog traces adopted normative rules to
verification. Intake reports preserve review, approval, and result history.

Every adopted standard has explicit Scope, enforceable Standards/Guidance,
Verification, and Exceptions/Boundaries sections. The adopted core additionally
defines Precedence and Decision Boundaries/default handling. Correct metadata
headers alone never make an empty file adopted.

### Project snapshot

An applied project normally receives:

```text
docs/standards/<adopted-applicable-file>.md
AGENTS.md                              # merged pointer, not replacement
.specify/...                           # only when present/requested and adopted
```

Each copied standard header records canonical bundle version, file last-changed
version, apply date, selected profile, and local modifications. Projects do not
auto-update and never symlink `docs/standards/` to the canonical bundle.

## Manifest Contract

`SYSTEM.json` schema version 1 has this shape:

```json
{
  "schema_version": 1,
  "domain": {
    "slug": "rust",
    "display_name": "Rust",
    "owner_label": "Team"
  },
  "standards_name": "Rust Standards",
  "status": "draft",
  "version": "0.1.0-draft.0",
  "generated_on": "2026-07-11",
  "bundle_path": "<absolute-agents-root>/standards/rust",
  "operator_skill": {
    "name": "rust-standards",
    "path": "<absolute-agents-root>/skills/rust-standards"
  },
  "standards": {
    "core": {
      "slug": "core-rust",
      "display_name": "Core Rust",
      "file": "core-rust.md",
      "status": "draft",
      "required": true,
      "source_ids": [],
      "applies_when": []
    },
    "profiles": [],
    "topics": [],
    "spec_kit": {
      "enabled": true,
      "file": "spec-kit.md",
      "status": "draft",
      "source_ids": [],
      "required": false,
      "applies_when": [".specify/ exists or Spec Kit integration is requested"]
    }
  },
  "baseline_decision_record": null,
  "repository_signals": [],
  "decision_areas": [],
  "verification": {
    "commands": [],
    "forward_tests": [],
    "conformance": {
      "schema_version": 1,
      "catalog": "conformance/rules.json",
      "run_commands": []
    }
  },
  "discovery_links": []
}
```

Profiles and topics use the same entry fields as core. Standard statuses are
`draft` or `adopted`. Draft entries may remain inside an active bundle, but only
adopted entries can be applied. Optional adopted entries require explicit
non-empty `applies_when` signals; only core may set `required: true`.

Use relative filenames without traversal. Every `standards/*.md` file must be
declared; every declared file must exist. Source IDs in adopted entries must
exist in `sources.yml` and be approved for normative use. The directory is flat
and contains no undeclared files, nested directories, or symlinks.

`verification.conformance` is optional in schema version 1 for backward
compatibility. New scaffolds declare it. Existing schema-1 systems without the
key remain valid and migrate deliberately; an explicit `null` or malformed
value is invalid, and absence does not mean conformance passed.

## Conformance Contract

A scaffold contains only `conformance/README.md` and this empty catalog:

```json
{
  "schema_version": 1,
  "standards_version": "0.1.0-draft.0",
  "integration_consistency": {
    "status": "pending",
    "checked_on": null,
    "evidence": null
  },
  "validation_result": {
    "status": "pending",
    "checked_on": null,
    "evidence": null
  },
  "rules": []
}
```

The creator never invents domain fixtures before approval. After approval, the
domain operator catalogs each adopted normative rule and creates only the
smallest useful `conformance/cases/` or `conformance/scenarios/` artifacts.
Conformance artifacts remain canonical and are not copied into repositories by
default.

Each rule entry records:

- a stable, unique ID and exactly one owning standards file;
- approved source IDs and explicit applicability;
- one validation kind: `executable-fixture`, `static-analysis`,
  `project-command`, `review-scenario`, or `decision-review`;
- the artifact or command, observable assertions, and a justification when
  executable code is inappropriate.

One case may cover several related rules, but every adopted normative rule has
exactly one catalog entry and one matching marker in its owner:

```md
<!-- rule-id: RUST-CORE-OWNERSHIP-001 -->
```

Entries cannot target draft standards or unapproved sources. Overlapping
ownership or applicability requires explicit precedence, not duplicate rules.
Each `location` anchor resolves to an actual heading in the owning file.

For a conformance-enabled active system, the catalog version matches `VERSION`,
coverage is complete, declared artifacts exist, executable checks pass, and
review results are recorded in the adoption decision. Its
`integration_consistency` status is `passed`, `checked_on` is a valid date, and
`evidence` points to an existing Markdown record under `intake/reports/` that
resolves contradictions, duplicate ownership, missing scope, unrelated-profile
changes, and ambiguous precedence. Its `validation_result` uses the same
passed/date/evidence contract for executed commands or completed review
procedures. Pending, absent, or failed validation blocks activation. The
structural validator checks this evidence but never executes catalog commands;
the domain operator must inspect and run them. Evidence is not satisfied by a
non-empty placeholder or success prose. Each relevant H2 section contains one
exact matching `Standards-Version`, one `Outcome: passed`, complete
machine-checkable `Rule` result lines, and, for validation, complete `Command`
result lines. The integration lines bind every rule to its owner; the validation
lines cover every rule and declared catalog command exactly once.

Structural validation, conformance, and forward testing are separate:

1. structural validation proves governance and artifact integrity;
2. conformance proves or reviews the adopted engineering rules;
3. forward testing proves the operator handles apply, refresh, conflicts,
   profiles, and intake correctly.

Evidence from one layer never substitutes for another.

## Profile Model

Use four layers:

1. **Core**: rules truly portable across supported uses of the domain.
2. **Profiles**: application/runtime/platform shapes such as library, CLI, web,
   mobile, backend service, embedded, or data pipeline.
3. **Topics**: cross-cutting guidance such as testing, security, unsafe code,
   state management, accessibility, or operations.
4. **Integrations**: external governance workflows such as Spec Kit.

Do not confuse shared syntax with shared semantics. Split profiles when APIs,
runtime, lifecycle, platform behavior, deployment, accessibility, storage,
security boundaries, or verification materially differ. An unsupported profile
must be reported as unsupported; an empty draft is not coverage.

## Precedence

Apply in this order:

1. explicit user instruction;
2. project constitution, `AGENTS.md`, ADRs, and viable existing conventions;
3. adopted reusable standards;
4. source examples and tutorial preferences.

A conflict triggers comparison and a decision. It never licenses silent
replacement.

## Lifecycle State Machine

### Draft

- Version contains a `draft` prerelease, normally `0.1.0-draft.0`.
- Every generated standard/template has the exact draft safety banner.
- No technical content is implied by the structure.
- Allowed: intake, comparison, proposal, authoring, validation, approval work.
- Forbidden: apply or refresh to project repositories.

### Active

- Version is stable SemVer.
- At least one non-integration standard is adopted.
- Every adopted standard names approved source IDs.
- Baseline adoption record exists.
- Repository signals, verification commands, and forward tests are recorded.
- If conformance is declared, all adopted rules have complete recorded
  conformance coverage and passing results.
- Draft banners/placeholders are absent from active templates and adopted files.
- Active and strict validation passes.

An active bundle may contain draft optional profiles. The operator must exclude
them during apply and refresh.

## Apply Invariants

1. Inspect the repository and existing governance first.
2. Detect the domain and applicable profiles from recorded signals.
3. Read canonical status, version, manifest, sources, and adopted files.
4. Show a dry run before migrations, dependency replacement, compatibility or
   toolchain changes, and broad rewrites.
5. Copy only adopted applicable standards with provenance headers.
6. Merge a concise pointer into `AGENTS.md`; never replace it.
7. Integrate Spec Kit only when present/requested and adopted.
8. Report conflicts, deviations, commands, and skipped checks.

## Refresh Invariants

Compare four things: project header/version, current canonical text, project
snapshot text, and documented local deviations. Preserve explicit deviations.
Report ambiguous edits before overwrite. Refresh only adopted applicable files.
Canonical releases never trigger project-wide automatic updates.

## Canonical Update Invariants

1. Validate source legitimacy, freshness, scope, and licensing.
2. Produce a review and proposed diff.
3. Obtain explicit user approval.
4. Record accepted, adapted, avoided, deferred, and contextual practices.
5. Update standards, source registry, decision record, changelog, versions,
   statuses, and manifest coherently.
6. Update and run conformance for changed normative rules after approval.
7. Forward-test changed lifecycle paths or profiles.
8. Report project snapshots that may need deliberate refresh.

Use PATCH for clarification, MINOR for compatible new guidance/profile support,
and MAJOR for changed defaults, removed principles, or incompatible governance.

## Configurable Domain Fields

Never mechanically clone Go or React details. Decide per domain:

- profile taxonomy and portability boundaries;
- repository detection signals;
- standards filenames and applicability;
- package/tool defaults versus decision menus;
- toolchain and compatibility policy;
- architecture/ADR decision areas;
- formatter, linter, test, build, security, and CI verification;
- rule ID, ownership, applicability, and conformance-case conventions;
- platform/runtime/deployment semantics;
- source metadata extensions;
- Spec Kit and discovery-link inclusion;
- initial stable version after approval.
