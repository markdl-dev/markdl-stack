#!/usr/bin/env python3
"""Regression tests for the standards-system creator and validator."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import create_standards_system as creator
import validate_standards_system as validator


SCRIPTS = Path(__file__).resolve().parent
CREATE = SCRIPTS / "create_standards_system.py"
VALIDATE = SCRIPTS / "validate_standards_system.py"


class StandardsSystemTests(unittest.TestCase):
    maxDiff = 4000

    def run_command(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, *args],
            text=True,
            capture_output=True,
        )

    def create(
        self,
        root: Path,
        *,
        domain: str = "rust",
        display: str = "Rust",
        extra: tuple[str, ...] = (),
    ) -> subprocess.CompletedProcess[str]:
        return self.run_command(
            str(CREATE),
            domain,
            "--display-name",
            display,
            "--skill-root",
            str(root / "skills"),
            "--standards-root",
            str(root / "standards"),
            "--date",
            "2026-07-11",
            *extra,
            "--json",
        )

    def validate(
        self,
        root: Path,
        *,
        domain: str = "rust",
        operator: str = "rust-standards",
        extra: tuple[str, ...] = (),
    ) -> subprocess.CompletedProcess[str]:
        return self.run_command(
            str(VALIDATE),
            str(root / "standards" / domain),
            "--operator",
            str(root / "skills" / operator),
            *extra,
        )

    def assert_no_traceback(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertNotIn("Traceback", result.stdout + result.stderr)

    def create_synthetic_active(
        self,
        root: Path,
        *,
        conformance: bool = True,
    ) -> tuple[Path, Path]:
        created = self.create(
            root,
            domain="widget",
            display="Synthetic Widget",
            extra=("--no-spec-kit",),
        )
        self.assertEqual(created.returncode, 0, created.stderr)
        bundle = root / "standards" / "widget"
        operator = root / "skills" / "widget-standards"
        record = "intake/reports/2026-07-11-synthetic-baseline.md"
        command = "test -f SYNTHETIC_WIDGET"

        (bundle / "STATUS").write_text("active\n", encoding="utf-8")
        (bundle / "VERSION").write_text("0.1.0\n", encoding="utf-8")
        manifest_path = bundle / "SYSTEM.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["status"] = "active"
        manifest["version"] = "0.1.0"
        manifest["standards"]["core"]["status"] = "adopted"
        manifest["standards"]["core"]["source_ids"] = ["synthetic-decision"]
        manifest["baseline_decision_record"] = record
        manifest["repository_signals"] = ["SYNTHETIC_WIDGET exists"]
        manifest["decision_areas"] = ["Synthetic marker contents"]
        manifest["verification"] = {
            "commands": [command],
            "forward_tests": ["Apply to a disposable repository with the marker"],
        }
        if conformance:
            manifest["verification"]["conformance"] = {
                "schema_version": 1,
                "catalog": "conformance/rules.json",
                "run_commands": [command],
            }
        manifest_path.write_text(
            json.dumps(manifest, indent=2) + "\n",
            encoding="utf-8",
        )

        (bundle / "sources.yml").write_text(
            'standards_version: "0.1.0"\n'
            'bundle_status: "active"\n'
            'last_updated: "2026-07-11"\n'
            'sources:\n'
            '  - id: "synthetic-decision"\n'
            '    title: "Synthetic fixture decision"\n'
            '    kind: "explicit-user-decision"\n'
            '    owner: "Test fixture"\n'
            f'    decision_record: "{record}"\n'
            '    checked_on: "2026-07-11"\n'
            '    freshness: "Current only for this test run"\n'
            '    status: "approved"\n'
            '    topics: ["core", "synthetic"]\n'
            f'    review_report: "{record}"\n',
            encoding="utf-8",
        )
        (bundle / record).write_text(
            "# Synthetic Baseline Decision\n\n"
            "## Scope\n\nDisposable test fixture only.\n\n"
            "## Evidence\n\nExplicit synthetic test decision.\n\n"
            "## Accepted\n\nThe marker rule.\n\n"
            "## Adapted\n\nNone.\n\n"
            "## Avoided\n\nAll real-world claims.\n\n"
            "## Deferred\n\nAll packages and platforms.\n\n"
            "## Profile and Portability Boundaries\n\nDisposable fixture only.\n\n"
            "## Architecture Decisions\n\nNo dependencies required.\n\n"
            "## Files Changed\n\nFixture canonical files.\n\n"
            "## Integration Consistency Gate\n\n"
            "Standards-Version: 0.1.0\n"
            "Outcome: passed\n"
            "Rule: WIDGET-CORE-MARKER-001 | Owner: core-widget | Result: passed\n\n"
            "## Validation And Consistency Evidence\n\n"
            "Standards-Version: 0.1.0\n"
            "Outcome: passed\n"
            "Rule: WIDGET-CORE-MARKER-001 | Result: passed\n"
            "Command: test -f SYNTHETIC_WIDGET | Result: passed\n\n"
            "## Unresolved Risks\n\nNone outside the disposable fixture.\n\n"
            "## Version Rationale\n\nFirst approved synthetic baseline at 0.1.0.\n",
            encoding="utf-8",
        )
        marker = (
            "<!-- rule-id: WIDGET-CORE-MARKER-001 -->\n\n"
            if conformance
            else ""
        )
        (bundle / "standards" / "core-widget.md").write_text(
            "# Core Synthetic Widget Standards\n\n"
            "Bundle version: Synthetic Widget Standards v0.1.0\n"
            "File last changed in: 0.1.0\n"
            "Status: adopted\n"
            "Applied: canonical source\n"
            "Profile: core-widget\n"
            "Local modifications: none\n\n"
            "## Scope\n\nDisposable repositories with `SYNTHETIC_WIDGET`.\n\n"
            "## Precedence\n\nExplicit test and repository instructions prevail.\n\n"
            "## Requirements\n\n"
            f"{marker}"
            "The synthetic marker must exist.\n\n"
            "## Verification\n\nRun `test -f SYNTHETIC_WIDGET`.\n\n"
            "## Decision Boundaries\n\nOther marker semantics need another decision.\n\n"
            "## Exceptions And Boundaries\n\nNo real-world use is in scope.\n",
            encoding="utf-8",
        )
        (bundle / "templates" / "AGENTS.widget.md").write_text(
            "# Synthetic Widget Standards\n\n"
            "Adopted snapshot:\n\n"
            "- `docs/standards/core-widget.md`\n\n"
            "Preserve project-local governance and deviations.\n",
            encoding="utf-8",
        )
        (bundle / "COMMANDS.md").write_text(
            "# Synthetic Widget Standards Command Guide\n\n"
            f"Canonical bundle: `{manifest['bundle_path']}`\n\n"
            "## Active Baseline\n\nOnly the synthetic core is adopted.\n\n"
            "## Apply\n\n- `docs/standards/core-widget.md`\n\n"
            "## Refresh And Intake\n\nCompare local deviations and review sources before changes.\n",
            encoding="utf-8",
        )
        (bundle / "CHANGELOG.md").write_text(
            "# Synthetic Widget Standards Changelog\n\n"
            "## 0.1.0 - 2026-07-11\n\n- Adopted the synthetic fixture core.\n\n"
            "## 0.1.0-draft.0 - 2026-07-11\n\n- Created the draft.\n",
            encoding="utf-8",
        )

        if conformance:
            (bundle / "conformance" / "rules.json").write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "standards_version": "0.1.0",
                        "integration_consistency": {
                            "status": "passed",
                            "checked_on": "2026-07-11",
                            "evidence": record,
                        },
                        "validation_result": {
                            "status": "passed",
                            "checked_on": "2026-07-11",
                            "evidence": record,
                        },
                        "rules": [
                            {
                                "id": "WIDGET-CORE-MARKER-001",
                                "owner": "core-widget",
                                "location": "standards/core-widget.md#requirements",
                                "source_ids": ["synthetic-decision"],
                                "applies_when": [
                                    "A disposable repository declares the synthetic marker contract"
                                ],
                                "validation": {
                                    "kind": "project-command",
                                    "commands": [command],
                                    "assertions": [
                                        "The SYNTHETIC_WIDGET marker exists"
                                    ],
                                },
                            }
                        ],
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
        else:
            shutil.rmtree(bundle / "conformance")

        return bundle, operator

    def test_dry_run_is_pure_and_reports_inventory(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-dry-run-") as temp:
            root = Path(temp) / "missing"
            result = self.create(
                root,
                extra=(
                    "--profile",
                    "cli=CLI applications",
                    "--topic",
                    "testing=Testing",
                    "--dry-run",
                ),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            plan = json.loads(result.stdout)
            self.assertEqual(plan["profiles"], ["cli"])
            self.assertEqual(plan["topics"], ["testing"])
            self.assertTrue(plan["spec_kit"])
            self.assertIn("spec-kit.md", plan["standard_files"])
            self.assertFalse(root.exists())

    def test_visible_draft_banners(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            bundle = root / "standards/rust"
            paths = [bundle / item for item in (
                "standards/core-rust.md", "templates/AGENTS.rust.md", "COMMANDS.md",
            )]
            originals = {path: path.read_text() for path in paths}
            banner = validator.DRAFT_BANNER
            for hidden in (f"<!-- {banner} -->", f"~~~\n{banner}\n~~~", f"Example: {banner}"):
                with self.subTest(hidden=hidden):
                    for path in paths:
                        path.write_text(originals[path].replace(banner, hidden))
                    result = self.validate(root, extra=("--strict", "--json"))
                    errors = json.loads(result.stdout)["diagnostics"]
                    missing = {Path(e["path"]).name for e in errors if e["code"] == "draft-banner"}
                    self.assertEqual(missing, {path.name for path in paths})

    def test_draft_passes_and_active_gate_rejects(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-draft-") as temp:
            root = Path(temp)
            created = self.create(
                root,
                extra=(
                    "--profile",
                    "cli=CLI applications",
                    "--link-root",
                    str(root / "codex"),
                    "--link-root",
                    str(root / "claude"),
                ),
            )
            self.assertEqual(created.returncode, 0, created.stderr)
            self.assertTrue((root / "codex" / "rust-standards").is_symlink())
            self.assertTrue((root / "claude" / "rust-standards").is_symlink())
            bundle = root / "standards" / "rust"
            manifest = json.loads(
                (bundle / "SYSTEM.json").read_text(encoding="utf-8")
            )
            self.assertEqual(
                manifest["verification"]["conformance"]["catalog"],
                "conformance/rules.json",
            )
            catalog = json.loads(
                (bundle / "conformance" / "rules.json").read_text(encoding="utf-8")
            )
            self.assertEqual(catalog["rules"], [])
            self.assertEqual(
                catalog["integration_consistency"]["status"],
                "pending",
            )
            self.assertEqual(catalog["validation_result"]["status"], "pending")
            conformance_readme = (
                bundle / "conformance" / "README.md"
            ).read_text(encoding="utf-8")
            for required_term in (
                '"source_ids"',
                '"applies_when"',
                '"assertions"',
                "automation_reason",
                "verification.conformance.run_commands",
                "Standards-Version:",
                "Outcome: passed",
                "Rule:",
                "Command:",
            ):
                self.assertIn(required_term, conformance_readme)
            spec_kit = (bundle / "standards" / "spec-kit.md").read_text(
                encoding="utf-8"
            )
            self.assertIn("non-integration\ndomain standard is adopted", spec_kit)
            operator = root / "skills" / "rust-standards"
            operator_text = (operator / "SKILL.md").read_text(encoding="utf-8")
            refresh = operator_text.split("## Refresh A Project Snapshot", 1)[1].split("## ", 1)[0]
            for requirement in (
                "adopted, applicable core, topic, and profile standards",
                "integrations already applied",
                "Spec Kit only when enabled and adopted",
                "`.specify/` exists or the user requests it",
                "`spec-kit.md` snapshot, constitution, and plan and tasks overrides",
                "Preserve deviations in snapshots and overrides",
            ):
                self.assertIn(requirement, " ".join(refresh.split()))
            self.assertIn(
                "adopted/draft core, topic, and\nprofile standards",
                operator_text,
            )

            draft = self.validate(root, extra=("--strict",))
            self.assertEqual(draft.returncode, 0, draft.stdout + draft.stderr)
            active = self.validate(root, extra=("--require-active", "--strict"))
            self.assertEqual(active.returncode, 1)
            self.assertIn("active-required", active.stdout)

    def test_generated_operator_carries_portable_validator(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-local-validator-") as temp:
            root = Path(temp)
            created = self.create(root)
            self.assertEqual(created.returncode, 0, created.stderr)
            bundle = root / "standards" / "rust"
            operator = root / "skills" / "rust-standards"
            checklist = (operator / "SKILL.md").read_text()
            self.assertIn("Keep draft banners", checklist)
            self.assertIn("Rewrite `COMMANDS.md`", checklist)
            copied_validator = (
                operator / "scripts" / "validate_standards_system.py"
            )
            self.assertEqual(copied_validator.read_bytes(), VALIDATE.read_bytes())

            source_reference = (
                operator / "references" / "standards-source.md"
            ).read_text(encoding="utf-8")
            documented_command = (
                f"python3 {copied_validator.resolve()} {bundle.resolve()} "
                f"--operator {operator.resolve()} --strict"
            )
            self.assertIn(documented_command, source_reference)

            local_validation = self.run_command(
                str(copied_validator),
                str(bundle),
                "--operator",
                str(operator),
                "--strict",
            )
            self.assertEqual(
                local_validation.returncode,
                0,
                local_validation.stdout + local_validation.stderr,
            )

    def test_missing_validator_or_stale_recipe_fails_strict(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            operator = root / "skills" / "rust-standards"
            script = operator / "scripts" / VALIDATE.name
            script.rename(root / "saved")
            missing = self.validate(root, extra=("--strict",))
            self.assertEqual(missing.returncode, 1)
            self.assertIn("missing-file", missing.stdout)
            (root / "saved").rename(script)
            ref = operator / "references" / "standards-source.md"
            ref.write_text(ref.read_text().replace(str(script.resolve()), str(VALIDATE)))
            stale = self.validate(root, extra=("--strict",))
            self.assertEqual(stale.returncode, 1)
            self.assertIn("validator-reference", stale.stdout)

    def test_null_adopted_filename_preserves_json_errors(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            manifest = bundle / "SYSTEM.json"
            data = json.loads(manifest.read_text())
            data["standards"]["core"]["file"] = None
            manifest.write_text(json.dumps(data) + "\n")
            result = self.run_command(str(VALIDATE), str(bundle), "--operator",
                                      str(operator), "--require-active", "--strict", "--json")
            self.assertEqual(result.returncode, 1)
            self.assert_no_traceback(result)
            codes = {item["code"] for item in json.loads(result.stdout)["diagnostics"]}
            self.assertIn("standard-file", codes)

    def test_blank_source_records_rejected_separately_from_baseline(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            registry = bundle / "sources.yml"
            original = registry.read_text()
            record = "intake/reports/blank.md"
            for key, content in (("review_report", "\n"), ("adoption_record", " \t\u2003\n")):
                with self.subTest(key=key):
                    (bundle / record).write_text(content, encoding="utf-8")
                    prefix = original.split("    review_report:")[0] if key == "review_report" else original
                    registry.write_text(prefix + f'    {key}: "{record}"\n')
                    result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator), "--strict")
                    self.assertEqual(result.returncode, 1, result.stdout)
                    self.assertIn("empty-source-record", result.stdout)
                    self.assertIn(key, result.stdout)

    def test_schema_versions_require_integer_one(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            for value in (True, 1.0):
                with self.subTest(version=value):
                    for path in (bundle / "SYSTEM.json", bundle / "conformance/rules.json"):
                        document = json.loads(path.read_text(encoding="utf-8"))
                        document["schema_version"] = value
                        if path.name == "SYSTEM.json":
                            document["verification"]["conformance"]["schema_version"] = value
                        path.write_text(json.dumps(document) + "\n", encoding="utf-8")
                    result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator), "--strict")
                    self.assertEqual(result.returncode, 1, result.stdout)
                    for code in ("manifest-schema", "conformance-config", "conformance-schema"):
                        self.assertIn(code, result.stdout)

    def test_incomplete_creator_rejected_before_creation(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            scripts = root / "tool" / "scripts"
            scripts.mkdir(parents=True)
            for missing in ("init_skill.py", "quick_validate.py", "generate_openai_yaml.py"):
                for mode in (("--dry-run",), ()):
                    result = self.create(root, extra=("--skill-creator-root", str(scripts.parent), *mode))
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn(missing, result.stdout + result.stderr)
                    self.assertFalse((root / "skills").exists())
                    self.assertFalse((root / "standards").exists())
                (scripts / missing).touch()

    def test_no_spec_kit_contract(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-no-spec-") as temp:
            root = Path(temp)
            created = self.create(root, extra=("--no-spec-kit",))
            self.assertEqual(created.returncode, 0, created.stderr)
            bundle = root / "standards" / "rust"
            manifest = json.loads((bundle / "SYSTEM.json").read_text(encoding="utf-8"))
            self.assertFalse(manifest["standards"]["spec_kit"]["enabled"])
            self.assertFalse((bundle / "standards" / "spec-kit.md").exists())
            validated = self.validate(root, extra=("--strict",))
            self.assertEqual(validated.returncode, 0, validated.stdout + validated.stderr)

    def test_draft_standard_cannot_own_conformance_rule(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-draft-owner-") as temp:
            root = Path(temp)
            self.assertEqual(
                self.create(root, extra=("--no-spec-kit",)).returncode,
                0,
            )
            bundle = root / "standards" / "rust"
            record = "intake/reports/2026-07-11-draft-decision.md"
            command = "cargo test --test conformance"
            manifest_path = bundle / "SYSTEM.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["standards"]["core"]["source_ids"] = ["synthetic-decision"]
            manifest["verification"]["conformance"]["run_commands"] = [command]
            manifest_path.write_text(
                json.dumps(manifest, indent=2) + "\n",
                encoding="utf-8",
            )
            (bundle / record).write_text(
                "# Draft Decision\n\nCandidate mapping only.\n",
                encoding="utf-8",
            )
            (bundle / "sources.yml").write_text(
                'standards_version: "0.1.0-draft.0"\n'
                'bundle_status: "draft"\n'
                'last_updated: "2026-07-11"\n'
                'sources:\n'
                '  - id: "synthetic-decision"\n'
                '    title: "Synthetic draft decision"\n'
                '    kind: "explicit-user-decision"\n'
                '    owner: "Test fixture"\n'
                f'    decision_record: "{record}"\n'
                '    checked_on: "2026-07-11"\n'
                '    freshness: "Current only for this test run"\n'
                '    status: "approved"\n'
                '    topics: ["core", "synthetic"]\n'
                f'    review_report: "{record}"\n',
                encoding="utf-8",
            )
            standard_path = bundle / "standards" / "core-rust.md"
            standard = standard_path.read_text(encoding="utf-8")
            standard_path.write_text(
                standard.replace(
                    "## Promotion Gate\n",
                    "## Promotion Gate\n\n"
                    "<!-- rule-id: RUST-CORE-DRAFT-001 -->\n",
                ),
                encoding="utf-8",
            )
            catalog_path = bundle / "conformance" / "rules.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            catalog["rules"] = [
                {
                    "id": "RUST-CORE-DRAFT-001",
                    "owner": "core-rust",
                    "location": "standards/core-rust.md#promotion-gate",
                    "source_ids": ["synthetic-decision"],
                    "applies_when": ["The draft candidate is under review"],
                    "validation": {
                        "kind": "project-command",
                        "commands": [command],
                        "assertions": ["The candidate command would pass"],
                    },
                }
            ]
            catalog_path.write_text(
                json.dumps(catalog, indent=2) + "\n",
                encoding="utf-8",
            )

            result = self.validate(root, extra=("--strict",))
            self.assertEqual(result.returncode, 1)
            self.assertIn("conformance-owner", result.stdout)
            self.assert_no_traceback(result)

    def test_collision_preserves_existing_system(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-collision-") as temp:
            root = Path(temp)
            first = self.create(root)
            self.assertEqual(first.returncode, 0, first.stderr)
            manifest = root / "standards" / "rust" / "SYSTEM.json"
            before = manifest.read_bytes()
            second = self.create(root)
            self.assertEqual(second.returncode, 1)
            self.assertIn("refusing to overwrite", second.stderr)
            self.assertEqual(manifest.read_bytes(), before)

    def test_foreign_lock_is_not_removed(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-lock-") as temp:
            root = Path(temp)
            standards_root = root / "standards"
            standards_root.mkdir()
            lock = standards_root / ".rust.standards-system.lock"
            lock.write_text("another process\n", encoding="utf-8")
            result = self.create(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("lock exists", result.stderr)
            self.assertEqual(lock.read_text(encoding="utf-8"), "another process\n")

    def test_synthetic_active_baseline_passes_strict_validation(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-active-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("PASS", result.stdout)

    def test_pending_conformance_blocks_active_system(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-pending-conformance-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            catalog_path = bundle / "conformance" / "rules.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            catalog["validation_result"] = {
                "status": "pending",
                "checked_on": None,
                "evidence": None,
            }
            catalog_path.write_text(
                json.dumps(catalog, indent=2) + "\n",
                encoding="utf-8",
            )

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("conformance-result", result.stdout)
            self.assert_no_traceback(result)

    def test_explicit_null_conformance_is_not_legacy_absence(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-null-conformance-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            manifest_path = bundle / "SYSTEM.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["verification"]["conformance"] = None
            manifest_path.write_text(
                json.dumps(manifest, indent=2) + "\n",
                encoding="utf-8",
            )
            shutil.rmtree(bundle / "conformance")

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("conformance-config", result.stdout)
            self.assert_no_traceback(result)

    def test_content_free_conformance_evidence_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-empty-evidence-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            empty_record = "intake/reports/2026-07-11-empty-evidence.md"
            (bundle / empty_record).write_text(
                "# Nothing Recorded\n",
                encoding="utf-8",
            )
            catalog_path = bundle / "conformance" / "rules.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            catalog["integration_consistency"]["evidence"] = empty_record
            catalog["validation_result"]["evidence"] = empty_record
            catalog_path.write_text(
                json.dumps(catalog, indent=2) + "\n",
                encoding="utf-8",
            )

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("conformance-evidence", result.stdout)
            self.assert_no_traceback(result)

    def test_contradictory_conformance_evidence_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-failed-evidence-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            record = bundle / "intake" / "reports" / "2026-07-11-synthetic-baseline.md"
            evidence = record.read_text(encoding="utf-8")
            record.write_text(
                evidence.replace(
                    "Command: test -f SYNTHETIC_WIDGET | Result: passed\n",
                    "Command: test -f SYNTHETIC_WIDGET | Result: passed\n"
                    "The declared command failed during the recorded run.\n",
                ),
                encoding="utf-8",
            )

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("failed or incomplete outcome", result.stdout)
            self.assert_no_traceback(result)

    def test_failure_word_inside_structured_command_does_not_false_fail(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-command-name-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            old_command = "test -f SYNTHETIC_WIDGET"
            new_command = "grep '<!-- rule-id:' standards/core-widget.md && pytest tests/test_failure.py"

            manifest_path = bundle / "SYSTEM.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["verification"]["commands"] = [new_command]
            manifest["verification"]["conformance"]["run_commands"] = [new_command]
            manifest_path.write_text(
                json.dumps(manifest, indent=2) + "\n",
                encoding="utf-8",
            )

            catalog_path = bundle / "conformance" / "rules.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            catalog["rules"][0]["validation"]["commands"] = [new_command]
            catalog_path.write_text(
                json.dumps(catalog, indent=2) + "\n",
                encoding="utf-8",
            )

            record = bundle / "intake" / "reports" / "2026-07-11-synthetic-baseline.md"
            record.write_text(
                record.read_text(encoding="utf-8").replace(
                    f"Command: {old_command} | Result: passed",
                    f"Command: {new_command} | Result: passed",
                ),
                encoding="utf-8",
            )

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("PASS", result.stdout)

    def test_conformance_evidence_requires_exact_version_and_coverage(self) -> None:
        mutations = (
            (
                "wrong-version",
                lambda evidence: evidence.replace(
                    "Standards-Version: 0.1.0",
                    "Standards-Version: 9.9.9",
                    1,
                ),
            ),
            (
                "missing-rule-result",
                lambda evidence: evidence.replace(
                    "Rule: WIDGET-CORE-MARKER-001 | Result: passed\n",
                    "",
                ),
            ),
            (
                "duplicate-command-result",
                lambda evidence: evidence.replace(
                    "Command: test -f SYNTHETIC_WIDGET | Result: passed\n",
                    "Command: test -f SYNTHETIC_WIDGET | Result: passed\n"
                    "Command: test -f SYNTHETIC_WIDGET | Result: passed\n",
                ),
            ),
        )
        for label, mutate in mutations:
            with self.subTest(label=label):
                with tempfile.TemporaryDirectory(
                    prefix=f"standards-evidence-{label}-"
                ) as temp:
                    root = Path(temp)
                    bundle, operator = self.create_synthetic_active(root)
                    record = (
                        bundle
                        / "intake"
                        / "reports"
                        / "2026-07-11-synthetic-baseline.md"
                    )
                    record.write_text(
                        mutate(record.read_text(encoding="utf-8")),
                        encoding="utf-8",
                    )

                    result = self.run_command(
                        str(VALIDATE),
                        str(bundle),
                        "--operator",
                        str(operator),
                        "--require-active",
                        "--strict",
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("conformance-evidence", result.stdout)
                    self.assert_no_traceback(result)

    def test_malformed_conformance_scalars_fail_without_crashing(self) -> None:
        mutations = (
            (
                "result-status",
                lambda catalog: catalog["integration_consistency"].__setitem__(
                    "status",
                    [],
                ),
            ),
            (
                "validation-kind",
                lambda catalog: catalog["rules"][0]["validation"].__setitem__(
                    "kind",
                    [],
                ),
            ),
        )
        for label, mutate in mutations:
            with self.subTest(label=label):
                with tempfile.TemporaryDirectory(
                    prefix=f"standards-malformed-{label}-"
                ) as temp:
                    root = Path(temp)
                    bundle, operator = self.create_synthetic_active(root)
                    catalog_path = bundle / "conformance" / "rules.json"
                    catalog = json.loads(
                        catalog_path.read_text(encoding="utf-8")
                    )
                    mutate(catalog)
                    catalog_path.write_text(
                        json.dumps(catalog, indent=2) + "\n",
                        encoding="utf-8",
                    )
                    result = self.run_command(
                        str(VALIDATE),
                        str(bundle),
                        "--operator",
                        str(operator),
                        "--require-active",
                        "--strict",
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("conformance-", result.stdout)
                    self.assert_no_traceback(result)

    def test_manual_commands_need_manifest_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "conformance" / "rules.json"
            catalog = json.loads(path.read_text())
            rule = catalog["rules"][0]["validation"]
            declared = rule.pop("commands")
            scenario = "conformance/scenarios/manual.md"
            (bundle / scenario).parent.mkdir(exist_ok=True)
            (bundle / scenario).write_text("Inspect the marker.\n")
            for kind in ("decision-review", "review-scenario"):
                rule.update(kind=kind, automation_reason="Requires operator judgment")
                if kind == "decision-review":
                    rule["procedure"] = "Inspect the marker."
                else:
                    rule.pop("procedure")
                    rule["artifact"] = scenario
                for commands in (None, declared, ["missing-command"]):
                    with self.subTest(kind=kind, commands=commands):
                        if commands is None:
                            rule.pop("commands", None)
                        else:
                            rule["commands"] = commands
                        path.write_text(json.dumps(catalog) + "\n")
                        result = self.run_command(
                            str(VALIDATE), str(bundle), "--operator", str(operator),
                            "--require-active", "--strict",
                        )
                        if commands == ["missing-command"]:
                            self.assertEqual(result.returncode, 1, result.stdout)
                            self.assertIn("command is absent", result.stdout)
                        else:
                            self.assertEqual(result.returncode, 0, result.stdout)

    def test_optional_conformance_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "conformance" / "rules.json"
            catalog = json.loads(path.read_text())
            rule = catalog["rules"][0]["validation"]
            for kind in ("project-command", "decision-review"):
                rule["kind"] = kind
                if kind == "decision-review":
                    rule.update(procedure="Inspect marker.", automation_reason="Needs judgment.")
                artifact = bundle / "conformance" / "cases" / f"{kind}.md"
                rule["artifact"] = artifact.relative_to(bundle).as_posix()
                for exists in (False, True):
                    with self.subTest(kind=kind, exists=exists):
                        if exists:
                            artifact.parent.mkdir(exist_ok=True)
                            artifact.write_text("Inspect marker.\n")
                        path.write_text(json.dumps(catalog) + "\n")
                        result = self.run_command(
                            str(VALIDATE), str(bundle), "--operator", str(operator),
                            "--require-active", "--strict",
                        )
                        self.assertEqual(result.returncode, 0 if exists else 1, result.stdout)
                        if not exists:
                            self.assertIn("conformance-artifact", result.stdout)

    def test_missing_conformance_artifact_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-missing-case-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            catalog_path = bundle / "conformance" / "rules.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            validation = catalog["rules"][0]["validation"]
            validation["kind"] = "executable-fixture"
            validation["artifact"] = "conformance/cases/missing"
            catalog_path.write_text(
                json.dumps(catalog, indent=2) + "\n",
                encoding="utf-8",
            )

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("conformance-artifact", result.stdout)
            self.assert_no_traceback(result)

    def test_fixture_bytes_are_preserved_but_symlinks_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-fixture-") as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            case = bundle / "conformance/cases/eof"
            case.mkdir(parents=True)
            payload = case / "input.json"
            payload.write_bytes(b"{}")
            (case / "invalid.txt").write_bytes(b"\xff")
            catalog_path = bundle / "conformance/rules.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            catalog["rules"][0]["validation"].update(
                kind="executable-fixture", artifact="conformance/cases/eof",
            )
            catalog_path.write_text(json.dumps(catalog) + "\n", encoding="utf-8")
            args = (str(VALIDATE), str(bundle), "--operator", str(operator), "--require-active", "--strict")
            result = self.run_command(*args)
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertEqual(payload.read_bytes(), b"{}")
            (case / "alias.txt").symlink_to(payload)
            (bundle / "conformance/notes.md").write_bytes(b"missing newline")
            result = self.run_command(*args)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("artifact-symlink", result.stdout)
            self.assertIn("missing-final-newline", result.stdout)

    def test_special_conformance_artifact_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-special-case-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            cases = bundle / "conformance" / "cases"
            cases.mkdir()
            fifo = cases / "not-regular"
            os.mkfifo(fifo)
            catalog_path = bundle / "conformance" / "rules.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            validation = catalog["rules"][0]["validation"]
            validation["kind"] = "static-analysis"
            validation["artifact"] = "conformance/cases/not-regular"
            catalog_path.write_text(
                json.dumps(catalog, indent=2) + "\n",
                encoding="utf-8",
            )

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("conformance-artifact", result.stdout)
            self.assert_no_traceback(result)

    def test_conformance_location_must_resolve_to_heading(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-bad-location-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            catalog_path = bundle / "conformance" / "rules.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            catalog["rules"][0]["location"] = (
                "standards/core-widget.md#not-a-real-heading"
            )
            catalog_path.write_text(
                json.dumps(catalog, indent=2) + "\n",
                encoding="utf-8",
            )

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("conformance-location", result.stdout)
            self.assert_no_traceback(result)

    def test_conformance_location_must_contain_its_marker(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-wrong-section-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            catalog_path = bundle / "conformance" / "rules.json"
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))
            catalog["rules"][0]["location"] = "standards/core-widget.md#scope"
            catalog_path.write_text(
                json.dumps(catalog, indent=2) + "\n",
                encoding="utf-8",
            )

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("conformance-location", result.stdout)
            self.assert_no_traceback(result)

    def test_failed_draft_evidence_matches_status(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            report = root / "intake/reports/review.md"
            report.parent.mkdir(parents=True)
            catalog = {"validation_result": {
                "status": "failed", "checked_on": "2026-07-11",
                "evidence": "intake/reports/review.md",
            }}
            for active, outcome, result, valid in (
                (False, "failed", "failed", True),
                (False, "passed", "passed", False),
                (False, "failed", "passed", False),
                (True, "failed", "failed", False),
            ):
                report.write_text(
                    "## Validation And Consistency Evidence\nStandards-Version: 0.1.0\n"
                    f"Outcome: {outcome}\nRule: SAMPLE-1 | Result: {result}\n"
                    "Command: sample | Result: passed\n"
                )
                diagnostics = validator.Diagnostics()
                validator.validate_conformance_status(
                    root, root / "rules.json", catalog, "validation_result",
                    active, diagnostics, "0.1.0",
                )
                self.assertEqual(diagnostics.error_count() == 0, valid, diagnostics.items)

    def test_unique_heading_suffixes(self) -> None:
        headings, rules = validator.markdown_rule_structure(
            "## Foo\n## Foo-1\n## Foo\n<!-- rule-id: SAMPLE-1 -->"
        )
        self.assertEqual(headings, {"foo", "foo-1", "foo-2"})
        self.assertEqual(rules, [("SAMPLE-1", "foo-2")])

    def test_semver_numeric_prerelease(self) -> None:
        for module in (creator, validator):
            for version in ("0.1.0-draft.01", "0.1.0-00.draft+1"):
                self.assertIsNone(module.SEMVER_RE.fullmatch(version))
            for version in ("0.1.0-draft.0+01", "0.1.0-01draft.10"):
                self.assertIsNotNone(module.SEMVER_RE.fullmatch(version))

    def test_required_sections_need_visible_content(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            for path, heading, code in (
                (bundle / "standards/core-widget.md", "Verification", "adopted-standard-shape"),
                (bundle / "intake/reports/2026-07-11-synthetic-baseline.md",
                 "Profile and Portability Boundaries", "baseline-record-shape"),
                (bundle / "intake/reports/2026-07-11-synthetic-baseline.md",
                 "Architecture Decisions", "baseline-record-shape"),
                (bundle / "intake/reports/2026-07-11-synthetic-baseline.md", "Scope",
                 "baseline-record-shape"),
            ):
                original = path.read_text()
                start = original.index(f"## {heading}\n")
                end = original.index("## ", start + 3)
                for replacement in (
                    f"## {heading}\n\n<!-- no content -->\n",
                    f"```md\n{original[start:end]}```\n",
                ):
                    with self.subTest(heading=heading, replacement=replacement):
                        path.write_text(original[:start] + replacement + original[end:])
                        result = self.run_command(str(VALIDATE), str(bundle), "--operator",
                                                  str(operator), "--require-active", "--strict")
                        self.assertIn(code, result.stdout)
                path.write_text(original)

    def test_evidence_requires_structured_lines(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "intake/reports/2026-07-11-synthetic-baseline.md"
            text = path.read_text()
            for extra in ("Tests did not pass", "**Result:** failing", "Notes follow"):
                with self.subTest(extra=extra):
                    path.write_text(text.replace("Outcome: passed", f"Outcome: passed\n{extra}"))
                    result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator))
                    self.assertIn("conformance-evidence", result.stdout)

    def test_baseline_needs_distinct_architecture_decisions(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "intake/reports/2026-07-11-synthetic-baseline.md"
            text = path.read_text().replace("## Deferred", "## Deferred Packages")
            args = (str(VALIDATE), str(bundle), "--operator", str(operator), "--require-active", "--strict")
            path.write_text(text)
            result = self.run_command(*args)
            self.assertEqual(result.returncode, 0, result.stdout)
            path.write_text(text.replace("## Architecture Decisions\n\nNo dependencies required.\n\n", ""))
            result = self.run_command(*args)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("section for architecture decisions", result.stdout)

    def test_verification_requires_its_own_section(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "standards/core-widget.md"
            catalog = bundle / "conformance/rules.json"
            catalog.write_text(catalog.read_text().replace("#requirements", "#verification-requirements"))
            text = path.read_text().replace("## Requirements", "## Verification Requirements")
            args = (str(VALIDATE), str(bundle), "--operator", str(operator), "--require-active", "--strict")
            path.write_text(text)
            result = self.run_command(*args)
            self.assertEqual(result.returncode, 0, result.stdout)
            path.write_text(text.split("## Verification\n")[0] + "## Decision Boundaries" +
                            text.split("## Decision Boundaries")[1])
            result = self.run_command(*args)
            self.assertEqual(result.returncode, 1, result.stdout)
            self.assertIn("section for verification", result.stdout)

    def test_scope_cannot_replace_guidance(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp), conformance=False)
            path = bundle / "standards/core-widget.md"
            text = path.read_text().replace("## Scope", "## Scope of these standards")
            path.write_text(text.replace("## Requirements", "## Overview"))
            result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator))
            self.assertIn("section for enforceable guidance", result.stdout)

    def test_failure_continuation(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "intake/reports/2026-07-11-synthetic-baseline.md"
            text = path.read_text()
            command = "Command: test -f SYNTHETIC_WIDGET | Result: passed"
            for gap in ("\n", "\n\n"):
                with self.subTest(gap=gap):
                    path.write_text(text.replace(command, command + gap + "    Outcome: failed"))
                    result = self.run_command(str(VALIDATE), str(bundle), "--operator",
                                              str(operator), "--require-active", "--strict")
                    self.assertEqual(result.returncode, 1 if gap == "\n" else 0, result.stdout)

    def test_indented_outcome_cannot_certify_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            record = bundle / "intake/reports/2026-07-11-synthetic-baseline.md"
            record.write_text(record.read_text().replace(
                "Standards-Version: 0.1.0\nOutcome: passed\n",
                "    Outcome: passed\n\nStandards-Version: 0.1.0\n",
            ))
            result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator))
            self.assertIn("conformance-evidence", result.stdout)
            self.assertNotEqual(result.returncode, 0)

    def test_profile_heading_cannot_replace_files_changed(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "intake/reports/2026-07-11-synthetic-baseline.md"
            path.write_text(path.read_text().replace(
                "## Files Changed", "## Profiles and portability boundaries",
            ))
            result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator))
            self.assertIn("baseline record needs a section for files changed", result.stdout)

    def test_interface_requires_yaml_spacing(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            path = root / "skills/rust-standards/agents/openai.yaml"
            original = path.read_text()
            for prefix in ("  display_name:", "\t\tdisplay_name: "):
                with self.subTest(prefix=prefix):
                    path.write_text(original.replace("  display_name: ", prefix))
                    result = self.validate(root, extra=("--strict",))
                    self.assertIn("openai-yaml", result.stdout)
                    self.assertEqual(result.returncode, 1)

    def test_required_sections_are_h2(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "standards/core-widget.md"
            original = path.read_text()
            for title, valid in (
                ("### Verification", False), ("## Verification\n### How", True),
                ("## Checksums", False), ("## Release checks", True),
                ("## [Read more](https://example.org/verification)", False),
                ("## [Verification](https://example.org/more)", True),
                ('## <span title="Verification">Read more</span>', False),
            ):
                path.write_text(original.replace("## Verification", title))
                result = self.run_command(str(VALIDATE), str(bundle), "--operator",
                                          str(operator), "--require-active", "--strict")
                self.assertEqual(result.returncode == 0, valid, result.stdout)

    def test_literal_comment_opener_preserves_ownership(self) -> None:
        for example in ("`<!--`", "``literal `<!--` here``", "`literal\n<!--\nend`"):
            with self.subTest(example=example):
                text = f"Example {example}\n## Requirements\n<!-- rule-id: SAMPLE-1 -->"
                headings, rules = validator.markdown_rule_structure(text)
                self.assertEqual(headings, {"requirements"})
                self.assertEqual(rules, [("SAMPLE-1", "requirements")])

    def test_separate_integration_report(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            baseline = bundle / "intake/reports/2026-07-11-synthetic-baseline.md"
            report = baseline.with_name("2026-07-11-integration.md")
            text = baseline.read_text()
            start = text.index("## Integration Consistency Gate")
            end = text.index("## Validation And Consistency Evidence")
            report.write_text(text[start:end].rstrip() + "\n")
            path = bundle / "conformance/rules.json"
            catalog = json.loads(path.read_text())
            catalog["integration_consistency"]["evidence"] = report.relative_to(bundle).as_posix()
            path.write_text(json.dumps(catalog) + "\n")
            for summary in ("", "## Integration Consistency Gate\n\nPassed per report.\n\n"):
                baseline.write_text(text[:start] + summary + text[end:])
                result = self.run_command(str(VALIDATE), str(bundle), "--operator",
                                          str(operator), "--require-active", "--strict")
                self.assertEqual(result.returncode, 0 if summary else 1, result.stdout)
                if not summary:
                    self.assertIn("baseline-record-shape", result.stdout)

    def test_indented_comment_literal(self) -> None:
        failure = "Check: diff-scope | Result: failed"
        for indent in ("    ", "\t"):
            text = f"## Integration Consistency Gate\nOutcome: passed\n\n{indent}echo '<!--'\n{failure}"
            sections = validator.markdown_evidence_sections(text, "integration_consistency")
            self.assertIn(failure, sections[0])

    def test_inline_triple_ticks_do_not_hide_failure(self) -> None:
        failure = "Check: diff-scope | Result: failed"
        text = f"## Integration Consistency Gate\nOutcome: passed\n```manual check```\n{failure}"
        sections = validator.markdown_evidence_sections(text, "integration_consistency")
        self.assertIn(failure, sections[0])

    def test_withdrawn_evidence_is_ignored(self) -> None:
        text = "## Validation And Consistency Evidence\nNote\n<!--\nOutcome: passed\n-->\n"
        self.assertEqual(validator.markdown_evidence_sections(text, "validation_result"), ["Note"])

        for fence in ("~~~", "```"):
            with self.subTest(fence=fence):
                withdrawn = (
                    f"{fence}sh\necho '`'\n{fence}\n<!--\n"
                    "## Validation And Consistency Evidence\nOutcome: passed\n-->\n`next`"
                )
                self.assertEqual(validator.markdown_evidence_sections(withdrawn, "validation_result"), [])

    def test_baseline_needs_separate_source_evidence(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "intake/reports/2026-07-11-synthetic-baseline.md"
            original = path.read_text()
            path.write_text(original.replace("## Evidence", "## Latest Evidence Reviewed"))
            result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator))
            self.assertEqual(result.returncode, 0, result.stdout)
            path.write_text(original.replace("## Evidence", "## Notes"))
            result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator))
            self.assertIn("baseline-record-shape", result.stdout)

    def test_registry_mapping_requires_separator(self) -> None:
        text = 'standards_version: "0.1.0"\nsources:\n  - id: "one"\n    kind: "book"\n'
        for key in ("standards_version", "id", "kind"):
            with self.subTest(key=key):
                diagnostics = validator.Diagnostics()
                validator.parse_sources(text.replace(key + ": ", key + ":"),
                                        Path("sources.yml"), diagnostics)
                self.assertIn("source-yaml-subset", {d["code"] for d in diagnostics.items})

    def test_hidden_headings_are_not_rule_owners(self) -> None:
        headings, rules = validator.markdown_rule_structure(
            "## Visible\n<!--\n## Removed\n-->\n<!-- rule-id: SAMPLE-1 -->"
        )
        self.assertEqual(headings, {"visible"})
        self.assertEqual(rules, [("SAMPLE-1", "visible")])

    def test_decision_boundaries_cannot_replace_core_exceptions(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "standards/core-widget.md"
            path.write_text(path.read_text().split("## Exceptions And Boundaries")[0].rstrip() + "\n")
            result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator))
            self.assertIn("adopted-standard-shape", result.stdout)

    def test_fence_closers_respect_containers(self) -> None:
        for literal in ("> ```", "- ```", "1. ```", "> > ```"):
            with self.subTest(literal=literal):
                text = (
                    "## Validation And Consistency Evidence\n```md\n"
                    f"{literal}\nOutcome: passed\n<!-- rule-id: INVALID-1 -->\n"
                    "```\nOutcome: failed\n"
                )
                self.assertEqual(validator.markdown_rule_structure(text)[1], [])
                self.assertEqual(validator.markdown_evidence_sections(text, "validation_result"),
                                 ["Outcome: failed"])
        for prefix, continuation in (("> ", "> "), ("- ", "  "), ("> - ", ">   ")):
            text = f"{prefix}~~~\n{continuation}example\n{continuation}~~~\nvisible"
            self.assertEqual(validator.markdown_visible_lines(text), ["visible"])

    def test_evidence_headings_exclude_narrative(self) -> None:
        example = "## Integration Consistency Gate `example`\nOutcome: passed"
        self.assertEqual(validator.markdown_evidence_sections(example, "integration_consistency"), [])
        text = (
            "## Structural validation, conformance, and forward-test evidence\nNotes\n"
            "## Validation And Consistency Evidence\nOutcome: passed\n"
            "## Integration consistency notes\nNotes\n"
            "## Integration Consistency Gate\nOutcome: passed\n"
        )
        for key in ("validation_result", "integration_consistency"):
            self.assertEqual(validator.markdown_evidence_sections(text, key), ["Outcome: passed"])

    def test_portable_validator_rejects_truncation(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            operator = root / "skills/rust-standards"
            script = operator / "scripts" / VALIDATE.name
            result = self.run_command(str(script), str(root / "standards/rust"), "--operator",
                                      str(operator), "--require-active", "--strict")
            self.assertEqual(result.returncode, 1)
            self.assertIn("active-required", result.stdout)
            original = script.read_text()
            for partial in ("", original[:1000], original.split('if __name__ == "__main__":')[0]):
                with self.subTest(size=len(partial)):
                    script.write_text(partial)
                    result = self.validate(root, extra=("--strict",))
                    self.assertIn("validator-incomplete", result.stdout)

    def test_final_interrupt_rolls_back(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            args = creator.parser().parse_args([
                "demo", "--display-name", "Demo", "--skill-root", str(root / "skills"),
                "--standards-root", str(root / "bundles"), "--link-root", str(root / "links"),
            ])
            run = subprocess.run

            def interrupt(command, **kwargs):
                if command[2] == str(root / "bundles/demo"):
                    raise KeyboardInterrupt
                return run(command, **kwargs)

            with patch.object(creator.subprocess, "run", side_effect=interrupt):
                with self.assertRaises(KeyboardInterrupt):
                    creator.create_system(args)
            for name in ("links", "skills", "bundles"):
                self.assertEqual(list((root / name).iterdir()), [])
            self.assertTrue(creator.create_system(args)["validation"]["valid"])

    def test_yaml_scalar_names_are_strings(self) -> None:
        for name in ("on", "123"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temp:
                result = self.create(Path(temp), extra=("--operator-name", name))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_integration_check_can_fail_independently(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            report = root / "intake/reports/review.md"
            report.parent.mkdir(parents=True)
            for status, result, valid in (
                ("failed", "failed", True), ("passed", "passed", True),
                ("passed", "failed", False), ("failed", "passed", False),
            ):
                report.write_text(
                    "## Integration Consistency Gate\nStandards-Version: 0.1.0\n"
                    f"Outcome: {status}\nRule: SAMPLE-1 | Owner: core | Result: passed\n"
                    f"Check: diff-scope | Result: {result}\n"
                )
                diagnostics = validator.Diagnostics()
                validator.validate_conformance_evidence(
                    root, root / "rules.json", "intake/reports/review.md",
                    diagnostics, "integration_consistency", "0.1.0", status,
                )
                self.assertEqual(diagnostics.error_count() == 0, valid, diagnostics.items)

    def test_failure_before_heading(self) -> None:
        failure = "Check: diff-scope | Result: failed"
        text = f"## Integration Consistency Gate\nOutcome: passed\n`\n{failure}\n## Notes\n`"
        section, = validator.markdown_evidence_sections(text, "integration_consistency")
        self.assertIn(failure, section)
        self.assertNotIn("Notes", section)

    def test_evidence_ignores_code_but_retains_literal_commands(self) -> None:
        command = "Command: echo `date` | Result: passed"
        text = (
            "## Validation And Consistency Evidence\n"
            "Example `start\nStandards-Version: 0.1.0\nOutcome: passed\n"
            "Rule: SAMPLE-1 | Result: passed\nend`\n" + command
        )
        section, = validator.markdown_evidence_sections(text, "validation_result")
        self.assertNotIn("Outcome:", section)
        self.assertNotIn("Rule:", section)
        self.assertIn(command, section)

    def test_heading_marker_duplicate(self) -> None:
        marker = "<!-- rule-id: GO-A -->"
        text = f"## Validation {marker}\n## Advice\nTest errors {marker}"
        anchors, rules = validator.markdown_rule_structure(text)
        self.assertEqual(anchors, {"validation", "advice"})
        self.assertEqual(rules, [("GO-A", "validation"), ("GO-A", "advice")])

    def test_nested_evidence_failure(self) -> None:
        text = (
            "## Integration Consistency Gate\n- Integration checks\n"
            "    - failed\n    Outcome: passed\n\n          example"
        )
        lines = validator.markdown_evidence_sections(text, "integration_consistency")[0].splitlines()
        self.assertIn("    - failed", lines)
        self.assertNotIn("Outcome: passed", lines)
        self.assertNotIn("          example", lines)

    def test_list_fence_ends_before_failure(self) -> None:
        failure = "Check: diff-scope | Result: failed"
        text = f"## Integration Consistency Gate\nOutcome: passed\n- Notes\n  ~~~\n  example\n{failure}"
        sections = validator.markdown_evidence_sections(text, "integration_consistency")
        self.assertIn(failure, sections[0])

    def test_list_continuation_fence(self) -> None:
        for fence in ("~~~", "```"):
            text = (
                f"## Rules\n- Example:\n    {fence}md\n"
                f"    <!-- rule-id: EX-1 -->\n    {fence}\n"
                "    - Rule <!-- rule-id: ACTIVE-1 -->"
            )
            self.assertEqual(validator.markdown_rule_structure(text)[1], [("ACTIVE-1", "rules")])

    def test_nested_rule_markers(self) -> None:
        text = (
            "## Testing\n- Parent\n"
            "    - Must unit test <!-- rule-id: GO-A -->\n"
            "        1. Test errors <!-- rule-id: GO-B -->\n"
            "\n               - Example <!-- rule-id: GO-C -->\n"
            "Outside\n\n    - Example <!-- rule-id: GO-D -->"
        )
        self.assertEqual(validator.markdown_rule_structure(text)[1],
                         [("GO-A", "testing"), ("GO-B", "testing")])

    def test_snapshot_comments(self) -> None:
        filename = "core-widget.md"
        path = f"docs/standards/{filename}"
        self.assertTrue(validator.references_snapshot(f"    Apply {path}", filename))
        self.assertTrue(validator.references_snapshot(f"|Testing|{path}|", filename))
        self.assertFalse(validator.references_snapshot(f"|Testing|{path}.bak|", filename))
        for delimiter in ("*", "**", "_", "__", "***"):
            self.assertTrue(validator.references_snapshot(f"{delimiter}{path}{delimiter}", filename))
            self.assertFalse(validator.references_snapshot(f"{delimiter}{path}.bak{delimiter}", filename))
        self.assertTrue(validator.references_snapshot(f"[Reference](<{path}>)", filename))
        self.assertTrue(validator.references_snapshot(f"[Reference]({path}?plain=1)", filename))
        self.assertFalse(validator.references_snapshot(f"[Backup]({path}.bak?plain=1)", filename))
        self.assertFalse(validator.references_snapshot(f"<!-- {path} -->", filename))
        self.assertFalse(validator.references_snapshot(f"<!--\n`{path}`\n-->", filename))
        self.assertTrue(validator.references_snapshot(f"<!-- old --> `{path}`", filename))

    def test_retired_snapshots_in_active_guidance(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            args = (str(VALIDATE), str(bundle), "--operator", str(operator), "--require-active", "--strict")
            for name in ("templates/AGENTS.widget.md", "COMMANDS.md"):
                path = bundle / name
                original = path.read_text()
                path.write_text(original + "\n<!-- docs/standards/old.md -->\n`docs/standards/old.md.bak`\n")
                result = self.run_command(*args)
                self.assertEqual(result.returncode, 0, result.stdout)
                path.write_text(original + "\n[Old](docs/standards/retired.md#usage)\n")
                result = self.run_command(*args)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("undeclared-snapshot", result.stdout)
                self.assertIn("retired.md", result.stdout)
                path.write_text(original)

    def test_snapshot_backup_suffix(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            for name in ("templates/AGENTS.widget.md", "COMMANDS.md"):
                path = bundle / name
                path.write_text(path.read_text().replace("core-widget.md", "core-widget.md.bak"))
            result = self.run_command(str(VALIDATE), str(bundle), "--operator",
                                      str(operator), "--require-active", "--strict")
            self.assertIn("template-reference", result.stdout)
            self.assertIn("commands-reference", result.stdout)

    def test_active_decision_areas(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "SYSTEM.json"
            manifest = json.loads(path.read_text())
            manifest.pop("decision_areas")
            for value in (None, [], "decision", [" "], [1]):
                with self.subTest(value=value):
                    if value is not None:
                        manifest["decision_areas"] = value
                    path.write_text(json.dumps(manifest) + "\n")
                    result = self.run_command(
                        str(VALIDATE), str(bundle), "--operator", str(operator),
                        "--require-active", "--strict",
                    )
                    self.assertEqual(result.returncode, 1, result.stdout)
                    self.assertIn("decision-areas", result.stdout)

    def test_baseline_concepts_use_visible_heading_text(self) -> None:
        text = "## [More](docs/architecture)\nBody\n## [Deferred](more)\nBody"
        self.assertEqual(validator.populated_headings(text), {"more", "deferred"})

    def test_heading_link_anchors(self) -> None:
        for heading, expected in (
            ("Requests [RFC](https://example.org)", "requests-rfc"),
            ('[Plan](docs/v1_(old).md "Title") and [API](api.md)', "plan-and-api"),
            ("`[key](value)`", "keyvalue"),
            ("_Required_ checks", "required-checks"),
            ("__Required__ snake_case `_key_`", "required-snake_case-_key_"),
            ("Security & Privacy", "security--privacy"),
            ("`Vec<T>` limits", "vect-limits"),
            ("<em>Vec</em> limits", "vec-limits"),
            ("Values < 10 or > 20", "values--10-or--20"),
            ('<span title="a > b">Range</span> <5', "range-5"),
        ):
            with self.subTest(heading=heading):
                self.assertEqual(validator.markdown_anchor(heading, {}), expected)

    def test_unicode_and_literal_underscore_anchors(self) -> None:
        text = (
            "## 使用方法\nStep <!-- rule-id: SAMPLE-1 -->\n"
            "## `snake_case` names\nStep <!-- rule-id: SAMPLE-2 -->"
        )
        anchors, rules = validator.markdown_rule_structure(text)
        self.assertEqual(anchors, {"使用方法", "snake_case-names"})
        self.assertEqual(rules, [("SAMPLE-1", "使用方法"), ("SAMPLE-2", "snake_case-names")])

    def test_html_example_ends_with_its_container(self) -> None:
        for opening, prefix in (("> ", "> "), ("- ", "  "), ("> - ", ">   ")):
            with self.subTest(opening=opening):
                text = (
                    f"## Integration Consistency Gate\nOutcome: passed\n{opening}<code>\n"
                    f"{prefix}ignored\n\nCheck: diff-scope | Result: failed\n\n{prefix}</code>"
                )
                section = validator.markdown_evidence_sections(text, "integration_consistency")[0]
                self.assertIn("Result: failed", section)
                self.assertNotIn("ignored", section)

    def test_malformed_rule_markers_are_rejected_outside_examples(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "standards/core-widget.md"
            original = path.read_text()
            args = (str(VALIDATE), str(bundle), "--operator", str(operator), "--strict")
            for value in ("api-core-002", "\nBAD ID", ""):
                marker = f"<!-- rule-id: {value} -->"
                path.write_text(original + f"\nExample: `{marker}`\n")
                result = self.run_command(*args)
                self.assertEqual(result.returncode, 0, result.stdout)
                path.write_text(original + f"\nNew obligation {marker}\n")
                result = self.run_command(*args)
                self.assertEqual(result.returncode, 1, result.stdout)
                self.assertIn("conformance-rule-id", result.stdout)

    def test_wrapped_markers_count_once_each_and_ignore_examples(self) -> None:
        marker = "<!-- rule-id:\nA-1 -->"
        text = f"## Rule\n{marker}\n<!--\nrule-id: A-1\n-->\n```\n{marker}\n```\n<!-- other\nrule-id: B-1 -->"
        self.assertEqual(validator.markdown_rule_structure(text)[1], [("A-1", "rule")] * 2)

    def test_failure_after_html_example(self) -> None:
        for example in ("<code>test</code>", "<code>\ntest\n</code>", "<samp>a</samp><code>b</code>"):
            with self.subTest(example=example):
                text = f"## Integration Consistency Gate\nOutcome: passed\n{example} failed"
                sections = validator.markdown_evidence_sections(text, "integration_consistency")
                self.assertIn("failed", sections[0])

    def test_preformatted_html_cannot_certify_evidence(self) -> None:
        for tag in ("pre", "code", "samp", "textarea", "script", "style"):
            with self.subTest(tag=tag):
                text = (
                    f'## Integration Consistency Gate\n<{tag.upper()} class="sample">\n'
                    f'Outcome: passed\n<!-- rule-id: SAMPLE-1 -->\n</{tag}>\nOutcome: failed'
                )
                self.assertEqual(validator.markdown_evidence_sections(text, "integration_consistency"),
                                 ["Outcome: failed"])
                self.assertEqual(validator.markdown_rule_structure(text)[1], [])

    def test_command_only_verification_section(self) -> None:
        for body, wanted in (("go test ./...", {"verification"}), ("   ", set())):
            text = f"## Verification\n```sh\n{body}\n```"
            self.assertEqual(validator.populated_headings(text), wanted)

    def test_comment_cannot_start_a_fence(self) -> None:
        text = (
            "## Validation And Consistency Evidence\nOutcome: passed\n"
            "<!--\n```\n-->\nOutcome: failed"
        )
        section, = validator.markdown_evidence_sections(text, "validation_result")
        self.assertIn("Outcome: failed", section)
        self.assertEqual(validator.markdown_prose("```\n<!--\n```\nvisible"), "visible")

    def test_changelog_matches_only_visible_complete_versions(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "CHANGELOG.md"
            for heading in ("<!--\n## 0.1.0\n-->\n## 0.0.9", "## 0.1.0.4", "## [0.1.0] - date"):
                with self.subTest(heading=heading):
                    path.write_text(f"# History\n\n{heading}\n")
                    result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator))
                    self.assertEqual("changelog-version" in result.stdout, "[" not in heading)

    def test_operator_override_must_match_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            moved = root / "rust-standards"
            (root / "skills" / moved.name).rename(moved)
            result = self.run_command(str(VALIDATE), str(root / "standards/rust"),
                                      "--operator", str(moved), "--strict")
            self.assertIn("operator-path", result.stdout)

    def test_crlf_operator(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            path = root / "skills/rust-standards/SKILL.md"
            path.write_bytes(path.read_text().replace("\n", "\r\n").encode())
            result = self.validate(root, extra=("--strict",))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_paired_backslashes_preserve_a_real_marker(self) -> None:
        text = "## Guidance\n" + r"\\<!-- rule-id: WIDGET-CORE-MARKER-001 -->"
        self.assertEqual(validator.markdown_rule_structure(text)[1],
                         [("WIDGET-CORE-MARKER-001", "guidance")])

    def test_inline_marker_example_cannot_own_a_rule(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            path = bundle / "standards/core-widget.md"
            marker = "<!-- rule-id: WIDGET-CORE-MARKER-001 -->"
            original = path.read_text()
            for example in (rf"\{marker}", rf"\\\{marker}", f"`{marker}`", f"``example `{marker}` here``",
                            f"Example: <code>{marker}</code>",
                            f'Example: <SAMP title="a > b">{marker}</samp>',
                            f"Example `code\n{marker}\nend`"):
                path.write_text(original.replace(marker, example))
                result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator))
                self.assertIn("conformance-coverage", result.stdout)
                path.write_text(original.replace(marker, f"{example} {marker}"))
                result = self.run_command(str(VALIDATE), str(bundle), "--operator", str(operator))
                self.assertEqual(result.returncode, 0, result.stdout)

    def test_adopted_overrides_cannot_reference_draft_profiles(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(self.create(root, extra=("--profile", "cli=CLI")).returncode, 0)
            bundle = root / "standards/rust"
            manifest = bundle / "SYSTEM.json"
            data = json.loads(manifest.read_text())
            data["status"] = "active"
            data["standards"]["spec_kit"]["status"] = "adopted"
            manifest.write_text(json.dumps(data) + "\n")
            (bundle / "STATUS").write_text("active\n")
            # Partially activated fixture. Isolate the two override diagnostics.
            for phase in ("plan", "tasks"):
                path = bundle / "templates" / f"speckit-{phase}-override.md"
                path.write_text("<!-- PASS/FAIL/N/A -->\nSee [Draft](docs/standards/cli.md?plain=1)\n")
            (bundle / "COMMANDS.md").write_text(
                "## Apply\n\n```text\nApply docs/standards/cli.md\n```\n"
            )
            (bundle / "templates/constitution-rust.md").write_text("|CLI|docs/standards/cli.md|\n")
            (bundle / "templates/AGENTS.rust.md").write_text("    Apply docs/standards/cli.md\n")
            result = self.validate(root, extra=("--strict", "--json"))
            errors = json.loads(result.stdout)["diagnostics"]
            stale = {Path(e["path"]).name for e in errors
                     if e["code"] == "draft-template-reference" and "cli.md" in e["message"]}
            for phase in ("plan", "tasks"):
                self.assertIn(f"speckit-{phase}-override.md", stale)
            gates = {Path(e["path"]).name for e in errors if e["code"] == "speckit-gate"}
            with self.subTest(check="gates"):
                self.assertEqual(gates, {"speckit-plan-override.md", "speckit-tasks-override.md"})
            with self.subTest(check="prompt"):
                self.assertIn("COMMANDS.md", stale)
                self.assertIn("AGENTS.rust.md", stale)
                self.assertIn("constitution-rust.md", stale)

    def test_rule_markers_inside_fenced_examples_are_ignored(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-fenced-marker-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            standard_path = bundle / "standards" / "core-widget.md"
            standard = standard_path.read_text(encoding="utf-8")
            standard_path.write_text(
                standard.replace(
                    "## Verification\n",
                    "```md\n"
                    "<!-- rule-id: WIDGET-CORE-EXAMPLE-999 -->\n"
                    "## Not A Real Heading\n"
                    "```\n\n"
                    "## Verification\n",
                ),
                encoding="utf-8",
            )

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("PASS", result.stdout)

    def test_uncataloged_rule_marker_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-missing-coverage-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(root)
            standard_path = bundle / "standards" / "core-widget.md"
            standard = standard_path.read_text(encoding="utf-8")
            standard_path.write_text(
                standard.replace(
                    "The synthetic marker must exist.\n",
                    "The synthetic marker must exist.\n\n"
                    "<!-- rule-id: WIDGET-CORE-SECOND-002 -->\n\n"
                    "A second synthetic rule exists.\n",
                ),
                encoding="utf-8",
            )

            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("conformance-coverage", result.stdout)
            self.assert_no_traceback(result)

    def test_legacy_schema_one_system_without_conformance_remains_valid(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-legacy-active-") as temp:
            root = Path(temp)
            bundle, operator = self.create_synthetic_active(
                root,
                conformance=False,
            )
            # Schema 1 originally documented the same local command without --strict.
            ref = operator / "references/standards-source.md"
            ref.write_text(ref.read_text().replace(" --strict\n", "\n"))
            result = self.run_command(
                str(VALIDATE),
                str(bundle),
                "--operator",
                str(operator),
                "--require-active",
                "--strict",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("PASS", result.stdout)

    def test_malformed_registry_fails_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-registry-") as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            registry = root / "standards" / "rust" / "sources.yml"
            registry.write_text(
                'standards_version: "0.1.0-draft.0"\n'
                'bundle_status: "draft"\n'
                'last_updated: []\n'
                'sources: [\n',
                encoding="utf-8",
            )
            result = self.validate(root, extra=("--strict",))
            self.assertEqual(result.returncode, 1)
            self.assertIn("source-yaml-subset", result.stdout)
            self.assert_no_traceback(result)

    def test_malformed_manifest_types_fail_without_crashing(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-manifest-") as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            manifest_path = root / "standards" / "rust" / "SYSTEM.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest["status"] = []
            manifest["bundle_path"] = "bad\u0000path"
            manifest["operator_skill"] = "invalid"
            manifest["discovery_links"] = [{"not": "a path"}]
            manifest_path.write_text(
                json.dumps(manifest, indent=2) + "\n",
                encoding="utf-8",
            )
            result = self.validate(root, extra=("--strict",))
            self.assertEqual(result.returncode, 1)
            self.assertIn("manifest-shape", result.stdout)
            self.assertIn("invalid-path", result.stdout)
            self.assert_no_traceback(result)

    def test_absolute_manifest_paths(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            path = root / "standards/rust/SYSTEM.json"
            manifest = json.loads(path.read_text())
            for obj, key in ((manifest, "bundle_path"), (manifest["operator_skill"], "path")):
                obj[key] = os.path.relpath(obj[key])
            path.write_text(json.dumps(manifest) + "\n")
            result = self.validate(root, extra=("--strict", "--json"))
            errors = json.loads(result.stdout)["diagnostics"]
            self.assertEqual(sum(e["code"] == "invalid-path" for e in errors), 2, errors)

    def test_duplicate_json_fields(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            bundle, operator = self.create_synthetic_active(Path(temp))
            manifest = bundle / "SYSTEM.json"
            catalog = bundle / "conformance/rules.json"
            original = json.loads(manifest.read_text())
            verification = original["verification"]
            verification.pop("conformance")
            for path, key, value in (
                (manifest, "verification", verification),
                (catalog, "kind", "project-command"),
            ):
                with self.subTest(key=key):
                    text = path.read_text()
                    field = f'"{key}":'
                    path.write_text(text.replace(field, f'{field} {json.dumps(value)}, {field}', 1))
                    result = self.run_command(str(VALIDATE), str(bundle), "--operator",
                                              str(operator), "--strict", "--require-active")
                    path.write_text(text)
                    self.assertIn(f"duplicate JSON key: {key}", result.stdout)

    def test_visible_status_refusal(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            path = root / "skills/rust-standards/SKILL.md"
            text = path.read_text()
            gate = "If `STATUS` is not `active`, refuse to apply or refresh project snapshots."
            for replacement in (f"<!-- {gate} -->", gate.replace("refuse to ", "")):
                with self.subTest(replacement=replacement):
                    path.write_text(text.replace(gate, replacement))
                    result = self.validate(root, extra=("--strict",))
                    self.assertIn("status/apply gate", result.stdout)

    def test_duplicate_frontmatter(self) -> None:
        for field in ("name", "description"):
            with self.subTest(field=field):
                diagnostics = validator.Diagnostics()
                text = f'---\n{field}: "old"\nname: rust-standards\ndescription: "New"\n---\n'
                validator.parse_frontmatter(text, Path("SKILL.md"), diagnostics)
                self.assertIn("duplicate-frontmatter", {d["code"] for d in diagnostics.items})

    def test_visible_header_region(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            path = root / "standards/rust/standards/core-rust.md"
            original = path.read_text()
            for replacement, code in (
                ("<!--\nStatus: draft\n-->", "missing header: Status"),
                ("Status: draft\n<!--\n## Hidden\n-->\nStatus: adopted", "duplicate header: Status"),
            ):
                with self.subTest(code=code):
                    path.write_text(original.replace("Status: draft", replacement, 1))
                    result = self.validate(root, extra=("--strict",))
                    self.assertIn(code, result.stdout)

    def test_duplicate_header_and_internal_symlink_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-artifact-") as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            standard = root / "standards" / "rust" / "standards" / "core-rust.md"
            text = standard.read_text(encoding="utf-8")
            standard.write_text(
                text.replace("Status: draft\n", "Status: draft\nStatus: adopted\n", 1),
                encoding="utf-8",
            )
            link = root / "standards" / "rust" / "templates" / "internal-link.md"
            link.symlink_to(root / "standards" / "rust" / "COMMANDS.md")
            result = self.validate(root, extra=("--strict",))
            self.assertEqual(result.returncode, 1)
            self.assertIn("duplicate-standard-header", result.stdout)
            self.assertIn("artifact-symlink", result.stdout)

    def test_invalid_operator_yaml_is_rejected_by_fallback(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-operator-") as temp:
            root = Path(temp)
            self.assertEqual(self.create(root).returncode, 0)
            skill = root / "skills" / "rust-standards" / "SKILL.md"
            text = skill.read_text(encoding="utf-8")
            lines = text.splitlines()
            description_index = next(
                index for index, line in enumerate(lines) if line.startswith("description:")
            )
            lines[description_index] = 'description: "unterminated'
            skill.write_text(
                "\n".join(lines) + "\n",
                encoding="utf-8",
            )
            result = self.validate(root, extra=("--strict",))
            self.assertEqual(result.returncode, 1)
            self.assertIn("yaml-string", result.stdout)
            self.assert_no_traceback(result)

    def test_overlapping_destinations_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory(prefix="standards-overlap-") as temp:
            root = Path(temp)
            result = self.run_command(
                str(CREATE),
                "rust",
                "--display-name",
                "Rust",
                "--operator-name",
                "rust",
                "--skill-root",
                str(root),
                "--standards-root",
                str(root),
                "--dry-run",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("distinct and non-overlapping", result.stderr)
            self.assertEqual(list(root.iterdir()), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
