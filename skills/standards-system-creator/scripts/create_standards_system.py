#!/usr/bin/env python3
"""Create a governed draft engineering-standards system.

The script creates a thin operator skill and a separate canonical standards
bundle. It deliberately creates a non-applicable draft; domain rules must be
researched, reviewed, approved, and activated later.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys
import uuid


SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
# The operator ships the validator independently. Keep both parsers in sync.
PRERELEASE_ID = r"(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
SEMVER_RE = re.compile(
    r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    rf"(?:-({PRERELEASE_ID}(?:\.{PRERELEASE_ID})*))?"
    r"(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?$"
)
DRAFT_BANNER = (
    "> DRAFT — NOT ADOPTED. This file is structural scaffolding and must not "
    "be applied to a project."
)


class CreationError(RuntimeError):
    pass


def lexists(path: Path) -> bool:
    return os.path.lexists(path)


def validate_slug(value: str, label: str) -> str:
    if not SLUG_RE.fullmatch(value) or len(value) > 63:
        raise argparse.ArgumentTypeError(
            f"{label} must be at most 63 characters of lowercase letters, "
            "digits, and single hyphens"
        )
    return value


def title_from_slug(slug: str) -> str:
    special = {"api": "API", "cli": "CLI", "ui": "UI", "wasm": "WASM"}
    return " ".join(special.get(part, part.capitalize()) for part in slug.split("-"))


def parse_named_item(raw: str, label: str) -> dict[str, str]:
    if "=" in raw:
        slug, display_name = raw.split("=", 1)
    else:
        slug, display_name = raw, title_from_slug(raw)
    slug = validate_slug(slug.strip(), label)
    display_name = display_name.strip()
    if not display_name or len(display_name) > 80 or any(ord(ch) < 32 for ch in display_name):
        raise argparse.ArgumentTypeError(
            f"{label} display name must be 1-80 printable characters"
        )
    return {
        "slug": slug,
        "display_name": display_name,
        "file": f"{slug}.md",
        "source_ids": [],
    }


def yaml_string(value: str) -> str:
    # JSON strings are valid YAML scalars and avoid handwritten escaping bugs.
    return json.dumps(value, ensure_ascii=False)


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.rstrip() + "\n", encoding="utf-8")


def standard_title(domain_name: str, item: dict[str, str], core: bool = False) -> str:
    if core:
        return f"Core {domain_name} Standards"
    return f"{domain_name} {item['display_name']} Standards"


def render_standard(
    standards_name: str,
    domain_name: str,
    version: str,
    item: dict[str, str],
    *,
    core: bool = False,
) -> str:
    title = standard_title(domain_name, item, core=core)
    return f"""# {title}

{DRAFT_BANNER}

Bundle version: {standards_name} v{version}
File last changed in: {version}
Status: draft
Applied: canonical source
Profile: {item['slug']}
Local modifications: none

## Scope

No normative {domain_name} rules have been adopted for this standards scope.
Define its boundary from approved sources and explicit user decisions before
use.

## Baseline Research Areas

- Current official specifications, toolchain, runtime, and compatibility policy.
- Project/package structure and dependency direction.
- Correctness, errors, security, and unsafe or privileged boundaries.
- Testing, formatting, linting, documentation, and executable quality gates.
- Package, framework, platform, operations, and deployment decisions that should
  be defaults, menus, or explicitly deferred.

## Promotion Gate

Promote this standards entry only after its sources are reviewed, candidate
rules are compared, the user approves adoption, provenance is recorded, and the
active-mode validator passes. Give each adopted normative rule a stable ID and
map it to the conformance catalog only after approval. Replace this draft body
with specific, reviewable guidance.
"""


def render_spec_kit(standards_name: str, domain_name: str, version: str) -> str:
    return f"""# {domain_name} Spec Kit Integration

{DRAFT_BANNER}

Bundle version: {standards_name} v{version}
File last changed in: {version}
Status: draft
Applied: canonical source
Profile: spec-kit
Local modifications: none

## Scope

No Spec Kit integration has been adopted. After at least one non-integration
domain standard is adopted, define concise normative references and PASS/FAIL/N/A
gates here.

## Promotion Gate

Keep detailed implementation rules in the adopted standards files. Limit the
constitution to durable principles, applicability, exception handling, and
testable plan/task gates.
"""


def render_operator_skill(config: dict) -> str:
    domain = config["domain"]
    skill = config["operator_skill"]
    canonical = config["bundle_path"]
    standards_name = config["standards_name"]
    description = (
        f"Apply, refresh, update, and integrate {domain['owner_label']}'s reusable "
        f"{domain['display_name']} engineering standards. Use when an agent needs to "
        f"bootstrap or govern {domain['display_name']} standards, apply adopted "
        "standards and profiles to a repository, preserve project-local guidance, "
        "integrate Spec Kit, make package or architecture decisions, or intake books, "
        "documentation, courses, articles, videos, and example repositories into "
        "the shared standards lifecycle."
    )
    return f"""---
name: {yaml_string(skill['name'])}
description: {yaml_string(description)}
---

# {standards_name}

Operate the versioned standards bundle at:

```text
{canonical}
```

Read `references/standards-source.md` for ownership and validation commands.
Project standards are copied snapshots, never symlinks.

## Status Gate

1. Read `STATUS`, `VERSION`, and `SYSTEM.json` before any operation.
2. If `STATUS` is not `active`, refuse to apply or refresh project snapshots.
3. While draft, allow only source intake, comparison, proposed authoring,
   validation, and activation work. State clearly that scaffolding is not an
   adopted standard.
4. In an active system, apply only manifest entries whose status is `adopted`.

## First Steps

1. Read the target repository before changing it.
2. Check existing agent instructions, constitutions, ADRs, manifests, toolchain
   files, dependency locks, formatter/linter/test config, CI, and established
   packages.
3. Read `SYSTEM.json`, `sources.yml`, and every applicable adopted standard.
4. Preserve viable project conventions. Explicit user and project guidance
   outrank reusable standards.

## Apply To A Repository

1. Detect the project shape and applicable adopted core, topic, and profile
   standards.
2. Copy applicable standards to `docs/standards/` with canonical version, apply
   date, profile, and local deviations in each header.
3. Merge a concise pointer into an existing `AGENTS.md`; never replace it. If none
   exists, tailor `templates/AGENTS.{domain['slug']}.md`.
4. Integrate adopted Spec Kit guidance only when `.specify/` exists or the user
   requests it.
5. Show a dry-run summary before migrations, dependency replacement, toolchain
   changes, or broad rewrites.

## Refresh A Project Snapshot

1. Refresh only adopted, applicable core, topic, and profile standards and
   integrations already applied to this project. Projects never auto-update.
2. Include Spec Kit only when enabled and adopted and either `.specify/`
   exists or the user requests it. Check the `spec-kit.md` snapshot,
   constitution, and plan and tasks overrides.
3. Compare each project header, version, and current text with its canonical
   source and documented local deviations. Preserve deviations in snapshots
   and overrides. Report ambiguous drift before overwriting any file.

## Update The Canonical Bundle

1. Trace every substantive rule to an approved source, intake report, adoption
   record, or explicit user decision.
2. Give each adopted normative rule one stable ID and canonical owner. Update its
   `conformance/rules.json` entry and smallest useful validation case.
3. Update standards, `sources.yml`, conformance, decision records,
   `CHANGELOG.md`, `VERSION`, `STATUS`, and `SYSTEM.json` coherently.
4. Keep incomplete standards entries marked `draft`; do not broaden evidence
   beyond their actual domain or platform.
5. Use PATCH for clarification, MINOR for compatible guidance/profile additions,
   and MAJOR for changed defaults or incompatible governance.

## Intake Sources

Match each proposal against `conformance/rules.json` and the owning section,
including synonyms and related profiles. Record candidate ID, relationship,
existing or proposed rule ID, owner and validation in the private review.
Reuse IDs for reinforcement or refinement. Reserve new IDs for distinct
rules and record supersession links in the decision. Never reuse retired IDs.

1. Use `$standards-resource-review` and prefer current primary/official evidence.
2. Save dated reviews under `intake/reports/` and add metadata to `sources.yml`.
3. Classify candidates as aligned, strengthening, conflicting, contextual,
   risky, or not applicable.
4. Run the Integration Consistency Gate and give every recommended candidate one
   owner, explicit applicability, and a concrete validation plan.
5. Propose changes first. Require explicit user approval before adoption.
6. Record accepted, avoided, and deferred practices plus exact files, validation
   evidence, and version rationale in an adoption decision.
7. Do not copy long or unlicensed material. Treat unsupported course/video claims
   as inspiration until transcripts, notes, timestamps, or code provide evidence.

## Activate The System

1. Adopt at least one usable non-integration standard from approved evidence.
2. Record the baseline decision and accepted sources.
3. Set stable versions and statuses in `VERSION`, `STATUS`, `SYSTEM.json`,
   `sources.yml`, standards headers, and `CHANGELOG.md`.
4. Complete the conformance catalog, author and run approved cases, and record
   passed validation and integration-consistency evidence.
5. Remove draft scaffolding from adopted standards and active templates.
   Keep draft banners on the constitution and overrides while Spec Kit is draft.
   Rewrite `COMMANDS.md` for active use, removing draft setup instructions and
   listing only adopted snapshots. Match the active AGENTS template.
6. Run the standards-system validator with `--require-active --strict`.
7. Forward-test apply, refresh with local deviations, source intake, and any
   adopted integration or optional standard before calling the system ready.

## Package And Architecture Decisions

Prefer a viable established choice. For new decisions, use an approved canonical
default when one exists; otherwise present a concise menu with tradeoffs. Record
durable choices and exceptions in an ADR or Spec Kit `research.md`. Never promote
a tutorial dependency into doctrine without review.

## Validation And Reporting

Keep structural validation, rule conformance, and operator forward tests
separate. The structural validator never executes catalog commands. After
approval, inspect, author, and run the domain-specific conformance cases; do not
invent them from a draft scaffold. Run the validator documented in
`references/standards-source.md` and validate this operator with the
skill-creator validator after editing it. Report changed files, exact checks and
results, skipped checks, unresolved conflicts, adopted/draft core, topic, and
profile standards, integration status, and project snapshots that may need deliberate refresh.
"""


def render_source_reference(config: dict) -> str:
    validator_source = config["_creator_validator"]
    validator = shlex.quote(
        str(Path(config["operator_skill"]["path"]) / "scripts" / "validate_standards_system.py")
    )
    bundle = shlex.quote(config["bundle_path"])
    operator = shlex.quote(config["operator_skill"]["path"])
    return f"""# Standards Source

Canonical bundle:

```text
{config['bundle_path']}
```

Shared operator skill:

```text
{config['operator_skill']['path']}
```

The operator owns workflow. The bundle owns versioned standards, sources,
templates, decisions, and intake history. Project repositories receive copied
snapshots and must never symlink `docs/standards/` to the canonical bundle.

Use Python 3.11+ with PyYAML. Set `SKILL_CREATOR_ROOT` to the trusted
OpenAI skill-creator directory containing `scripts/quick_validate.py` if
outside the default Codex installation. Validate the system with:

```text
python3 {validator} {bundle} --operator {operator} --strict
```

The operator carries this validator copy so validation does not depend on the
creator checkout remaining at its generation-time location.

Validator source at generation: `{validator_source}`

Keep `--strict` and add `--require-active` before activation, apply or refresh.

When `SYSTEM.json` declares `verification.conformance`, structural validation
checks its catalog and evidence links but does not execute commands. After
approval, inspect and run the declared domain commands separately and record
their results in the adoption decision before setting catalog result status to
`passed`.
"""


def render_commands(config: dict, declared_files: list[str]) -> str:
    domain = config["domain"]
    skill_name = config["operator_skill"]["name"]
    refs = "\n".join(f"- `docs/standards/{name}`" for name in declared_files)
    return f"""# {config['standards_name']} Command Guide

{DRAFT_BANNER}

Canonical bundle: `{config['bundle_path']}`

## Bootstrap The Baseline

```text
Use ${skill_name} to bootstrap the {domain['display_name']} standards baseline. Review current official sources and my supplied resources, save intake reports, propose concrete rules and profile boundaries, and stop for approval before adoption.
```

## Activate After Approval

```text
Adopt the approved baseline into {config['bundle_path']}. Record accepted, avoided, and deferred practices, adopt at least one non-integration standard, complete and run the conformance catalog, update every version/status surface, run active validation, and forward-test before installation is called ready.
```

## Apply To A Project

Do not run while `STATUS` is `draft`. Once active, expected snapshot candidates
come only from adopted manifest entries:

{refs}

```text
Use ${skill_name} to apply the adopted {domain['display_name']} standards to this repository. Inspect the repo first, preserve existing guidance and packages, select applicable adopted standards and profiles, copy versioned snapshots, and show conflicts before broad changes.
```

## Refresh, Review, And Decide

- Refresh by comparing canonical text, project snapshots, and local deviations.
- Use `$standards-resource-review` before changing canonical rules from a source.
- Give proposed normative rules one owner and validation plan; populate
  `conformance/rules.json` only after approval.
- Record durable package, toolchain, platform, and architecture choices in an ADR
  or Spec Kit `research.md`.
- Update source registry, decision record, changelog, versions, statuses, and
  affected standard files as one coherent canonical change.

## Do Not

- Do not apply a draft system or draft standards entry.
- Do not overwrite existing project instructions or silent local deviations.
- Do not infer domain rules from this structural scaffold.
- Do not claim conformance from an empty catalog or unexecuted command.
- Do not treat tutorial package choices as doctrine.
- Do not symlink project standards to the canonical bundle.
"""


def render_agents_template(config: dict, declared_files: list[str]) -> str:
    refs = "\n".join(f"- `docs/standards/{name}`" for name in declared_files)
    return f"""# {config['standards_name']}

{DRAFT_BANNER}

Do not use this project template until the canonical system is active. When
activating, remove this warning and retain only adopted, applicable references:

{refs}

Preserve project-local instructions and viable conventions. Record durable
package, toolchain, platform, architecture, and standards-exception decisions in
an ADR or Spec Kit `research.md`.
"""


def render_constitution_template(config: dict, declared_files: list[str]) -> str:
    refs = "\n".join(f"- `docs/standards/{name}`" for name in declared_files)
    return f"""# {config['standards_name']} Constitution Snippet

{DRAFT_BANNER}

After activation, merge concise normative references into an existing
constitution; never replace project governance:

{refs}

Plans must record PASS/FAIL/N/A for applicable adopted gates. A failure must be
resolved or documented with its reason, safer alternative, impact, and approval
path. Keep detailed implementation guidance in `docs/standards/`.
"""


def render_plan_template(config: dict, declared_files: list[str]) -> str:
    refs = "\n".join(f"  - `docs/standards/{name}`" for name in declared_files)
    return f"""# {config['standards_name']} Spec Kit Plan Override

{DRAFT_BANNER}

After activation, merge this into the active plan template.

## Standards Check

- Read the constitution and adopted applicable standards:
{refs}
- Record PASS/FAIL/N/A for scope, architecture, correctness, security,
  dependencies, testing, tooling, operations, and documented exceptions.
- Resolve FAIL items before implementation or record an approved exception.
- Re-run the check after design and before task generation.
"""


def render_tasks_template(config: dict) -> str:
    return f"""# {config['standards_name']} Spec Kit Tasks Override

{DRAFT_BANNER}

After activation, generated tasks must include applicable implementation and
verification work for adopted standards, negative paths, security boundaries,
tests, formatting/linting, builds, CI, documentation, and decision records.

Carry each applicable plan gate forward as PASS/FAIL/N/A. Add resolution work
for every FAIL item or link its approved exception before implementation closes.

Order tasks so contracts, decisions, and executable verification precede or
accompany implementation rather than becoming unnamed cleanup.
"""


def locate_skill_creator(explicit: str | None) -> Path:
    explicit = explicit or os.environ.get("SKILL_CREATOR_ROOT")
    if explicit:
        root = Path(explicit).expanduser().resolve()
    else:
        codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
        root = codex_home / "skills" / ".system" / "skill-creator"
    for name in ("init_skill.py", "quick_validate.py", "generate_openai_yaml.py"):
        script = root / "scripts" / name
        if not script.is_file():
            raise CreationError(
                f"Missing {script}. Set SKILL_CREATOR_ROOT or --skill-creator-root "
                "to the official skill-creator directory."
            )
    try:
        import yaml
    except ImportError as exc:
        raise CreationError("Install PyYAML in the Python environment running the creator.") from exc
    return root


def build_config(args: argparse.Namespace) -> dict:
    domain_slug = validate_slug(args.domain_slug, "domain slug")
    operator_name = validate_slug(
        args.operator_name or f"{domain_slug}-standards", "operator name"
    )
    display_name = args.display_name.strip()
    if not display_name or len(display_name) > 32 or any(ord(ch) < 32 for ch in display_name):
        raise CreationError("display name must be 1-32 printable characters")
    if (
        not args.owner_label.strip()
        or len(args.owner_label.strip()) > 40
        or any(ord(ch) < 32 for ch in args.owner_label)
    ):
        raise CreationError("owner label must be 1-40 printable characters")
    standards_name = (
        display_name if display_name.lower().endswith("standards") else f"{display_name} Standards"
    )
    owner_label = args.owner_label.strip()

    profiles = [parse_named_item(value, "profile slug") for value in args.profile]
    topics = [parse_named_item(value, "topic slug") for value in args.topic]
    reserved = {f"core-{domain_slug}", "spec-kit"}
    seen: set[str] = set()
    for item in profiles + topics:
        if item["slug"] in reserved:
            raise CreationError(f"reserved standard slug: {item['slug']}")
        if item["slug"] in seen:
            raise CreationError(f"duplicate standard slug: {item['slug']}")
        seen.add(item["slug"])

    version_match = SEMVER_RE.fullmatch(args.draft_version)
    prerelease = version_match.group(4) if version_match else None
    if not version_match or not prerelease or "draft" not in prerelease.lower():
        raise CreationError("draft version must be valid SemVer with a draft prerelease")
    try:
        dt.date.fromisoformat(args.date)
    except ValueError as exc:
        raise CreationError("date must be YYYY-MM-DD") from exc

    skill_root = Path(args.skill_root).expanduser().resolve()
    standards_root = Path(args.standards_root).expanduser().resolve()
    operator_path = skill_root / operator_name
    bundle_path = standards_root / domain_slug
    link_roots = [Path(value).expanduser().resolve() for value in args.link_root]

    core = {
        "slug": f"core-{domain_slug}",
        "display_name": f"Core {display_name}",
        "file": f"core-{domain_slug}.md",
        "status": "draft",
        "required": True,
        "source_ids": [],
        "applies_when": [],
    }
    for item in profiles + topics:
        item.update({"status": "draft", "required": False, "applies_when": []})

    return {
        "schema_version": 1,
        "domain": {
            "slug": domain_slug,
            "display_name": display_name,
            "owner_label": owner_label,
        },
        "standards_name": standards_name,
        "status": "draft",
        "version": args.draft_version,
        "generated_on": args.date,
        "bundle_path": str(bundle_path),
        "operator_skill": {"name": operator_name, "path": str(operator_path)},
        "standards": {
            "core": core,
            "profiles": profiles,
            "topics": topics,
            "spec_kit": {
                "enabled": not args.no_spec_kit,
                "file": "spec-kit.md" if not args.no_spec_kit else None,
                "status": "draft" if not args.no_spec_kit else None,
                "source_ids": [],
                "required": False,
                "applies_when": [".specify/ exists or Spec Kit integration is requested"] if not args.no_spec_kit else [],
            },
        },
        "baseline_decision_record": None,
        "repository_signals": [],
        "decision_areas": [],
        "verification": {
            "commands": [],
            "forward_tests": [],
            "conformance": {
                "schema_version": 1,
                "catalog": "conformance/rules.json",
                "run_commands": [],
            },
        },
        "discovery_links": [str(root / operator_name) for root in link_roots],
        "_paths": {
            "skill_root": skill_root,
            "standards_root": standards_root,
            "operator_path": operator_path,
            "bundle_path": bundle_path,
            "link_roots": link_roots,
        },
    }


def public_config(config: dict) -> dict:
    return {key: value for key, value in config.items() if not key.startswith("_")}


def render_bundle(bundle: Path, config: dict) -> None:
    public = public_config(config)
    domain = config["domain"]
    version = config["version"]
    standards_name = config["standards_name"]

    write_text(bundle / "STATUS", "draft")
    write_text(bundle / "VERSION", version)
    write_text(bundle / "SYSTEM.json", json.dumps(public, indent=2, ensure_ascii=False))
    write_text(
        bundle / "sources.yml",
        "\n".join(
            [
                f"standards_version: {yaml_string(version)}",
                'bundle_status: "draft"',
                f"last_updated: {yaml_string(config['generated_on'])}",
                "sources: []",
            ]
        ),
    )
    write_text(
        bundle / "CHANGELOG.md",
        f"""# {standards_name} Changelog

## {version} - {config['generated_on']}

- Created the governed draft structure.
- Added an empty domain-neutral conformance catalog.
- No domain rules or profiles have been adopted.
""",
    )
    write_text(
        bundle / "conformance" / "README.md",
        f"""# {standards_name} Conformance

{DRAFT_BANNER}

This directory maps approved normative rule IDs to focused validation. The
structural scaffold contains no domain tests and proves no technical rule.

Use this catalog as the concept map. Group by topic using the owning section
in `location`. The stable key is `id`, even if the section moves. Keep one
definition and link related topics to it. Record the bundle version, related
IDs, candidate decisions and any distribution destinations in intake records.
Use source_ids to trace evidence without copying source material.

Keep rule markers in adopted standards as:

```text
<!-- rule-id: {domain['slug'].upper()}-PROFILE-CONCERN-001 -->
```

After approval, record each rule once in `rules.json`. Use one validation kind:
`executable-fixture`, `static-analysis`, `project-command`,
`review-scenario`, or `decision-review`. Executable and static cases live under
`conformance/cases/`; review cases live under `conformance/scenarios/`.
Fixture bytes in both directories may use any encoding or line endings.
Keep symlinks out of both directories.

Use this rule shape:

```json
{{
  "id": "{domain['slug'].upper()}-PROFILE-CONCERN-001",
  "owner": "declared-standard-slug",
  "location": "standards/owner-file.md#real-section-anchor",
  "source_ids": ["approved-source-id"],
  "applies_when": ["explicit profile, platform, and condition"],
  "validation": {{
    "kind": "executable-fixture",
    "artifact": "conformance/cases/focused-case",
    "commands": ["exact reviewed command"],
    "assertions": ["observable expected behavior"]
  }}
}}
```

`static-analysis` also requires an artifact, commands, and assertions.
`project-command` requires commands and assertions. `review-scenario` requires a
scenario artifact, assertions, and `automation_reason`. `decision-review`
requires a procedure, assertions, and `automation_reason`. Every validation
command must also appear exactly in
`SYSTEM.json.verification.conformance.run_commands`.

The domain operator must inspect and run every declared command. The structural
validator checks catalog integrity and evidence links but never executes catalog
commands. For a failed draft review use status `failed` and `Outcome: failed`.
Mark individual results `passed` or `failed` as observed. When listing results,
include the failure. Failed evidence cannot activate a system.

Set both result records to `passed` only after the dated evidence
report contains these exact, unquoted machine-checkable lines:

```text
## Integration Consistency Gate
Standards-Version: <exact VERSION value>
Outcome: passed
Rule: {domain['slug'].upper()}-PROFILE-CONCERN-001 | Owner: declared-standard-slug | Result: passed

## Validation And Consistency Evidence
Standards-Version: <exact VERSION value>
Outcome: passed
Rule: {domain['slug'].upper()}-PROFILE-CONCERN-001 | Result: passed
Command: exact reviewed command | Result: passed
```

Repeat the rule lines for every catalog rule and the command line for every
declared run command. Keep explanatory prose outside those H2 sections.
Conformance artifacts remain canonical and are not copied into project
repositories by default.
""",
    )
    write_text(
        bundle / "conformance" / "rules.json",
        json.dumps(
            {
                "schema_version": 1,
                "standards_version": version,
                "integration_consistency": {
                    "status": "pending",
                    "checked_on": None,
                    "evidence": None,
                },
                "validation_result": {
                    "status": "pending",
                    "checked_on": None,
                    "evidence": None,
                },
                "rules": [],
            },
            indent=2,
            ensure_ascii=False,
        ),
    )

    core = config["standards"]["core"]
    write_text(
        bundle / "standards" / core["file"],
        render_standard(standards_name, domain["display_name"], version, core, core=True),
    )
    for item in config["standards"]["profiles"] + config["standards"]["topics"]:
        write_text(
            bundle / "standards" / item["file"],
            render_standard(standards_name, domain["display_name"], version, item),
        )
    if config["standards"]["spec_kit"]["enabled"]:
        write_text(
            bundle / "standards" / "spec-kit.md",
            render_spec_kit(standards_name, domain["display_name"], version),
        )

    declared = [core["file"]] + [
        item["file"]
        for item in config["standards"]["profiles"] + config["standards"]["topics"]
    ]
    if config["standards"]["spec_kit"]["enabled"]:
        declared.append("spec-kit.md")

    write_text(bundle / "COMMANDS.md", render_commands(config, declared))
    write_text(
        bundle / "intake" / "README.md",
        f"""# {standards_name} Source Intake

Use `$standards-resource-review` before proposing canonical rules from external
material. Prefer current primary or official sources, distinguish normative
authority from examples, and record source scope, freshness, licensing, and
conflicts.

Save dated reviews and adoption decisions in `intake/reports/`. Add every source
used by an adopted standard to `sources.yml` with a unique ID, title, kind,
owner, locator, license where applicable, checked date, status, topics, review
report, and adoption record. The baseline decision must record accepted,
adapted, avoided, deferred, and contextual practices. Include separate H2 sections
for Profile and Portability Boundaries and Architecture Decisions (including
package and toolchain choices). Record the version rationale,
Integration Consistency Gate, Validation Plan, and executed validation evidence
using the exact outcome fields documented in `conformance/README.md`.

Do not copy long or unlicensed passages. A review may produce proposals, but
only explicit user approval may move a rule or profile to `adopted` or populate
the conformance catalog with normative rules.
""",
    )
    write_text(
        bundle / "templates" / f"AGENTS.{domain['slug']}.md",
        render_agents_template(config, declared),
    )
    if config["standards"]["spec_kit"]["enabled"]:
        write_text(
            bundle / "templates" / f"constitution-{domain['slug']}.md",
            render_constitution_template(config, declared),
        )
        write_text(
            bundle / "templates" / "speckit-plan-override.md",
            render_plan_template(config, declared),
        )
        write_text(
            bundle / "templates" / "speckit-tasks-override.md",
            render_tasks_template(config),
        )
    reports = bundle / "intake" / "reports"
    reports.mkdir(parents=True, exist_ok=True)
    write_text(reports / ".gitkeep", "")


def render_operator(operator: Path, config: dict) -> None:
    write_text(operator / "SKILL.md", render_operator_skill(config))
    write_text(
        operator / "references" / "standards-source.md",
        render_source_reference(config),
    )
    validator_target = operator / "scripts" / "validate_standards_system.py"
    validator_target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(config["_creator_validator"], validator_target)


def create_system(args: argparse.Namespace) -> dict:
    config = build_config(args)
    paths = config["_paths"]
    skill_creator = locate_skill_creator(args.skill_creator_root)
    validator = Path(__file__).with_name("validate_standards_system.py")
    if not validator.is_file():
        raise CreationError(f"validator script not found: {validator}")
    config["_creator_validator"] = str(validator.resolve())

    collisions = [paths["operator_path"], paths["bundle_path"]]
    collisions += [root / config["operator_skill"]["name"] for root in paths["link_roots"]]
    for index, left in enumerate(collisions):
        for right in collisions[index + 1 :]:
            if left == right or left in right.parents or right in left.parents:
                raise CreationError(
                    f"artifact destinations must be distinct and non-overlapping: {left} and {right}"
                )
    for target in collisions:
        if lexists(target):
            raise CreationError(f"refusing to overwrite existing path or symlink: {target}")

    plan = {
        "domain": config["domain"]["slug"],
        "operator": str(paths["operator_path"]),
        "bundle": str(paths["bundle_path"]),
        "links": config["discovery_links"],
        "status": "draft",
        "version": config["version"],
        "profiles": [item["slug"] for item in config["standards"]["profiles"]],
        "topics": [item["slug"] for item in config["standards"]["topics"]],
        "spec_kit": config["standards"]["spec_kit"]["enabled"],
        "conformance": "conformance/rules.json",
        "standard_files": [
            config["standards"]["core"]["file"],
            *[
                item["file"]
                for item in config["standards"]["profiles"] + config["standards"]["topics"]
            ],
            *(["spec-kit.md"] if config["standards"]["spec_kit"]["enabled"] else []),
        ],
        "validation": {"performed": False, "diagnostics": []},
    }
    if args.dry_run:
        return {"dry_run": True, **plan}

    paths["skill_root"].mkdir(parents=True, exist_ok=True)
    paths["standards_root"].mkdir(parents=True, exist_ok=True)
    transaction = uuid.uuid4().hex
    lock = paths["standards_root"] / f".{config['domain']['slug']}.standards-system.lock"
    stage_skill_parent = paths["skill_root"] / f".{config['operator_skill']['name']}.stage-{transaction}"
    stage_bundle = paths["standards_root"] / f".{config['domain']['slug']}.stage-{transaction}"
    stage_operator = stage_skill_parent / config["operator_skill"]["name"]
    created_links: list[Path] = []
    bundle_committed = False
    operator_committed = False
    lock_fd: int | None = None

    try:
        try:
            lock_fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            os.write(lock_fd, str(os.getpid()).encode("ascii"))
        except FileExistsError as exc:
            raise CreationError(f"another creation may be running; lock exists: {lock}") from exc

        subprocess.run(
            [
                sys.executable,
                str(skill_creator / "scripts" / "init_skill.py"),
                config["operator_skill"]["name"],
                "--path",
                str(stage_skill_parent),
                "--resources",
                "references",
                "--interface",
                f"display_name={config['standards_name']}",
                "--interface",
                f"short_description=Govern {config['domain']['display_name']} engineering standards",
                "--interface",
                (
                    f"default_prompt=Use ${config['operator_skill']['name']} to inspect "
                    f"the {config['domain']['display_name']} standards status, bootstrap "
                    "a draft baseline when needed, or apply approved standards when active."
                ),
            ],
            check=True,
            text=True,
            capture_output=True,
        )
        render_operator(stage_operator, config)
        render_bundle(stage_bundle, config)

        result = subprocess.run(
            [
                sys.executable,
                str(validator),
                str(stage_bundle),
                "--operator",
                str(stage_operator),
                "--expected-bundle-path",
                str(paths["bundle_path"]),
                "--expected-operator-path",
                str(paths["operator_path"]),
                "--skill-creator-root",
                str(skill_creator),
                "--defer-links",
                "--strict",
                "--json",
            ],
            text=True,
            capture_output=True,
        )
        if result.returncode != 0:
            detail = (result.stdout + "\n" + result.stderr).strip()
            raise CreationError(f"staged validation failed:\n{detail}")

        for target in collisions:
            if lexists(target):
                raise CreationError(f"collision appeared during creation: {target}")

        stage_bundle.rename(paths["bundle_path"])
        bundle_committed = True
        stage_operator.rename(paths["operator_path"])
        operator_committed = True

        for root in paths["link_roots"]:
            root.mkdir(parents=True, exist_ok=True)
            link = root / config["operator_skill"]["name"]
            if lexists(link):
                raise CreationError(f"link collision appeared during creation: {link}")
            link.symlink_to(paths["operator_path"])
            created_links.append(link)

        result = subprocess.run(
            [
                sys.executable,
                str(validator),
                str(paths["bundle_path"]),
                "--operator",
                str(paths["operator_path"]),
                "--skill-creator-root",
                str(skill_creator),
                "--strict",
                "--json",
            ],
            text=True,
            capture_output=True,
        )
        if result.returncode != 0:
            detail = (result.stdout + "\n" + result.stderr).strip()
            raise CreationError(f"post-commit validation failed:\n{detail}")

        try:
            validation = json.loads(result.stdout)
        except json.JSONDecodeError as exc:
            raise CreationError(f"validator returned invalid JSON: {exc}") from exc

        return {
            "dry_run": False,
            **plan,
            "validation": {"performed": True, **validation},
        }
    except (Exception, KeyboardInterrupt):
        for link in reversed(created_links):
            if link.is_symlink():
                link.unlink()
        if operator_committed and paths["operator_path"].is_dir():
            shutil.rmtree(paths["operator_path"])
        if bundle_committed and paths["bundle_path"].is_dir():
            shutil.rmtree(paths["bundle_path"])
        raise
    finally:
        if lock_fd is not None:
            os.close(lock_fd)
            if lexists(lock) and lock.is_file():
                lock.unlink()
        if stage_skill_parent.is_dir():
            shutil.rmtree(stage_skill_parent)
        if stage_bundle.is_dir():
            shutil.rmtree(stage_bundle)


def parser() -> argparse.ArgumentParser:
    default_agents = Path(os.environ.get("AGENTS_HOME", Path.home() / ".agents"))
    p = argparse.ArgumentParser(
        description="Create a governed draft standards bundle and operator skill."
    )
    p.add_argument("domain_slug", help="lowercase hyphenated domain identifier")
    p.add_argument(
        "--display-name",
        required=True,
        help="human-facing domain name (1-32 printable characters)",
    )
    p.add_argument("--profile", action="append", default=[], metavar="SLUG=DISPLAY")
    p.add_argument("--topic", action="append", default=[], metavar="SLUG=DISPLAY")
    p.add_argument("--operator-name", help="default: <domain_slug>-standards")
    p.add_argument("--owner-label", default="Team")
    p.add_argument("--skill-root", default=str(default_agents / "skills"))
    p.add_argument("--standards-root", default=str(default_agents / "standards"))
    p.add_argument("--skill-creator-root")
    p.add_argument("--draft-version", default="0.1.0-draft.0")
    p.add_argument("--date", default=dt.date.today().isoformat())
    p.add_argument("--link-root", action="append", default=[], help="create discovery symlink")
    p.add_argument("--no-spec-kit", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--json", action="store_true", dest="json_output")
    return p


def main() -> int:
    args = parser().parse_args()
    try:
        result = create_system(args)
    except (CreationError, argparse.ArgumentTypeError, subprocess.CalledProcessError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    if args.json_output:
        print(json.dumps(result, indent=2))
    else:
        mode = "Dry run" if result["dry_run"] else "Created"
        print(f"{mode}: {result['domain']} standards system")
        print(f"Operator: {result['operator']}")
        print(f"Bundle:   {result['bundle']}")
        print(f"Status:   {result['status']} ({result['version']})")
        print(f"Profiles: {', '.join(result['profiles']) or '(none)'}")
        print(f"Topics:   {', '.join(result['topics']) or '(none)'}")
        print(f"Spec Kit: {'enabled' if result['spec_kit'] else 'disabled'}")
        validation = result["validation"]
        if validation["performed"]:
            print(f"Validation: {'passed' if validation.get('valid') else 'failed'}")
            for item in validation.get("diagnostics", []):
                print(
                    f"  {item['level'].upper()} [{item['code']}]: "
                    f"{item['message']}"
                )
        else:
            print("Validation: deferred until creation")
        for link in result["links"]:
            print(f"Link:     {link}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
