#!/usr/bin/env python3
"""Validate a generated or activated engineering-standards system.

The validator intentionally uses only the Python standard library. It checks
the shared lifecycle contract across the operator skill, manifest, source
registry, standards, project templates, and intake records.
"""

from __future__ import annotations

import argparse
import ast
import datetime as dt
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
from typing import Any


SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
RULE_ID_RE = re.compile(r"^[A-Z0-9]+(?:-[A-Z0-9]+)+$")
# Keep malformed declarations until examples have been excluded. Validate
# their IDs with the same grammar used for the catalog.
RULE_MARKER_RE = re.compile(r"<!--\s*rule-id:\s*(.*?)\s*-->", re.DOTALL)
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
TEXT_NAMES = {"STATUS", "VERSION"}
TEXT_SUFFIXES = {".md", ".json", ".yml", ".yaml", ".txt"}
REPORT_KEYS = {
    "review_report",
    "intake_report",
    "adoption_record",
    "decision_record",
    "report",
}
CONFORMANCE_KINDS = {
    "executable-fixture",
    "static-analysis",
    "project-command",
    "review-scenario",
    "decision-review",
}
APPROVED_SOURCE_STATUSES = {"accepted", "adapted", "adopted", "approved"}
FAILED_EVIDENCE_RE = re.compile(
    r"\b(?:fail(?:ed|ure|ures)?|unresolved|pending|blocked|incomplete)\b",
    re.IGNORECASE,
)


def uses_schema_one(document: dict[str, Any]) -> bool:
    version = document.get("schema_version")
    return type(version) is int and version == 1


class Diagnostics:
    def __init__(self) -> None:
        self.items: list[dict[str, str]] = []

    def add(self, level: str, code: str, path: Path | str, message: str) -> None:
        self.items.append(
            {"level": level, "code": code, "path": str(path), "message": message}
        )

    def error(self, code: str, path: Path | str, message: str) -> None:
        self.add("error", code, path, message)

    def warning(self, code: str, path: Path | str, message: str) -> None:
        self.add("warning", code, path, message)

    def info(self, code: str, path: Path | str, message: str) -> None:
        self.add("info", code, path, message)

    def error_count(self, strict: bool = False) -> int:
        levels = {"error", "warning"} if strict else {"error"}
        return sum(item["level"] in levels for item in self.items)


def yaml_string_subset(
    raw: str,
    path: Path,
    diagnostics: Diagnostics,
    label: str,
    *,
    allow_plain: bool = False,
) -> str | None:
    value = raw.strip()
    if value.startswith('"'):
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            diagnostics.error("yaml-string", path, f"invalid quoted {label}: {exc.msg}")
            return None
        if not isinstance(parsed, str):
            diagnostics.error("yaml-string", path, f"{label} must be a string")
            return None
        return parsed
    if not allow_plain:
        diagnostics.error("yaml-string", path, f"{label} must be a JSON/double-quoted string")
        return None
    if not value or value[0] in "'[]{}&*!|>@`" or ":" in value or " #" in value:
        diagnostics.error("yaml-string", path, f"unsupported plain YAML {label}")
        return None
    return value


def read_text(path: Path, diagnostics: Diagnostics) -> str | None:
    try:
        data = path.read_bytes()
    except OSError as exc:
        diagnostics.error("unreadable", path, str(exc))
        return None
    try:
        text = data.decode("utf-8").replace("\r\n", "\n")
    except UnicodeDecodeError as exc:
        diagnostics.error("invalid-utf8", path, str(exc))
        return None
    if data and not data.endswith(b"\n"):
        diagnostics.error("missing-final-newline", path, "text files must end in one newline")
    if text.endswith("\n\n"):
        diagnostics.warning("extra-final-newline", path, "text file has multiple final newlines")
    return text


def required_file(root: Path, relative: str, diagnostics: Diagnostics) -> Path | None:
    path = root / relative
    if not path.is_file():
        diagnostics.error("missing-file", path, f"required file is missing: {relative}")
        return None
    return path


def required_dir(root: Path, relative: str, diagnostics: Diagnostics) -> Path | None:
    path = root / relative
    if not path.is_dir():
        diagnostics.error("missing-directory", path, f"required directory is missing: {relative}")
        return None
    return path


def contained_path(root: Path, value: str, diagnostics: Diagnostics, label: str) -> Path | None:
    try:
        relative = Path(value)
    except (TypeError, ValueError) as exc:
        diagnostics.error("invalid-path", value, f"invalid {label}: {exc}")
        return None
    if relative.is_absolute() or ".." in relative.parts:
        diagnostics.error("unsafe-path", value, f"{label} must be a bundle-relative path")
        return None
    candidate = root / relative
    try:
        candidate.resolve(strict=False).relative_to(root.resolve())
    except (OSError, RuntimeError, ValueError) as exc:
        diagnostics.error("escaping-path", candidate, f"{label} escapes the bundle")
        return None
    return candidate


def unique_json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def normalized_manifest_path(
    value: Any,
    diagnostics: Diagnostics,
    location: Path,
    label: str,
) -> Path | None:
    if not isinstance(value, str) or not value:
        diagnostics.error("invalid-path", location, f"{label} must be a non-empty string path")
        return None
    try:
        path = Path(value)
        if not path.is_absolute():
            diagnostics.error("invalid-path", location, f"{label} must be an absolute path")
            return None
        return path.resolve()
    except (OSError, RuntimeError, ValueError) as exc:
        diagnostics.error("invalid-path", location, f"invalid {label}: {exc}")
        return None


def validate_record_path(
    root: Path,
    value: str,
    diagnostics: Diagnostics,
    label: str,
) -> Path | None:
    candidate = contained_path(root, value, diagnostics, label)
    if candidate is None:
        return None
    relative = candidate.relative_to(root)
    if len(relative.parts) != 3 or relative.parts[:2] != ("intake", "reports") or candidate.suffix != ".md":
        diagnostics.error(
            "record-location",
            candidate,
            f"{label} must be a Markdown file directly under intake/reports/",
        )
        return None
    if not candidate.is_file():
        diagnostics.error("missing-source-record", candidate, f"referenced {label} does not exist")
        return None
    text = read_text(candidate, diagnostics)
    if text is not None and not text.strip():
        diagnostics.error("empty-source-record", candidate, f"referenced {label} is empty")
    return candidate


def parse_registry_value(
    raw: str,
    path: Path,
    line_number: int,
    diagnostics: Diagnostics,
) -> Any:
    try:
        return json.loads(raw)
    except json.JSONDecodeError as exc:
        diagnostics.error(
            "source-yaml-subset",
            path,
            f"line {line_number}: values must use JSON-compatible YAML syntax ({exc.msg})",
        )
        return None


def parse_sources(
    text: str,
    path: Path,
    diagnostics: Diagnostics,
) -> tuple[dict[str, Any], list[dict[str, Any]], list[tuple[str, str]]]:
    """Parse the intentionally narrow, deterministic sources.yml subset.

    Supported documents have JSON-compatible scalar/flow values, exactly one
    top-level `sources`, and a flat list of mappings whose `id` is first.
    Multiline values, block arrays, aliases, tags, and inline comments are
    deliberately rejected rather than partially interpreted.
    """

    top: dict[str, Any] = {}
    sources: list[dict[str, Any]] = []
    path_refs: list[tuple[str, str]] = []
    current: dict[str, Any] | None = None
    mode = "top"
    saw_sources = False

    for line_number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if "\t" in line:
            diagnostics.error("source-yaml-subset", path, f"line {line_number}: tabs are not allowed")
            continue

        if mode == "top":
            match = re.fullmatch(r"([A-Za-z_][A-Za-z0-9_-]*):(?: +(.*))?", line)
            if not match:
                diagnostics.error("source-yaml-subset", path, f"line {line_number}: invalid top-level entry")
                continue
            key, raw = match.groups()
            raw = (raw or "").strip()
            if key in top or (key == "sources" and saw_sources):
                diagnostics.error("source-yaml-subset", path, f"line {line_number}: duplicate key {key}")
                continue
            if key == "sources":
                saw_sources = True
                if raw == "[]":
                    mode = "done"
                elif not raw:
                    mode = "sources"
                else:
                    diagnostics.error(
                        "source-yaml-subset",
                        path,
                        f"line {line_number}: sources must be [] or a following list",
                    )
                    mode = "done"
                continue
            if not raw:
                diagnostics.error("source-yaml-subset", path, f"line {line_number}: {key} needs a value")
                continue
            top[key] = parse_registry_value(raw, path, line_number, diagnostics)
            continue

        if mode == "done":
            diagnostics.error("source-yaml-subset", path, f"line {line_number}: content follows sources: []")
            continue

        start = re.fullmatch(r"  - id: +(.+)", line)
        if start:
            source_id = parse_registry_value(start.group(1).strip(), path, line_number, diagnostics)
            current = {"id": source_id}
            sources.append(current)
            continue
        field = re.fullmatch(r"    ([A-Za-z_][A-Za-z0-9_-]*): +(.+)", line)
        if not field or current is None:
            diagnostics.error(
                "source-yaml-subset",
                path,
                f"line {line_number}: expected two-space '- id' or four-space source field",
            )
            continue
        key, raw = field.groups()
        if key in current:
            diagnostics.error("source-yaml-subset", path, f"line {line_number}: duplicate source field {key}")
            continue
        value = parse_registry_value(raw.strip(), path, line_number, diagnostics)
        current[key] = value
        if key in REPORT_KEYS:
            if isinstance(value, str) and value:
                path_refs.append((key, value))
            else:
                diagnostics.error("source-record-path", path, f"line {line_number}: {key} must be a string")

    if not saw_sources:
        diagnostics.error("source-yaml-subset", path, "exactly one top-level sources key is required")
    elif mode == "sources" and not sources:
        diagnostics.error("source-yaml-subset", path, "empty source lists must use sources: []")
    return top, sources, path_refs


def standard_entries(manifest: dict, diagnostics: Diagnostics, manifest_path: Path) -> list[dict]:
    standards = manifest.get("standards")
    if not isinstance(standards, dict):
        diagnostics.error("manifest-shape", manifest_path, "standards must be an object")
        return []

    entries: list[dict] = []
    core = standards.get("core")
    if isinstance(core, dict):
        entries.append({**core, "kind": "core"})
    else:
        diagnostics.error("manifest-shape", manifest_path, "standards.core must be an object")

    for key in ("profiles", "topics"):
        values = standards.get(key, [])
        if not isinstance(values, list):
            diagnostics.error("manifest-shape", manifest_path, f"standards.{key} must be a list")
            continue
        for value in values:
            if not isinstance(value, dict):
                diagnostics.error("manifest-shape", manifest_path, f"each {key} entry must be an object")
                continue
            entries.append({**value, "kind": key[:-1]})

    spec_kit = standards.get("spec_kit", {})
    if not isinstance(spec_kit, dict):
        diagnostics.error("manifest-shape", manifest_path, "standards.spec_kit must be an object")
    else:
        enabled = spec_kit.get("enabled")
        if not isinstance(enabled, bool):
            diagnostics.error("spec-kit-contract", manifest_path, "standards.spec_kit.enabled must be boolean")
            enabled = False
        if not enabled:
            disabled_expected = {
                "file": None,
                "status": None,
                "source_ids": [],
                "required": False,
                "applies_when": [],
            }
            for key, expected in disabled_expected.items():
                if spec_kit.get(key) != expected:
                    diagnostics.error(
                        "spec-kit-contract",
                        manifest_path,
                        f"disabled spec_kit.{key} must be {expected!r}",
                    )
        elif enabled:
            entries.append(
                {
                    "slug": "spec-kit",
                    "display_name": "Spec Kit",
                    "file": spec_kit.get("file"),
                    "status": spec_kit.get("status"),
                    "source_ids": spec_kit.get("source_ids", []),
                    "required": spec_kit.get("required"),
                    "applies_when": spec_kit.get("applies_when", []),
                    "kind": "integration",
                }
            )
    return entries


def validate_text_tree(root: Path, diagnostics: Diagnostics, *, bundle: bool = False) -> None:
    for path in root.rglob("*"):
        if path.is_symlink():
            diagnostics.error("artifact-symlink", path, "canonical artifacts must not contain symlinks")
            continue
        # Fixtures may intentionally exercise encoding or EOF errors.
        # Still traverse their directories to reject nested symlinks.
        if bundle and path.relative_to(root).parts[:2] in {
            ("conformance", "cases"), ("conformance", "scenarios"),
        }:
            continue
        if path.is_file() and (path.name in TEXT_NAMES or path.suffix in TEXT_SUFFIXES):
            read_text(path, diagnostics)


def parse_frontmatter(text: str, path: Path, diagnostics: Diagnostics) -> dict[str, str]:
    if not text.startswith("---\n"):
        diagnostics.error("frontmatter", path, "SKILL.md must start with YAML frontmatter")
        return {}
    end = text.find("\n---\n", 4)
    if end == -1:
        diagnostics.error("frontmatter", path, "SKILL.md frontmatter is not closed")
        return {}
    values: dict[str, str] = {}
    for line in text[4:end].splitlines():
        match = re.match(r"^([a-z_][a-z0-9_-]*):\s*(.+)$", line)
        if not match:
            diagnostics.error("frontmatter", path, f"unsupported frontmatter line: {line}")
            continue
        key, raw = match.groups()
        if key in values:
            diagnostics.error("duplicate-frontmatter", path, f"duplicate frontmatter field: {key}")
            continue
        parsed = yaml_string_subset(
            raw,
            path,
            diagnostics,
            key,
            allow_plain=key == "name",
        )
        if parsed is not None:
            values[key] = parsed
    if set(values) != {"name", "description"}:
        diagnostics.error(
            "frontmatter-fields",
            path,
            "frontmatter must contain exactly name and description",
        )
    return values


def parse_standard_headers(
    text: str,
    path: Path,
    diagnostics: Diagnostics,
) -> dict[str, str]:
    keys = {
        "Bundle version",
        "File last changed in",
        "Status",
        "Applied",
        "Profile",
        "Local modifications",
    }
    found: dict[str, str] = {}
    for line in markdown_visible_lines(text):
        heading = markdown_heading(line)
        if heading and heading[0] == 2:
            break
        match = re.match(r"^([A-Za-z][A-Za-z ]+):\s*(.*?)\s*$", line)
        if not match or match.group(1) not in keys:
            continue
        key, value = match.groups()
        if key in found:
            diagnostics.error("duplicate-standard-header", path, f"duplicate header: {key}")
            continue
        found[key] = value
    for key in sorted(keys - found.keys()):
        diagnostics.error("standard-header", path, f"missing header: {key}")
    return found


def parse_openai_interface(
    text: str,
    path: Path,
    diagnostics: Diagnostics,
) -> dict[str, str]:
    result: dict[str, str] = {}
    saw_interface = False
    for line_number, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line == "interface:":
            if saw_interface:
                diagnostics.error("openai-yaml", path, "duplicate interface mapping")
            saw_interface = True
            continue
        match = re.match(r"^  (display_name|short_description|default_prompt): +(.+)$", line)
        if not saw_interface or not match:
            diagnostics.error("openai-yaml", path, f"unsupported line {line_number}: {line}")
            continue
        key, raw = match.groups()
        if key in result:
            diagnostics.error("openai-yaml", path, f"duplicate interface field: {key}")
            continue
        parsed = yaml_string_subset(raw, path, diagnostics, key)
        if parsed is not None:
            result[key] = parsed
    if not saw_interface:
        diagnostics.error("openai-yaml", path, "interface mapping is required")
    if set(result) != {"display_name", "short_description", "default_prompt"}:
        diagnostics.error(
            "openai-yaml",
            path,
            "interface must contain display_name, short_description, and default_prompt",
        )
    return result


def locate_skill_creator(explicit: str | None) -> Path:
    explicit = explicit or os.environ.get("SKILL_CREATOR_ROOT")
    if explicit:
        return Path(explicit).expanduser().resolve()
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    return codex_home / "skills" / ".system" / "skill-creator"


def validate_operator(
    operator: Path,
    manifest: dict,
    expected_bundle: Path,
    expected_operator: Path,
    diagnostics: Diagnostics,
    skill_creator_root: Path,
) -> None:
    if not operator.is_dir():
        diagnostics.error("missing-operator", operator, "operator skill directory is missing")
        return
    validate_text_tree(operator, diagnostics)
    skill_path = required_file(operator, "SKILL.md", diagnostics)
    yaml_path = required_file(operator, "agents/openai.yaml", diagnostics)
    ref_path = required_file(operator, "references/standards-source.md", diagnostics)
    if not skill_path or not yaml_path or not ref_path:
        return

    skill_text = read_text(skill_path, diagnostics) or ""
    fields = parse_frontmatter(skill_text, skill_path, diagnostics)
    operator_manifest = manifest.get("operator_skill", {})
    if not isinstance(operator_manifest, dict):
        operator_manifest = {}
    expected_name = operator_manifest.get("name")
    if fields.get("name") != expected_name or operator.name != expected_name:
        diagnostics.error(
            "operator-name",
            skill_path,
            "frontmatter name, operator folder, and manifest operator name must match",
        )
    operator_name = fields.get("name", "")
    if not SLUG_RE.fullmatch(operator_name) or len(operator_name) > 64:
        diagnostics.error(
            "operator-name",
            skill_path,
            "operator name must be a lowercase hyphen slug of at most 64 characters",
        )
    description = fields.get("description", "")
    if not description or "Use when" not in description:
        diagnostics.error("operator-description", skill_path, "description must state what it does and when to use it")
    if len(description) > 1024 or "<" in description or ">" in description:
        diagnostics.error(
            "operator-description",
            skill_path,
            "description must be at most 1024 characters and contain no angle brackets",
        )

    required_phrases = {
        "status/apply gate": "If `STATUS` is not `active`, refuse to apply or refresh project snapshots.",
        "precedence": "outrank reusable standards",
        "copied snapshots": "copied snapshots",
        "resource review": "$standards-resource-review",
        "approval": "explicit user approval",
        "versioning": "Use PATCH",
        "forward testing": "Forward-test",
    }
    verification = manifest.get("verification")
    if isinstance(verification, dict) and "conformance" in verification:
        required_phrases["conformance"] = "conformance"
    instructions = markdown_prose(skill_text)
    for label, phrase in required_phrases.items():
        if phrase not in instructions:
            diagnostics.error("operator-contract", skill_path, f"missing {label} contract: {phrase}")

    ui_text = read_text(yaml_path, diagnostics) or ""
    ui = parse_openai_interface(ui_text, yaml_path, diagnostics)
    if not ui.get("display_name", "").strip():
        diagnostics.error("openai-display-name", yaml_path, "display_name is required")
    short = ui.get("short_description", "")
    if not (25 <= len(short) <= 64):
        diagnostics.error("openai-short-description", yaml_path, "short_description must be 25-64 characters")
    if f"${expected_name}" not in ui.get("default_prompt", ""):
        diagnostics.error("openai-default-prompt", yaml_path, "default_prompt must mention the skill as $<name>")

    ref_text = read_text(ref_path, diagnostics) or ""
    for path_value, label in (
        (str(expected_bundle), "canonical bundle path"),
        (str(expected_operator), "operator path"),
    ):
        if path_value not in ref_text:
            diagnostics.error("operator-reference", ref_path, f"missing declared {label}: {path_value}")
    if str(expected_bundle) not in skill_text:
        diagnostics.error("operator-reference", skill_path, "SKILL.md is missing the canonical bundle path")
    # Staging uses temporary files but the documented command must survive promotion.
    relative_validator = "scripts/validate_standards_system.py"
    script = required_file(operator, relative_validator, diagnostics)
    if script is not None:
        # Check the generated CLI without executing code from a supplied operator.
        source = read_text(script, diagnostics) or ""
        try:
            tree = ast.parse(source, str(script))
            compile(tree, str(script), "exec")
        except (SyntaxError, ValueError, RecursionError) as exc:
            diagnostics.error("validator-incomplete", script, f"invalid validator: {exc}")
        else:
            functions = {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}
            entry = ast.parse('if __name__ == "__main__": raise SystemExit(main())').body[0]
            if not {"main", "parser", "validate_bundle"} <= functions or not any(
                ast.dump(node) == ast.dump(entry) for node in tree.body if isinstance(node, ast.If)
            ):
                diagnostics.error("validator-incomplete", script, "missing generated CLI entry point")
    recipe = shlex.join([
        "python3", str(expected_operator / relative_validator), str(expected_bundle),
        "--operator", str(expected_operator), "--strict",
    ])
    # Schema 1 predates the strict flag in the documented recipe. This exception
    # affects only the documentation check, never the actual validation mode.
    recipes = {recipe}
    if uses_schema_one(manifest):
        recipes.add(recipe.removesuffix(" --strict"))
    if recipes.isdisjoint(ref_text.splitlines()):
        diagnostics.error("validator-reference", ref_path, f"expected validation command: {recipe}")

    quick_validate = skill_creator_root / "scripts" / "quick_validate.py"
    if not quick_validate.is_file():
        diagnostics.warning("official-validator-unavailable", quick_validate, "skill-creator quick validator was not found")
    else:
        result = subprocess.run(
            [sys.executable, str(quick_validate), str(operator)],
            text=True,
            capture_output=True,
        )
        if result.returncode != 0:
            output = (result.stdout + "\n" + result.stderr).strip()
            if "No module named 'yaml'" in output or 'No module named "yaml"' in output:
                diagnostics.warning(
                    "official-validator-dependency",
                    quick_validate,
                    "quick_validate.py could not run because PyYAML is unavailable; structural checks still ran",
                )
            else:
                diagnostics.error("official-validator", operator, output or "quick_validate.py failed")


def validate_discovery_links(
    manifest: dict,
    expected_operator: Path,
    manifest_path: Path,
    defer_links: bool,
    diagnostics: Diagnostics,
) -> None:
    links = manifest.get("discovery_links", [])
    if not isinstance(links, list):
        diagnostics.error("discovery-links", manifest_path, "discovery_links must be a list")
        return
    seen: set[Path] = set()
    for raw in links:
        if not isinstance(raw, str) or not raw:
            diagnostics.error("discovery-links", manifest_path, "each discovery link must be a path string")
            continue
        try:
            lexical = Path(raw).expanduser()
            lexical_absolute = Path(os.path.abspath(lexical))
        except (OSError, RuntimeError, TypeError, ValueError) as exc:
            diagnostics.error("discovery-links", manifest_path, f"invalid discovery link {raw!r}: {exc}")
            continue
        if not lexical.is_absolute():
            diagnostics.error("discovery-links", manifest_path, f"discovery link must be absolute: {raw}")
        if lexical_absolute in seen:
            diagnostics.error("discovery-links", manifest_path, f"duplicate discovery link: {raw}")
        seen.add(lexical_absolute)
        if lexical.name != expected_operator.name:
            diagnostics.error(
                "discovery-links",
                manifest_path,
                f"discovery link name must be {expected_operator.name}: {raw}",
            )
        if defer_links:
            continue
        if not os.path.lexists(lexical):
            diagnostics.error("missing-discovery-link", lexical, "declared discovery link is missing")
            continue
        if not lexical.is_symlink():
            diagnostics.error("discovery-link-type", lexical, "discovery entry must be a symlink")
            continue
        try:
            target = lexical.resolve(strict=True)
        except (OSError, RuntimeError, ValueError) as exc:
            diagnostics.error("broken-discovery-link", lexical, str(exc))
            continue
        if target != expected_operator.resolve():
            diagnostics.error(
                "divergent-discovery-link",
                lexical,
                f"link resolves to {target}, expected {expected_operator.resolve()}",
            )


def nonempty_string_list(value: Any) -> bool:
    return (
        isinstance(value, list)
        and bool(value)
        and all(isinstance(item, str) and item.strip() for item in value)
    )


def markdown_fence_view(line: str) -> tuple[str, str]:
    """Return opening content and the continuation prefix for its containers."""
    prefix = ""
    while True:
        quote = re.match(r"^ {0,3}>[ \t]?", line)
        if quote:
            prefix += r" {0,3}>[ \t]?"
            line = line[quote.end():]
            continue
        item = re.match(r"^ {0,3}(?:[-+*]|\d+[.)])[ \t]+", line)
        if item:
            prefix += " " * len(item.group().expandtabs(4))
            line = line[item.end():]
            continue
        return line, prefix


# Backtick fences cannot contain backticks in their info string.
FENCE_START = re.compile(r"^ {0,3}(`{3,}(?=[^`]*$)|~{3,})")


# Inline code may span soft line breaks, but cannot cross a paragraph.
CODE_SPAN = r"(?<!`)(`+)(?!`)(?:[^\n]|\n(?![ \t]*\n| {0,3}#{1,6}(?:[ \t\n]|$)))*?(?<!`)\1(?!`)"


def protect_inline_openers(text: str) -> str:
    """Keep literal comment openers out of block parsing, preserving exact commands."""
    def protect(match: re.Match[str]) -> str:
        if match.group("command"):
            return match.group()
        return match.group().replace("<!--", "&lt;!--")

    # A backtick inside a fenced example cannot pair with later prose.
    # Split at delimiter lines, including fences nested in lists and quotes.
    spans = re.compile(
        CODE_SPAN + r"|(?P<command>^Command: [^\n]+ \| Result: \S+$)", re.MULTILINE,
    )
    chunks: list[str] = []
    pending: list[str] = []
    for line in text.splitlines(keepends=True):
        content, _ = markdown_fence_view(line)
        if FENCE_START.match(content):
            chunks.append(spans.sub(protect, "".join(pending)))
            pending.clear()
            chunks.append(line)
        else:
            pending.append(line)
    chunks.append(spans.sub(protect, "".join(pending)))
    return "".join(chunks)


def markdown_visible_lines(
    text: str, *, count_code: bool = False, keep_markers: bool = False,
    keep_prompts: bool = False,
) -> list[str]:
    visible: list[str] = []
    container: re.Pattern[str] | None = None
    html_end: re.Pattern[str] | None = None
    html_container: re.Pattern[str] | None = None
    comment_lines: list[str] = []
    paragraph = False
    list_widths: list[int] = []
    for line in protect_inline_openers(text).splitlines():
        # Indented code cannot interrupt a paragraph. Skipped blocks reset it.
        continuation_line = paragraph
        paragraph = False
        if comment_lines:
            fragment, end, line = line.partition("-->")
            comment_lines.append(fragment)
            if not end:
                continue
            if keep_markers:
                marker = RULE_MARKER_RE.fullmatch("<!--" + "\n".join(comment_lines) + "-->")
                if marker:
                    value = " ".join(marker[1].splitlines())
                    visible[-1] += f"<!-- rule-id: {value} -->"
            comment_lines.clear()
        if html_end is not None:
            # An HTML example ends when its enclosing list or quote ends.
            if not line.strip() or (html_container and html_container.match(line.expandtabs(4))):
                closing = html_end.search(line)
                if not closing:
                    continue
                line = line[closing.end():]
            html_end = html_container = None
        if container is not None:
            continuation = container.match(line)
            if continuation or not line.strip():
                # Only strip the opening container. Any new quote or list
                # marker in the code is literal text, not a closing fence.
                if continuation and closer.fullmatch(line[continuation.end():]):
                    container = None
                elif keep_prompts:
                    visible.append(line)
                elif count_code and continuation and line[continuation.end():].strip():
                    # A command can populate a section without becoming a heading or evidence.
                    visible.append("code")
                continue
            # Leaving a list or quote ends its nested block.
            container = None
        # Measure fence indentation from the current
        # list item's content column. Evidence fields remain top-level.
        parent = 0
        original_line = line
        if line.strip():
            expanded = line.expandtabs(4)
            indent = len(expanded) - len(expanded.lstrip(" "))
            while list_widths and indent < list_widths[-1]:
                list_widths.pop()
            parent = list_widths[-1] if list_widths else 0
            item = re.match(r" {0,3}(?:[-+*]|\d+[.)]) +", expanded[parent:])
            if item:
                list_widths.append(parent + item.end())
            if parent:
                line = expanded[parent:]
        content, prefix = markdown_fence_view(line)
        while example := re.match(r"^ {0,3}<(pre|code|samp|textarea|script|style)(?:\s|>|$)", content, re.IGNORECASE):
            end_tag = re.compile(rf"</{example[1]}\s*>", re.IGNORECASE)
            closing = end_tag.search(content)
            if not closing:
                html_container = re.compile(" " * parent + prefix)
                html_end = end_tag
                break
            line = original_line = content[closing.end():]
            content, prefix = markdown_fence_view(line)
        if html_end is not None:
            continue
        opening = FENCE_START.match(content)
        if opening:
            fence = opening.group(1)
            container = re.compile(" " * parent + prefix)
            closer = re.compile(r" {0,3}" + re.escape(fence[0]) + f"{{{len(fence)},}}" + r"[ \t]*")
            continue
        if not continuation_line and line.expandtabs(4).startswith("    "):
            if keep_prompts:
                visible.append(original_line)
            elif count_code and line.strip():
                visible.append("code")
            continue
        if not keep_markers:
            line = original_line
        # A fence or HTML example owns its contents. Outside those blocks,
        # consume comments before the next line can change container state.
        if "<!--" in line and not re.fullmatch(r"Command: .+ \| Result: \S+", line):
            parts = []
            while "<!--" in line:
                before, _, tail = line.partition("<!--")
                parts.append(before)
                # An odd run of backslashes escapes the opening angle bracket.
                # Keep the visible punctuation without creating a marker.
                if (len(before) - len(before.rstrip("\\"))) % 2:
                    parts.append(r"<\!--")
                    line = tail
                    continue
                body, end, line = tail.partition("-->")
                if not end:
                    comment_lines.append(body)
                    break
                comment = f"<!--{body}-->"
                if keep_markers and RULE_MARKER_RE.fullmatch(comment):
                    parts.append(comment)
            line = "".join(parts) + line
        paragraph = bool(line.strip()) and not comment_lines and not markdown_heading(line)
        visible.append(line)
    return visible


def markdown_heading(line: str) -> tuple[int, str] | None:
    match = re.match(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$", line)
    if not match:
        return None
    heading = re.sub(r"[ \t]+#+[ \t]*$", "", match.group(2) or "").strip()
    if not heading:
        return None
    return len(match.group(1)), heading


def markdown_prose(text: str, *, keep_markers: bool = False, count_code: bool = False) -> str:
    """Remove examples and withdrawn text before checking narrative or evidence."""
    return "\n".join(markdown_visible_lines(
        text, count_code=count_code, keep_markers=keep_markers,
    ))


def populated_headings(text: str) -> set[str]:
    """Count H2 sections with visible content, including their subsections."""
    visible = markdown_prose(text, count_code=True)
    current: str | None = None
    populated: set[str] = set()
    for line in visible.splitlines():
        heading = markdown_heading(line)
        if heading:
            level, name = heading
            if level <= 2:
                current = visible_heading(name).lower() if level == 2 else None
        elif current and not line.startswith(("    ", "\t")) and any(c.isalnum() for c in line):
            populated.add(current)
    return populated


def missing_required_sections(
    headings: set[str], required: dict[str, tuple[str, ...]],
) -> list[str]:
    candidates = {
        label: [
            heading for heading in sorted(headings)
            if not (label == "enforceable guidance" and re.search(r"\bscope\b", heading))
            # Validation evidence does not identify the source of an adoption.
            and not (label == "evidence" and re.search(r"\b(?:validation|tests?|testing|conformance)\b", heading))
            and any(re.search(rf"\b{re.escape(token)}\b", heading) for token in tokens)
        ]
        for label, tokens in required.items()
    }
    # Match each obligation to its own H2. Reassign ambiguous titles when
    # another matching section is available, regardless of document order.
    assigned: dict[str, str] = {}

    def assign(label: str, visited: set[str]) -> bool:
        for heading in candidates[label]:
            if heading in visited:
                continue
            visited.add(heading)
            if heading not in assigned or assign(assigned[heading], visited):
                assigned[heading] = label
                return True
        return False

    return [label for label in required if not assign(label, set())]


def snapshot_references(text: str, filename: str | None = None) -> set[str]:
    text = "\n".join(markdown_visible_lines(text, keep_prompts=True))
    # Preserve exact matching for manifest filenames, including spaces.
    name = re.escape(filename) if filename is not None else r"""[^\s/`<>|?#"'()\[\]]+?\.md"""
    path = rf"docs/standards/(?P<name>{name})"
    matches = re.finditer(
        rf"(?<![\w./-])(?P<em>\*{{1,3}}|_{{1,3}})?(?:\./)?{path}(?(em)(?P=em))"
        r"(?=[\s>?|`#'\")\],;:]|\.(?:\s|$)|$)",
        text,
    )
    return {match["name"] for match in matches}


def references_snapshot(text: str, filename: str) -> bool:
    return filename in snapshot_references(text, filename)


# Recognize inline tags including quoted attributes. Comparison operators
# and text between them are visible heading content.
INLINE_TAG = (
    r"</[A-Za-z][A-Za-z0-9-]*\s*>|<[A-Za-z][A-Za-z0-9-]*"
    r"(?:\s+[A-Za-z_:][A-Za-z0-9_.:-]*"
    r"""(?:\s*=\s*(?:[^\s"'=`<>]+|'[^']*'|"[^"]*"))?)*\s*/?>"""
)


def visible_heading(heading: str) -> str:
    # Keep visible inline link labels and leave link syntax in code literal.
    heading = re.sub(
        CODE_SPAN + r"|\[(?P<label>[^\]]*)\]\((?:[^()]|\([^()]*\))*\)",
        lambda match: match.group() if match[1] else match["label"],
        heading,
    )
    heading = re.sub(
        CODE_SPAN + "|" + INLINE_TAG, lambda match: match.group() if match[1] else "", heading,
    )
    heading = re.sub(
        CODE_SPAN + r"|(?<![\w\\])(?P<em>_{1,2})(?!\s)(?P<body>.+?)(?<!\s)(?P=em)(?!\w)",
        lambda match: match.group() if match[1] else match["body"],
        heading,
    )
    return heading


def markdown_anchor(heading: str, counts: dict[str, int]) -> str | None:
    heading = visible_heading(heading)
    base = re.sub(r"[^\w -]", "", heading.lower())
    base = base.replace(" ", "-")
    if not base:
        return None
    candidate = base
    while candidate in counts:
        counts[base] += 1
        candidate = f"{base}-{counts[base]}"
    counts[candidate] = 0
    return candidate


def markdown_rule_structure(
    text: str,
) -> tuple[set[str], list[tuple[str, str | None]]]:
    anchors: set[str] = set()
    markers: list[tuple[str, str | None]] = []
    counts: dict[str, int] = {}
    current_anchor: str | None = None
    # Backtick runs of equal length delimit a span, including soft line breaks.
    # Keep heading text and all markers outside code. Blank lines end a paragraph.
    def without_examples(match: re.Match[str]) -> str:
        return RULE_MARKER_RE.sub("", match.group())

    prose = markdown_prose(text, keep_markers=True)
    # Exclude marker comments inside inline HTML examples as well as
    # backtick spans. Keep surrounding headings and genuine markers.
    example = (
        CODE_SPAN
        + r'''|(?i:<(?P<tag>code|samp|pre|textarea|script|style)(?=[\s>])(?:[^>"']|"[^"]*"|'[^']*')*>)'''
        + r"(?s:.*?)(?i:</(?P=tag)\s*>)"
    )
    prose = re.sub(example, without_examples, prose)
    for line in prose.splitlines():
        parsed_heading = markdown_heading(RULE_MARKER_RE.sub("", line))
        if parsed_heading is not None:
            current_anchor = markdown_anchor(parsed_heading[1], counts)
            if current_anchor is not None:
                anchors.add(current_anchor)
        markers.extend(
            (rule_id, current_anchor) for rule_id in RULE_MARKER_RE.findall(line)
        )
    return anchors, markers


def markdown_evidence_sections(text: str, label: str) -> list[str]:
    # Preserve complete commands verbatim, including shell backticks. A span
    # starting before a command or outcome hides all the enclosed fields.
    def strip_example(match: re.Match[str]) -> str:
        if match.group("command") or match.group("heading"):
            return match.group()
        return " " + "\n" * match.group().count("\n")

    prose = re.sub(
        CODE_SPAN + r"|(?P<heading>^ {0,3}#{1,6}[ \t]+[^\n]*)|(?P<command>^Command: [^\n]+ \| Result: \S+$)",
        strip_example, markdown_prose(text), flags=re.MULTILINE,
    )
    lines = prose.splitlines()
    headings: list[tuple[int, int, str]] = []
    for index, line in enumerate(lines):
        parsed = markdown_heading(line)
        if parsed is not None:
            headings.append((index, parsed[0], parsed[1].lower()))
    title = (
        "integration consistency gate" if label == "integration_consistency"
        else "validation and consistency evidence"
    )
    matches = [(index, level) for index, level, heading in headings
               if level == 2 and heading == title]
    sections: list[str] = []
    for index, level in matches:
        end = len(lines)
        for next_index, next_level, _ in headings:
            if next_index > index and next_level <= level:
                end = next_index
                break
        sections.append("\n".join(lines[index + 1 : end]).strip("\n"))
    return sections


def duplicate_strings(values: list[str]) -> set[str]:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for value in values:
        if value in seen:
            duplicates.add(value)
        seen.add(value)
    return duplicates


def validate_conformance_evidence(
    bundle: Path,
    catalog_path: Path,
    value: Any,
    diagnostics: Diagnostics,
    label: str,
    standards_version: str,
    expected_status: str,
) -> dict[str, Any] | None:
    if not isinstance(value, str) or not value.strip():
        diagnostics.error(
            "conformance-evidence",
            catalog_path,
            f"{label} evidence must be an intake report path",
        )
        return None
    evidence_path = validate_record_path(
        bundle,
        value,
        diagnostics,
        f"{label} evidence",
    )
    if evidence_path is None:
        return None
    evidence_text = read_text(evidence_path, diagnostics) or ""
    sections = markdown_evidence_sections(evidence_text, label)
    if len(sections) != 1:
        diagnostics.error(
            "conformance-evidence",
            evidence_path,
            f"{label} evidence must contain exactly one required H2 section",
        )
        return None
    section = sections[0]
    structured_prefixes = (
        "Outcome: ",
        "Standards-Version: ",
        "Rule: ",
        "Command: ",
        "Check: ",
    )
    unstructured_text = "\n".join(
        line
        for line in section.splitlines()
        if not line.startswith(structured_prefixes)
    )
    if expected_status == "passed" and FAILED_EVIDENCE_RE.search(unstructured_text):
        diagnostics.error(
            "conformance-evidence",
            evidence_path,
            f"{label} evidence contains a failed or incomplete outcome",
        )
    elif unstructured_text.strip():
        diagnostics.error(
            "conformance-evidence",
            evidence_path,
            f"{label} evidence requires structured fields only. Move notes outside the section.",
        )

    outcomes = [
        line[len("Outcome: ") :]
        for line in section.splitlines()
        if line.startswith("Outcome: ")
    ]
    if outcomes != [expected_status]:
        diagnostics.error(
            "conformance-evidence",
            evidence_path,
            f"{label} evidence requires exactly one 'Outcome: {expected_status}' field",
        )
    evidence_versions = [
        line[len("Standards-Version: ") :]
        for line in section.splitlines()
        if line.startswith("Standards-Version: ")
    ]
    if evidence_versions != [standards_version]:
        diagnostics.error(
            "conformance-evidence",
            evidence_path,
            f"{label} evidence requires exactly one Standards-Version matching {standards_version}",
        )

    checks: set[str] = set()
    results: set[str] = set()
    rule_ids: list[str] = []
    rule_owners: dict[str, str] = {}
    commands: list[str] = []
    for line in section.splitlines():
        if line.startswith("Rule: "):
            if label == "integration_consistency":
                match = re.fullmatch(
                    r"Rule: ([A-Z0-9]+(?:-[A-Z0-9]+)+) \| "
                    r"Owner: ([a-z0-9]+(?:-[a-z0-9]+)*) \| Result: (\S+)",
                    line,
                )
                if match is None:
                    diagnostics.error(
                        "conformance-evidence",
                        evidence_path,
                        f"invalid integration rule result line: {line}",
                    )
                    continue
                rule_id, owner, result = match.groups()
                rule_owners[rule_id] = owner
            else:
                match = re.fullmatch(
                    r"Rule: ([A-Z0-9]+(?:-[A-Z0-9]+)+) \| Result: (\S+)",
                    line,
                )
                if match is None:
                    diagnostics.error(
                        "conformance-evidence",
                        evidence_path,
                        f"invalid validation rule result line: {line}",
                    )
                    continue
                rule_id, result = match.groups()
            rule_ids.append(rule_id)
            results.add(result)
            if result not in {"passed", expected_status}:
                diagnostics.error(
                    "conformance-evidence",
                    evidence_path,
                    f"{label} evidence records invalid result for {rule_id}",
                )
        elif line.startswith("Check: "):
            match = re.fullmatch(r"Check: ([a-z0-9-]+) \| Result: (passed|failed)", line)
            if label != "integration_consistency" or match is None:
                diagnostics.error("conformance-evidence", evidence_path, f"invalid check: {line}")
                continue
            check, result = match.groups()
            if check in checks or result not in {"passed", expected_status}:
                diagnostics.error("conformance-evidence", evidence_path, f"inconsistent check: {line}")
            checks.add(check)
            results.add(result)
        elif line.startswith("Command: "):
            match = re.fullmatch(r"Command: (.+) \| Result: (\S+)", line)
            if label == "integration_consistency" or match is None:
                diagnostics.error(
                    "conformance-evidence",
                    evidence_path,
                    f"invalid command result line for {label}: {line}",
                )
                continue
            command, result = match.groups()
            commands.append(command)
            results.add(result)
            if result not in {"passed", expected_status}:
                diagnostics.error(
                    "conformance-evidence",
                    evidence_path,
                    f"validation evidence records invalid command: {command}",
                )

    if results and expected_status not in results:
        diagnostics.error(
            "conformance-evidence", evidence_path,
            f"{label} evidence has no result matching {expected_status}",
        )
    for rule_id in sorted(duplicate_strings(rule_ids)):
        diagnostics.error(
            "conformance-evidence",
            evidence_path,
            f"{label} evidence duplicates rule {rule_id}",
        )
    for command in sorted(duplicate_strings(commands)):
        diagnostics.error(
            "conformance-evidence",
            evidence_path,
            f"validation evidence duplicates command: {command}",
        )
    return {
        "path": evidence_path,
        "rules": rule_ids,
        "owners": rule_owners,
        "commands": commands,
    }


def validate_conformance_status(
    bundle: Path,
    catalog_path: Path,
    catalog: dict[str, Any],
    key: str,
    active: bool,
    diagnostics: Diagnostics,
    standards_version: str,
) -> dict[str, Any] | None:
    value = catalog.get(key)
    if not isinstance(value, dict):
        diagnostics.error(
            "conformance-result",
            catalog_path,
            f"{key} must be an object",
        )
        return None
    result_status = value.get("status")
    if (
        not isinstance(result_status, str)
        or result_status not in {"pending", "passed", "failed"}
    ):
        diagnostics.error(
            "conformance-result",
            catalog_path,
            f"{key}.status must be pending, passed, or failed",
        )
        return None
    checked_on = value.get("checked_on")
    evidence = value.get("evidence")
    if result_status == "pending":
        if checked_on is not None or evidence is not None:
            diagnostics.error(
                "conformance-result",
                catalog_path,
                f"pending {key} must use null checked_on and evidence",
            )
    else:
        try:
            dt.date.fromisoformat(checked_on)
        except (TypeError, ValueError):
            diagnostics.error(
                "conformance-result",
                catalog_path,
                f"{key}.checked_on must be YYYY-MM-DD after review",
            )
        evidence_record = validate_conformance_evidence(
            bundle,
            catalog_path,
            evidence,
            diagnostics,
            key,
            standards_version,
            result_status,
        )
    if result_status == "pending":
        evidence_record = None
    if active and result_status != "passed":
        diagnostics.error(
            "conformance-result",
            catalog_path,
            f"active conformance requires {key}.status=passed",
        )
    return evidence_record


def validate_conformance_artifact(
    bundle: Path,
    catalog_path: Path,
    raw: Any,
    diagnostics: Diagnostics,
    label: str,
    category: str | None,
) -> None:
    if not isinstance(raw, str) or not raw.strip():
        diagnostics.error(
            "conformance-artifact",
            catalog_path,
            f"{label} must be a bundle-relative path",
        )
        return
    candidate = contained_path(bundle, raw, diagnostics, label)
    if candidate is None:
        return
    relative = candidate.relative_to(bundle)
    categories = (category,) if category else ("cases", "scenarios")
    if (
        len(relative.parts) < 3
        or relative.parts[0] != "conformance"
        or relative.parts[1] not in categories
    ):
        diagnostics.error(
            "conformance-artifact",
            candidate,
            f"{label} must stay under " + " or ".join(f"conformance/{name}/" for name in categories),
        )
        return
    if (
        candidate.is_symlink()
        or not candidate.exists()
        or not (candidate.is_file() or candidate.is_dir())
    ):
        diagnostics.error(
            "conformance-artifact",
            candidate,
            f"{label} does not exist as a regular file or directory",
        )


def validate_conformance(
    bundle: Path,
    manifest_path: Path,
    manifest: dict[str, Any],
    version: str,
    status: Any,
    entries_by_slug: dict[str, dict[str, Any]],
    source_by_id: dict[str, dict[str, Any]],
    standard_text_by_slug: dict[str, str],
    diagnostics: Diagnostics,
) -> None:
    verification = manifest.get("verification")
    if not isinstance(verification, dict):
        if verification is not None:
            diagnostics.error(
                "verification-plan",
                manifest_path,
                "verification must be an object",
            )
        return
    if "conformance" not in verification:
        return
    config = verification["conformance"]
    if not isinstance(config, dict):
        diagnostics.error(
            "conformance-config",
            manifest_path,
            "verification.conformance must be an object",
        )
        return
    if not uses_schema_one(config):
        diagnostics.error(
            "conformance-config",
            manifest_path,
            "verification.conformance.schema_version must be 1",
        )
    run_commands = config.get("run_commands")
    if not isinstance(run_commands, list) or any(
        not isinstance(command, str) or not command.strip()
        for command in (run_commands if isinstance(run_commands, list) else [])
    ):
        diagnostics.error(
            "conformance-config",
            manifest_path,
            "verification.conformance.run_commands must be a string list",
        )
        run_commands = []
    elif len(set(run_commands)) != len(run_commands):
        diagnostics.error(
            "conformance-config",
            manifest_path,
            "verification.conformance.run_commands contains duplicates",
        )

    readme_path = required_file(bundle, "conformance/README.md", diagnostics)
    if readme_path is not None:
        read_text(readme_path, diagnostics)

    catalog_raw = config.get("catalog")
    if not isinstance(catalog_raw, str) or not catalog_raw.strip():
        diagnostics.error(
            "conformance-config",
            manifest_path,
            "verification.conformance.catalog must be a bundle-relative JSON path",
        )
        return
    catalog_path = contained_path(
        bundle,
        catalog_raw,
        diagnostics,
        "verification.conformance.catalog",
    )
    if catalog_path is None:
        return
    relative_catalog = catalog_path.relative_to(bundle)
    if (
        len(relative_catalog.parts) != 2
        or relative_catalog.parts[0] != "conformance"
        or catalog_path.suffix != ".json"
    ):
        diagnostics.error(
            "conformance-config",
            catalog_path,
            "conformance catalog must be a JSON file directly under conformance/",
        )
        return
    if not catalog_path.is_file() or catalog_path.is_symlink():
        diagnostics.error(
            "conformance-config",
            catalog_path,
            "declared conformance catalog is missing or not a regular file",
        )
        return
    catalog_text = read_text(catalog_path, diagnostics) or ""
    try:
        catalog = json.loads(catalog_text, object_pairs_hook=unique_json_object)
    except ValueError as exc:
        diagnostics.error("conformance-json", catalog_path, str(exc))
        return
    if not isinstance(catalog, dict):
        diagnostics.error(
            "conformance-shape",
            catalog_path,
            "conformance catalog root must be an object",
        )
        return
    if not uses_schema_one(catalog):
        diagnostics.error(
            "conformance-schema",
            catalog_path,
            "conformance schema_version must be 1",
        )
    if catalog.get("standards_version") != version:
        diagnostics.error(
            "conformance-version",
            catalog_path,
            "conformance standards_version must match VERSION",
        )

    catalog_version = catalog.get("standards_version")
    evidence_version = catalog_version if isinstance(catalog_version, str) else version
    active = status == "active"
    consistency_evidence = validate_conformance_status(
        bundle,
        catalog_path,
        catalog,
        "integration_consistency",
        active,
        diagnostics,
        evidence_version,
    )
    validation_evidence = validate_conformance_status(
        bundle,
        catalog_path,
        catalog,
        "validation_result",
        active,
        diagnostics,
        evidence_version,
    )

    rules = catalog.get("rules")
    if not isinstance(rules, list):
        diagnostics.error(
            "conformance-shape",
            catalog_path,
            "conformance rules must be a list",
        )
        return
    catalog_ids: set[str] = set()
    catalog_owner: dict[str, str] = {}
    needs_commands = False
    standard_anchors: dict[str, set[str]] = {}
    marker_owner: dict[str, str] = {}
    marker_section: dict[str, str | None] = {}
    markers_by_owner: dict[str, set[str]] = {}
    for owner, standard_text in standard_text_by_slug.items():
        anchors, markers = markdown_rule_structure(standard_text)
        standard_anchors[owner] = anchors
        markers_by_owner[owner] = set()
        for rule_id, section in markers:
            if not RULE_ID_RE.fullmatch(rule_id):
                diagnostics.error(
                    "conformance-rule-id",
                    bundle / "standards" / entries_by_slug[owner].get("file", ""),
                    f"expected an uppercase hyphenated rule ID in marker, got {rule_id!r}",
                )
                continue
            markers_by_owner[owner].add(rule_id)
            if rule_id in marker_owner:
                diagnostics.error(
                    "conformance-rule-id",
                    bundle / "standards" / entries_by_slug[owner].get("file", ""),
                    f"duplicate rule marker: {rule_id}",
                )
                continue
            marker_owner[rule_id] = owner
            marker_section[rule_id] = section

    for index, rule in enumerate(rules):
        label = f"rules[{index}]"
        if not isinstance(rule, dict):
            diagnostics.error(
                "conformance-rule",
                catalog_path,
                f"{label} must be an object",
            )
            continue
        rule_id = rule.get("id")
        if not isinstance(rule_id, str) or not RULE_ID_RE.fullmatch(rule_id):
            diagnostics.error(
                "conformance-rule-id",
                catalog_path,
                f"{label}.id must be an uppercase hyphenated rule ID",
            )
            continue
        if rule_id in catalog_ids:
            diagnostics.error(
                "conformance-rule-id",
                catalog_path,
                f"duplicate conformance rule ID: {rule_id}",
            )
            continue
        catalog_ids.add(rule_id)

        owner = rule.get("owner")
        owner_entry = entries_by_slug.get(owner) if isinstance(owner, str) else None
        if owner_entry is None:
            diagnostics.error(
                "conformance-owner",
                catalog_path,
                f"{rule_id} owner must name a declared standards slug",
            )
            continue
        catalog_owner[rule_id] = owner
        if owner_entry.get("status") != "adopted":
            diagnostics.error(
                "conformance-owner",
                catalog_path,
                f"{rule_id} cannot target draft standard {owner}",
            )

        owner_file = owner_entry.get("file")
        location = rule.get("location")
        expected_location = f"standards/{owner_file}#"
        if (
            not isinstance(location, str)
            or not location.startswith(expected_location)
            or len(location) == len(expected_location)
        ):
            diagnostics.error(
                "conformance-location",
                catalog_path,
                f"{rule_id} location must be {expected_location}<section>",
            )
        else:
            location_anchor = location[len(expected_location) :]
            if location_anchor not in standard_anchors.get(owner, set()):
                diagnostics.error(
                    "conformance-location",
                    catalog_path,
                    f"{rule_id} location does not resolve to a heading in {owner_file}",
                )
            elif (
                marker_owner.get(rule_id) == owner
                and marker_section.get(rule_id) != location_anchor
            ):
                diagnostics.error(
                    "conformance-location",
                    catalog_path,
                    f"{rule_id} location must name the heading containing its rule marker",
                )

        source_ids = rule.get("source_ids")
        if not nonempty_string_list(source_ids):
            diagnostics.error(
                "conformance-sources",
                catalog_path,
                f"{rule_id} source_ids must be a non-empty string list",
            )
            source_ids = []
        elif len(set(source_ids)) != len(source_ids):
            diagnostics.error(
                "conformance-sources",
                catalog_path,
                f"{rule_id} source_ids contains duplicates",
            )
        owner_sources = owner_entry.get("source_ids")
        owner_sources = owner_sources if isinstance(owner_sources, list) else []
        for source_id in source_ids:
            source = source_by_id.get(source_id)
            if source is None:
                diagnostics.error(
                    "conformance-sources",
                    catalog_path,
                    f"{rule_id} references unknown source {source_id}",
                )
                continue
            source_status = source.get("status")
            if (
                not isinstance(source_status, str)
                or source_status.lower() not in APPROVED_SOURCE_STATUSES
            ):
                diagnostics.error(
                    "conformance-sources",
                    catalog_path,
                    f"{rule_id} source {source_id} is not approved",
                )
            if source_id not in owner_sources:
                diagnostics.error(
                    "conformance-sources",
                    catalog_path,
                    f"{rule_id} source {source_id} is absent from owner {owner}",
                )

        applies_when = rule.get("applies_when")
        if not nonempty_string_list(applies_when):
            diagnostics.error(
                "conformance-applicability",
                catalog_path,
                f"{rule_id} applies_when must be a non-empty string list",
            )

        validation = rule.get("validation")
        if not isinstance(validation, dict):
            diagnostics.error(
                "conformance-validation",
                catalog_path,
                f"{rule_id} validation must be an object",
            )
            continue
        kind = validation.get("kind")
        if not isinstance(kind, str) or kind not in CONFORMANCE_KINDS:
            diagnostics.error(
                "conformance-validation",
                catalog_path,
                f"{rule_id} validation.kind must be one of {sorted(CONFORMANCE_KINDS)}",
            )
            continue
        assertions = validation.get("assertions")
        if not nonempty_string_list(assertions):
            diagnostics.error(
                "conformance-validation",
                catalog_path,
                f"{rule_id} validation.assertions must be a non-empty string list",
            )
        requires_commands = kind in {"executable-fixture", "static-analysis", "project-command"}
        if requires_commands or validation.get("commands", []) != []:
            commands = validation.get("commands")
            if not nonempty_string_list(commands):
                diagnostics.error(
                    "conformance-validation",
                    catalog_path,
                    f"{rule_id} {kind} validation needs commands",
                )
                commands = []
            else:
                needs_commands = True
            for command in commands:
                if command not in run_commands:
                    diagnostics.error(
                        "conformance-validation",
                        catalog_path,
                        f"{rule_id} command is absent from verification.conformance.run_commands: {command}",
                    )
        required_category = {
            "executable-fixture": "cases",
            "static-analysis": "cases",
            "review-scenario": "scenarios",
        }.get(kind)
        if required_category or "artifact" in validation:
            validate_conformance_artifact(
                bundle,
                catalog_path,
                validation.get("artifact"),
                diagnostics,
                f"{rule_id} validation.artifact",
                required_category,
            )
        if kind in {"review-scenario", "decision-review"}:
            reason = validation.get("automation_reason")
            if not isinstance(reason, str) or not reason.strip():
                diagnostics.error(
                    "conformance-validation",
                    catalog_path,
                    f"{rule_id} {kind} needs automation_reason",
                )
        if kind == "decision-review":
            procedure = validation.get("procedure")
            if not isinstance(procedure, str) or not procedure.strip():
                diagnostics.error(
                    "conformance-validation",
                    catalog_path,
                    f"{rule_id} decision-review needs procedure",
                )

    for rule_id in sorted(catalog_ids - marker_owner.keys()):
        diagnostics.error(
            "conformance-coverage",
            catalog_path,
            f"catalog rule {rule_id} has no standard rule marker",
        )
    for rule_id in sorted(marker_owner.keys() - catalog_ids):
        owner = marker_owner[rule_id]
        diagnostics.error(
            "conformance-coverage",
            bundle / "standards" / entries_by_slug[owner].get("file", ""),
            f"rule marker {rule_id} has no catalog entry",
        )
    for rule_id in sorted(catalog_ids & marker_owner.keys()):
        if catalog_owner.get(rule_id) != marker_owner[rule_id]:
            diagnostics.error(
                "conformance-owner",
                catalog_path,
                f"{rule_id} catalog owner and standard marker owner disagree",
            )

    if consistency_evidence is not None:
        evidence_path = consistency_evidence["path"]
        evidence_rules = set(consistency_evidence["rules"])
        for rule_id in sorted(catalog_ids - evidence_rules):
            diagnostics.error(
                "conformance-evidence",
                evidence_path,
                f"integration consistency evidence omits rule {rule_id}",
            )
        for rule_id in sorted(evidence_rules - catalog_ids):
            diagnostics.error(
                "conformance-evidence",
                evidence_path,
                f"integration consistency evidence has undeclared rule {rule_id}",
            )
        for rule_id in sorted(catalog_ids & evidence_rules):
            expected_owner = catalog_owner.get(rule_id)
            if (
                expected_owner is not None
                and consistency_evidence["owners"].get(rule_id) != expected_owner
            ):
                diagnostics.error(
                    "conformance-evidence",
                    evidence_path,
                    f"integration consistency evidence owner disagrees for {rule_id}",
                )
    if validation_evidence is not None:
        evidence_path = validation_evidence["path"]
        evidence_rules = set(validation_evidence["rules"])
        for rule_id in sorted(catalog_ids - evidence_rules):
            diagnostics.error(
                "conformance-evidence",
                evidence_path,
                f"validation evidence omits rule {rule_id}",
            )
        for rule_id in sorted(evidence_rules - catalog_ids):
            diagnostics.error(
                "conformance-evidence",
                evidence_path,
                f"validation evidence has undeclared rule {rule_id}",
            )
        evidence_commands = set(validation_evidence["commands"])
        expected_commands = set(run_commands)
        for command in sorted(expected_commands - evidence_commands):
            diagnostics.error(
                "conformance-evidence",
                evidence_path,
                f"validation evidence omits command: {command}",
            )
        for command in sorted(evidence_commands - expected_commands):
            diagnostics.error(
                "conformance-evidence",
                evidence_path,
                f"validation evidence has undeclared command: {command}",
            )

    if active:
        if not rules:
            diagnostics.error(
                "conformance-coverage",
                catalog_path,
                "active conformance catalog cannot be empty",
            )
        for owner, entry in entries_by_slug.items():
            if entry.get("status") == "adopted" and not markers_by_owner.get(owner):
                diagnostics.error(
                    "conformance-coverage",
                    bundle / "standards" / entry.get("file", ""),
                    f"adopted standard {owner} has no conformance rule markers",
                )
        if needs_commands and not run_commands:
            diagnostics.error(
                "conformance-config",
                manifest_path,
                "executable conformance rules require run_commands",
            )


def validate_bundle(
    bundle: Path,
    operator_override: Path | None,
    expected_bundle: Path,
    expected_operator_override: Path | None,
    require_active: bool,
    defer_links: bool,
    diagnostics: Diagnostics,
    skill_creator_root: Path,
) -> dict | None:
    if not bundle.is_dir():
        diagnostics.error("missing-bundle", bundle, "bundle directory is missing")
        return None
    validate_text_tree(bundle, diagnostics, bundle=True)

    required = [
        "STATUS",
        "VERSION",
        "SYSTEM.json",
        "sources.yml",
        "CHANGELOG.md",
        "COMMANDS.md",
        "intake/README.md",
    ]
    paths = {name: required_file(bundle, name, diagnostics) for name in required}
    required_dir(bundle, "standards", diagnostics)
    required_dir(bundle, "templates", diagnostics)
    required_dir(bundle, "intake/reports", diagnostics)
    if not paths["SYSTEM.json"]:
        return None
    manifest_text = read_text(paths["SYSTEM.json"], diagnostics) or ""
    try:
        manifest = json.loads(manifest_text, object_pairs_hook=unique_json_object)
    except ValueError as exc:
        diagnostics.error("manifest-json", paths["SYSTEM.json"], str(exc))
        return None
    if not isinstance(manifest, dict):
        diagnostics.error("manifest-shape", paths["SYSTEM.json"], "manifest root must be an object")
        return None
    if not uses_schema_one(manifest):
        diagnostics.error("manifest-schema", paths["SYSTEM.json"], "only schema_version 1 is supported")

    domain = manifest.get("domain", {})
    if not isinstance(domain, dict):
        diagnostics.error("manifest-shape", paths["SYSTEM.json"], "domain must be an object")
        domain = {}
    domain_slug = domain.get("slug")
    if not isinstance(domain_slug, str) or not SLUG_RE.fullmatch(domain_slug):
        diagnostics.error("domain-slug", paths["SYSTEM.json"], "domain.slug is invalid")
    for key in ("display_name", "owner_label"):
        if not isinstance(domain.get(key), str) or not domain.get(key, "").strip():
            diagnostics.error("domain-metadata", paths["SYSTEM.json"], f"domain.{key} is required")

    status_text = (read_text(paths["STATUS"], diagnostics) or "").strip() if paths["STATUS"] else ""
    version_text = (read_text(paths["VERSION"], diagnostics) or "").strip() if paths["VERSION"] else ""
    status = manifest.get("status")
    version = manifest.get("version")
    version_string = version if isinstance(version, str) else ""
    standards_name = manifest.get("standards_name")
    if not isinstance(standards_name, str) or not standards_name.strip():
        diagnostics.error("standards-name", paths["SYSTEM.json"], "standards_name is required")
        standards_name = ""
    if not isinstance(status, str) or status not in ("draft", "active"):
        diagnostics.error("bundle-status", paths["SYSTEM.json"], "status must be draft or active")
    if status_text != status:
        diagnostics.error("status-mismatch", paths["STATUS"] or bundle, "STATUS and SYSTEM.json disagree")
    version_match = SEMVER_RE.fullmatch(version_string)
    if not version_match:
        diagnostics.error("bundle-version", paths["SYSTEM.json"], "version must be valid SemVer")
    if version_text != version:
        diagnostics.error("version-mismatch", paths["VERSION"] or bundle, "VERSION and SYSTEM.json disagree")
    prerelease = version_match.group(4) if version_match else None
    if status == "draft" and (not prerelease or "draft" not in prerelease.lower()):
        diagnostics.error("draft-version", paths["VERSION"] or bundle, "draft bundles require a draft prerelease")
    if status == "active" and prerelease:
        diagnostics.error("active-version", paths["VERSION"] or bundle, "active bundles require stable SemVer")
    if require_active and status != "active":
        diagnostics.error("active-required", paths["STATUS"] or bundle, "this operation requires an active bundle")

    manifest_bundle = manifest.get("bundle_path")
    manifest_bundle_path = normalized_manifest_path(
        manifest_bundle,
        diagnostics,
        paths["SYSTEM.json"],
        "bundle_path",
    )
    if manifest_bundle_path is not None and manifest_bundle_path != expected_bundle.resolve():
        diagnostics.error("bundle-path", paths["SYSTEM.json"], f"bundle_path must be {expected_bundle}")
    operator_data = manifest.get("operator_skill", {})
    if not isinstance(operator_data, dict):
        diagnostics.error("manifest-shape", paths["SYSTEM.json"], "operator_skill must be an object")
        operator_data = {}
    declared_operator = operator_data.get("path")
    declared_operator_path = normalized_manifest_path(
        declared_operator,
        diagnostics,
        paths["SYSTEM.json"],
        "operator_skill.path",
    )
    expected_operator = (
        expected_operator_override or operator_override or declared_operator_path or Path(".").resolve()
    )
    if declared_operator_path is not None and declared_operator_path != expected_operator.resolve():
        diagnostics.error("operator-path", paths["SYSTEM.json"], f"operator_skill.path must be {expected_operator}")
    validate_discovery_links(
        manifest,
        expected_operator,
        paths["SYSTEM.json"],
        defer_links,
        diagnostics,
    )

    sources_text = read_text(paths["sources.yml"], diagnostics) or "" if paths["sources.yml"] else ""
    source_top, sources, report_refs = parse_sources(
        sources_text,
        paths["sources.yml"] or bundle / "sources.yml",
        diagnostics,
    )
    if source_top.get("standards_version") != version_string:
        diagnostics.error("source-version", paths["sources.yml"] or bundle, "sources.yml standards_version disagrees")
    if source_top.get("bundle_status") != status:
        diagnostics.error("source-status", paths["sources.yml"] or bundle, "sources.yml bundle_status disagrees")
    try:
        dt.date.fromisoformat(source_top.get("last_updated", ""))
    except (TypeError, ValueError):
        diagnostics.error("source-date", paths["sources.yml"] or bundle, "sources.yml last_updated must be YYYY-MM-DD")
    source_by_id: dict[str, dict[str, Any]] = {}
    for source in sources:
        source_id = source.get("id")
        if not isinstance(source_id, str) or not SLUG_RE.fullmatch(source_id):
            diagnostics.error("source-id", paths["sources.yml"] or bundle, f"invalid source id: {source_id!r}")
            continue
        if source_id in source_by_id:
            diagnostics.error("source-id", paths["sources.yml"] or bundle, f"duplicate source id: {source_id}")
            continue
        source_by_id[source_id] = source

        string_fields = {
            "title",
            "kind",
            "owner",
            "checked_on",
            "freshness",
            "status",
            "review_report",
        }
        missing_or_invalid = sorted(
            key
            for key in string_fields
            if not isinstance(source.get(key), str) or not source.get(key, "").strip()
        )
        if missing_or_invalid:
            diagnostics.error(
                "source-metadata",
                paths["sources.yml"] or bundle,
                f"source {source_id} needs non-empty strings: {', '.join(missing_or_invalid)}",
            )
        topics = source.get("topics")
        if (
            not isinstance(topics, list)
            or not topics
            or any(not isinstance(value, str) or not value.strip() for value in topics)
        ):
            diagnostics.error("source-topics", paths["sources.yml"] or bundle, f"source {source_id} topics must be a non-empty string list")
        try:
            dt.date.fromisoformat(source.get("checked_on", ""))
        except (TypeError, ValueError):
            diagnostics.error("source-date", paths["sources.yml"] or bundle, f"source {source_id} checked_on must be YYYY-MM-DD")
        locators = ("url", "local_path", "citation", "decision_record")
        if not any(isinstance(source.get(key), str) and source.get(key, "").strip() for key in locators):
            diagnostics.error("source-locator", paths["sources.yml"] or bundle, f"source {source_id} needs a string locator")
        kind = source.get("kind") if isinstance(source.get("kind"), str) else ""
        is_explicit_decision = kind.lower() == "explicit-user-decision"
        if not is_explicit_decision and (
            not isinstance(source.get("license"), str) or not source.get("license", "").strip()
        ):
            diagnostics.error("source-license", paths["sources.yml"] or bundle, f"source {source_id} needs license metadata")
    for key, value in report_refs:
        validate_record_path(bundle, value, diagnostics, key)

    changelog = read_text(paths["CHANGELOG.md"], diagnostics) or "" if paths["CHANGELOG.md"] else ""
    release_headings = []
    for line in markdown_prose(changelog).splitlines():
        heading = markdown_heading(line)
        if heading and heading[0] == 2:
            token = heading[1].split()[0]
            if token.startswith("[") and token.endswith("]"):
                token = token[1:-1]
            if re.match(r"^[0-9]+\.", token):
                release_headings.append(token)
    if not release_headings or release_headings[0] != version_string:
        diagnostics.error("changelog-version", paths["CHANGELOG.md"] or bundle, "newest release heading must match VERSION")

    entries = standard_entries(manifest, diagnostics, paths["SYSTEM.json"])
    declared_files: set[str] = set()
    adopted_files: set[str] = set()
    draft_files: set[str] = set()
    seen_slugs: set[str] = set()
    entries_by_slug: dict[str, dict[str, Any]] = {}
    standard_text_by_slug: dict[str, str] = {}
    adopted_nonintegration = 0
    referenced_source_ids: set[str] = set()
    normative_source_ids: set[str] = set()
    for entry in entries:
        slug = entry.get("slug")
        filename = entry.get("file")
        entry_status = entry.get("status")
        display_name = entry.get("display_name")
        if not isinstance(display_name, str) or not display_name.strip():
            diagnostics.error("standard-display-name", paths["SYSTEM.json"], f"{slug!r} needs display_name")
        required = entry.get("required")
        if not isinstance(required, bool):
            diagnostics.error("standard-required", paths["SYSTEM.json"], f"{slug!r} required must be boolean")
        elif entry.get("kind") != "core" and required:
            diagnostics.error("standard-required", paths["SYSTEM.json"], f"only core may be required: {slug!r}")
        if entry.get("kind") == "core":
            if slug != f"core-{domain_slug}" or entry.get("required") is not True:
                diagnostics.error(
                    "core-contract",
                    paths["SYSTEM.json"],
                    "core must use core-<domain> and required=true",
                )
            if status == "active" and entry_status != "adopted":
                diagnostics.error(
                    "active-core",
                    paths["SYSTEM.json"],
                    "the required core standard must be adopted before activation",
                )
        if not isinstance(slug, str) or not SLUG_RE.fullmatch(slug):
            diagnostics.error("standard-slug", paths["SYSTEM.json"], f"invalid standard slug: {slug!r}")
        elif slug in seen_slugs:
            diagnostics.error("standard-slug", paths["SYSTEM.json"], f"duplicate standard slug: {slug}")
        else:
            seen_slugs.add(slug)
        if not isinstance(filename, str) or Path(filename).name != filename or not filename.endswith(".md"):
            diagnostics.error("standard-file", paths["SYSTEM.json"], f"unsafe standard filename: {filename!r}")
            continue
        if isinstance(slug, str) and slug in seen_slugs:
            entries_by_slug.setdefault(slug, entry)
        if filename in declared_files:
            diagnostics.error("standard-file", paths["SYSTEM.json"], f"duplicate standard filename: {filename}")
        declared_files.add(filename)
        if not isinstance(entry_status, str) or entry_status not in ("draft", "adopted"):
            diagnostics.error("standard-status", paths["SYSTEM.json"], f"{filename} status must be draft or adopted")
        elif entry_status == "adopted":
            adopted_files.add(filename)
        else:
            draft_files.add(filename)
        source_ids = entry.get("source_ids", [])
        if not isinstance(source_ids, list) or any(not isinstance(value, str) or not value for value in source_ids):
            diagnostics.error("standard-sources", paths["SYSTEM.json"], f"{filename} source_ids must be a string list")
            source_ids = []
        if len(set(source_ids)) != len(source_ids):
            diagnostics.error("standard-sources", paths["SYSTEM.json"], f"{filename} contains duplicate source_ids")
        referenced_source_ids.update(source_ids)
        applies_when = entry.get("applies_when", [])
        if not isinstance(applies_when, list) or any(
            not isinstance(value, str) or not value.strip() for value in applies_when
        ):
            diagnostics.error("standard-applicability", paths["SYSTEM.json"], f"{filename} applies_when must be a string list")
            applies_when = []
        if entry_status == "adopted" and entry.get("kind") != "core" and not applies_when:
            diagnostics.error("standard-applicability", paths["SYSTEM.json"], f"adopted optional {filename} needs applies_when")
        if entry_status == "adopted" and entry.get("kind") != "integration":
            adopted_nonintegration += 1
        if entry_status == "adopted" and not source_ids:
            diagnostics.error("adoption-traceability", paths["SYSTEM.json"], f"adopted {filename} has no source_ids")
        if entry_status == "adopted":
            normative_source_ids.update(source_ids)

        standard_path = bundle / "standards" / filename
        if not standard_path.is_file():
            diagnostics.error("missing-standard", standard_path, "manifest-declared standard is missing")
            continue
        standard_text = read_text(standard_path, diagnostics) or ""
        if isinstance(slug, str) and slug in entries_by_slug:
            standard_text_by_slug[slug] = standard_text
        headers = parse_standard_headers(standard_text, standard_path, diagnostics)
        expected_headers = {
            "Bundle version": f"{standards_name} v{version_string}",
            "Status": entry_status,
            "Applied": "canonical source",
            "Profile": slug,
            "Local modifications": "none",
        }
        for key, expected_value in expected_headers.items():
            if headers.get(key) != expected_value:
                diagnostics.error(
                    "standard-header",
                    standard_path,
                    f"{key} must be exactly {expected_value!r}",
                )
        changed_value = headers.get("File last changed in", "")
        changed_match = SEMVER_RE.fullmatch(changed_value)
        if not changed_match:
            diagnostics.error("standard-version", standard_path, "File last changed in must be SemVer")
        elif entry_status == "adopted" and changed_match.group(4):
            diagnostics.error("standard-version", standard_path, "adopted files need a stable File last changed in version")
        if entry_status == "draft":
            if DRAFT_BANNER not in markdown_visible_lines(standard_text):
                diagnostics.error("draft-banner", standard_path, "draft standard is missing the exact safety banner")
        else:
            forbidden = [DRAFT_BANNER, "[TODO", "TODO:", "TBD", "No normative", "Promotion Gate"]
            for marker in forbidden:
                if marker.lower() in standard_text.lower():
                    diagnostics.error("adopted-placeholder", standard_path, f"adopted standard retains marker: {marker}")
            headings = populated_headings(standard_text)
            required_sections = {
                "scope": ("scope",),
                "enforceable guidance": ("standard", "standards", "guidance", "requirement", "requirements", "rule", "rules"),
                "verification": ("verification", "quality gates", "checks"),
                "exceptions or boundaries": ("exception", "exceptions", "deviation", "deviations", "boundary", "boundaries"),
            }
            if entry.get("kind") == "core":
                required_sections.update(
                    {
                        "precedence": ("precedence",),
                        "decision boundaries": ("decision", "decisions", "defaults"),
                        "exceptions or boundaries": ("exception", "exceptions", "deviation", "deviations"),
                    }
                )
            for label in missing_required_sections(headings, required_sections):
                diagnostics.error(
                    "adopted-standard-shape",
                    standard_path,
                    f"adopted standard needs a distinct populated section for {label}",
                )

    for source_id in sorted(referenced_source_ids):
        source = source_by_id.get(source_id)
        if not source:
            diagnostics.error("unknown-source", paths["sources.yml"] or bundle, f"standard references unknown source id: {source_id}")
    for source_id in sorted(normative_source_ids):
        source = source_by_id.get(source_id)
        if not source:
            continue
        source_status = source.get("status") if isinstance(source.get("status"), str) else ""
        if source_status.lower() not in APPROVED_SOURCE_STATUSES:
            diagnostics.error("source-adoption", paths["sources.yml"] or bundle, f"source {source_id} is not approved for normative use")
        kind = source.get("kind") if isinstance(source.get("kind"), str) else ""
        if kind.lower() == "explicit-user-decision":
            if not isinstance(source.get("decision_record"), str) or not source.get("decision_record", "").strip():
                diagnostics.error("source-decision-record", paths["sources.yml"] or bundle, f"decision source {source_id} needs decision_record")
        elif not isinstance(source.get("adoption_record"), str) or not source.get("adoption_record", "").strip():
            diagnostics.error("source-adoption-record", paths["sources.yml"] or bundle, f"source {source_id} needs an adoption_record")

    validate_conformance(
        bundle,
        paths["SYSTEM.json"],
        manifest,
        version_string,
        status,
        entries_by_slug,
        source_by_id,
        standard_text_by_slug,
        diagnostics,
    )

    standards_dir = bundle / "standards"
    if standards_dir.is_dir():
        actual_files: set[str] = set()
        for path in standards_dir.iterdir():
            if path.is_symlink() or not path.is_file() or path.suffix != ".md":
                diagnostics.error(
                    "standards-inventory",
                    path,
                    "standards/ must contain only flat, declared, regular Markdown files",
                )
                continue
            actual_files.add(path.name)
        for extra in sorted(actual_files - declared_files):
            diagnostics.error("undeclared-standard", standards_dir / extra, "standard is not declared in SYSTEM.json")

    def check_snapshot_inventory(path: Path, text: str) -> None:
        for filename in sorted(snapshot_references(text) - declared_files):
            diagnostics.error("undeclared-snapshot", path, f"unknown snapshot docs/standards/{filename}")
        for filename in draft_files:
            if references_snapshot(text, filename):
                diagnostics.error("draft-template-reference", path, f"active file references draft {filename}")

    agents_template = bundle / "templates" / f"AGENTS.{domain_slug}.md"
    if not agents_template.is_file():
        diagnostics.error("missing-template", agents_template, "domain AGENTS template is required")
    template_paths = [agents_template]
    spec_entry = next((entry for entry in entries if entry.get("kind") == "integration"), None)
    spec_enabled = spec_entry is not None
    spec_status = spec_entry.get("status") if spec_entry else None
    spec_template_paths: list[Path] = []
    if spec_enabled:
        spec_template_paths = [
            bundle / "templates" / f"constitution-{domain_slug}.md",
            bundle / "templates" / "speckit-plan-override.md",
            bundle / "templates" / "speckit-tasks-override.md",
        ]
        template_paths.extend(spec_template_paths)
    for template in template_paths:
        if not template.is_file():
            diagnostics.error("missing-template", template, "declared integration template is missing")
            continue
        template_text = read_text(template, diagnostics) or ""
        template_is_draft = status == "draft" or (
            template in spec_template_paths and spec_status == "draft"
        )
        if template_is_draft and DRAFT_BANNER not in markdown_visible_lines(template_text):
            diagnostics.error("draft-banner", template, "draft template is missing the exact safety banner")
        if not template_is_draft:
            check_snapshot_inventory(template, template_text)
            for marker in (DRAFT_BANNER, "[TODO", "TODO:", "TBD", "After activation", "Do not use this project template"):
                if marker.lower() in template_text.lower():
                    diagnostics.error("active-placeholder", template, f"active template retains marker: {marker}")

    if agents_template.is_file():
        agents_text = read_text(agents_template, diagnostics) or ""
        required_agent_refs = declared_files if status == "draft" else adopted_files
        for filename in required_agent_refs:
            if not references_snapshot(agents_text, filename):
                diagnostics.error("template-reference", agents_template, f"missing docs/standards/{filename}")
    if spec_enabled:
        constitution = bundle / "templates" / f"constitution-{domain_slug}.md"
        if constitution.is_file():
            constitution_text = read_text(constitution, diagnostics) or ""
            if status == "draft":
                required_constitution_refs = declared_files
            elif spec_status == "adopted":
                required_constitution_refs = adopted_files
            else:
                required_constitution_refs = set()
            for filename in required_constitution_refs:
                if not references_snapshot(constitution_text, filename):
                    diagnostics.error("template-reference", constitution, f"missing docs/standards/{filename}")
        for filename in ("speckit-plan-override.md", "speckit-tasks-override.md"):
            path = bundle / "templates" / filename
            if path.is_file():
                text = read_text(path, diagnostics) or ""
                if "PASS/FAIL/N/A" not in markdown_prose(text):
                    diagnostics.error("speckit-gate", path, "Spec Kit template needs PASS/FAIL/N/A gates")

    commands = read_text(paths["COMMANDS.md"], diagnostics) or "" if paths["COMMANDS.md"] else ""
    if str(expected_bundle) not in commands:
        diagnostics.error("commands-path", paths["COMMANDS.md"] or bundle, "COMMANDS.md is missing the canonical path")
    if status == "draft" and DRAFT_BANNER not in markdown_visible_lines(commands):
        diagnostics.error("draft-banner", paths["COMMANDS.md"] or bundle, "draft command guide needs the safety banner")
    if status == "active":
        for marker in (
            DRAFT_BANNER,
            "Bootstrap The Baseline",
            "Activate After Approval",
            "Do not run while `STATUS` is `draft`",
        ):
            if marker.lower() in commands.lower():
                diagnostics.error("active-placeholder", paths["COMMANDS.md"] or bundle, f"active command guide retains marker: {marker}")
        for filename in adopted_files:
            if not references_snapshot(commands, filename):
                diagnostics.error("commands-reference", paths["COMMANDS.md"] or bundle, f"active command guide is missing adopted {filename}")
        check_snapshot_inventory(paths["COMMANDS.md"] or bundle, commands)

    baseline = manifest.get("baseline_decision_record")
    if status == "active":
        if adopted_nonintegration == 0:
            diagnostics.error("active-profile", paths["SYSTEM.json"], "active system needs an adopted non-integration standard")
        if not isinstance(baseline, str) or not baseline:
            diagnostics.error("baseline-record", paths["SYSTEM.json"], "active system needs baseline_decision_record")
        else:
            baseline_path = validate_record_path(
                bundle,
                baseline,
                diagnostics,
                "baseline_decision_record",
            )
            if baseline_path is not None:
                baseline_text = read_text(baseline_path, diagnostics) or ""
                headings = populated_headings(baseline_text)
                required_concepts = {
                    "scope": ("scope",),
                    "evidence": ("evidence",),
                    "accepted": ("accepted",),
                    "adapted": ("adapted",),
                    "avoided": ("avoided", "rejected"),
                    "deferred": ("deferred", "contextual"),
                    "files changed": ("files", "changes"),
                    "validation": ("validation", "tests"),
                    "unresolved risks": ("unresolved", "risks"),
                    "version rationale": ("version", "versioning", "semver"),
                }
                verification_data = manifest.get("verification")
                if (
                    isinstance(verification_data, dict)
                    and "conformance" in verification_data
                ):
                    required_concepts["profile and portability boundaries"] = (
                        "profile", "profiles", "portability",
                    )
                    required_concepts["architecture decisions"] = (
                        "package", "packages", "toolchain", "architecture",
                    )
                    required_concepts["integration consistency"] = (
                        "integration consistency",
                    )
                for label in missing_required_sections(headings, required_concepts):
                    diagnostics.error(
                        "baseline-record-shape",
                        baseline_path,
                        f"baseline record needs a section for {label}",
                    )
        if not nonempty_string_list(manifest.get("decision_areas")):
            diagnostics.error(
                "decision-areas", paths["SYSTEM.json"],
                "active system needs a non-empty list of decision_areas strings",
            )
        signals = manifest.get("repository_signals", [])
        if (
            not isinstance(signals, list)
            or not signals
            or any(not isinstance(value, str) or not value.strip() for value in signals)
        ):
            diagnostics.error("repository-signals", paths["SYSTEM.json"], "active system needs non-empty string repository_signals")
        verification = manifest.get("verification", {})
        commands_list = verification.get("commands") if isinstance(verification, dict) else None
        tests_list = verification.get("forward_tests") if isinstance(verification, dict) else None
        if (
            not isinstance(commands_list, list)
            or not commands_list
            or any(not isinstance(value, str) or not value.strip() for value in commands_list)
            or not isinstance(tests_list, list)
            or not tests_list
            or any(not isinstance(value, str) or not value.strip() for value in tests_list)
        ):
            diagnostics.error("verification-plan", paths["SYSTEM.json"], "active system needs commands and forward_tests")

    if operator_override is not None:
        actual_operator = operator_override
    elif declared_operator_path is not None:
        actual_operator = declared_operator_path
    else:
        return manifest
    validate_operator(
        actual_operator,
        manifest,
        expected_bundle,
        expected_operator,
        diagnostics,
        skill_creator_root,
    )
    return manifest


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Validate an engineering-standards system.")
    p.add_argument("bundle_dir")
    p.add_argument("--operator")
    p.add_argument("--expected-bundle-path")
    p.add_argument("--expected-operator-path")
    p.add_argument("--skill-creator-root")
    p.add_argument("--require-active", action="store_true")
    p.add_argument(
        "--defer-links",
        action="store_true",
        help="validate declared discovery-link plans before transactional commit",
    )
    p.add_argument("--strict", action="store_true")
    p.add_argument("--json", action="store_true", dest="json_output")
    return p


def main() -> int:
    args = parser().parse_args()
    bundle = Path(args.bundle_dir).expanduser().resolve()
    expected_bundle = Path(args.expected_bundle_path).expanduser().resolve() if args.expected_bundle_path else bundle
    operator = Path(args.operator).expanduser().resolve() if args.operator else None
    expected_operator = (
        Path(args.expected_operator_path).expanduser().resolve()
        if args.expected_operator_path
        else None
    )
    diagnostics = Diagnostics()
    manifest = validate_bundle(
        bundle,
        operator,
        expected_bundle,
        expected_operator,
        args.require_active,
        args.defer_links,
        diagnostics,
        locate_skill_creator(args.skill_creator_root),
    )
    failed = diagnostics.error_count(args.strict) > 0
    result = {
        "valid": not failed,
        "bundle": str(bundle),
        "status": manifest.get("status") if manifest else None,
        "version": manifest.get("version") if manifest else None,
        "strict": args.strict,
        "diagnostics": diagnostics.items,
    }
    if args.json_output:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        for item in diagnostics.items:
            effective = "ERROR" if args.strict and item["level"] == "warning" else item["level"].upper()
            print(f"{effective} [{item['code']}] {item['path']}: {item['message']}")
        label = "PASS" if not failed else "FAIL"
        status = result["status"] or "unknown"
        version = result["version"] or "unknown"
        print(f"{label}: {bundle} ({status}, {version})")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
