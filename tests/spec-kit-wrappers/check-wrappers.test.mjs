// Static checks for the Spec Kit wrapper skills.
//
// These tests read instruction text. They confirm structure, packaging, and
// that each scenario fixture is backed by the relevant instructions. They do
// not prove how an agent behaves; see docs/tools/spec-kit.md for the separate
// fresh-context behavioral procedure.
//
// Run from the repository root: node --test tests/spec-kit-wrappers/check-wrappers.test.mjs

import assert from "node:assert/strict";
import { cpSync, existsSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { dirname, join, relative, resolve, sep } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const repoRoot = resolve(here, "..", "..");
const scenarioDir = join(here, "scenarios");
const guidePath = join(repoRoot, "docs", "tools", "spec-kit.md");

const SKILLS = ["chunk-plan-for-spec-kit", "start-spec-feat", "continue-spec-development"];

const REQUIRED_SCENARIOS = [
  "small-cohesive-feature",
  "broad-cohesive-feature",
  "unrelated-outcomes",
  "existing-hard-rule",
  "specification-only-request",
  "destructive-safety-contract",
  "partial-delivery",
];

const skillDir = (name) => join(repoRoot, "skills", name);
const normalize = (text) => text.replace(/\s+/g, " ");
const skillText = (name) => normalize(readFileSync(join(skillDir(name), "SKILL.md"), "utf8"));

function listFiles(dir) {
  return readdirSync(dir).flatMap((entry) => {
    const path = join(dir, entry);
    return statSync(path).isDirectory() ? listFiles(path) : [path];
  });
}

function parseFrontmatter(markdown) {
  const match = markdown.match(/^---\n([\s\S]*?)\n---\n/);
  if (!match) return null;
  const fields = {};
  for (const line of match[1].split("\n")) {
    const field = line.match(/^([a-z_-]+):\s*(.*)$/);
    if (field) fields[field[1]] = field[2].trim();
  }
  return fields;
}

// Relative Markdown link targets, without anchors. External URLs and
// same-file anchors are skipped. Fenced code blocks are ignored.
function localLinks(markdown) {
  const prose = markdown.replace(/```[\s\S]*?```/g, "");
  const targets = [];
  for (const match of prose.matchAll(/\]\(([^)\s]+)(?:\s+"[^"]*")?\)/g)) {
    const target = match[1];
    if (/^[a-z][a-z0-9+.-]*:/i.test(target) || target.startsWith("#")) continue;
    targets.push(decodeURIComponent(target.split("#")[0]));
  }
  return targets;
}

function loadScenarios() {
  return readdirSync(scenarioDir)
    .filter((file) => file.endsWith(".json"))
    .sort()
    .map((file) => ({ file, ...JSON.parse(readFileSync(join(scenarioDir, file), "utf8")) }));
}

for (const name of SKILLS) {
  test(`${name}: frontmatter names the skill and describes its trigger`, () => {
    const fields = parseFrontmatter(readFileSync(join(skillDir(name), "SKILL.md"), "utf8"));
    assert.ok(fields, "SKILL.md must start with a YAML frontmatter block");
    assert.equal(fields.name, name, "frontmatter name must match the directory name");
    assert.ok(fields.description, "frontmatter description is required");
    assert.ok(fields.description.length <= 1024, "description must stay within 1024 characters");
    assert.match(fields.description, /\bUse when\b/, "description must state when to use the skill");
  });

  test(`${name}: installs alone with every local link inside its own directory`, () => {
    const scratch = mkdtempSync(join(tmpdir(), "spec-kit-wrapper-"));
    try {
      const installed = join(scratch, name);
      cpSync(skillDir(name), installed, { recursive: true });
      for (const file of listFiles(installed).filter((path) => path.endsWith(".md"))) {
        for (const target of localLinks(readFileSync(file, "utf8"))) {
          const resolved = resolve(dirname(file), target);
          const label = `${relative(installed, file)} -> ${target}`;
          assert.ok(
            resolved === installed || resolved.startsWith(installed + sep),
            `link leaves the skill directory: ${label}`,
          );
          assert.ok(existsSync(resolved), `link target is missing: ${label}`);
        }
      }
      for (const file of listFiles(installed)) {
        const text = readFileSync(file, "utf8");
        for (const other of SKILLS.filter((skill) => skill !== name)) {
          assert.doesNotMatch(
            text,
            new RegExp(`(?:\\.\\./|skills/)${other}/`),
            `${relative(installed, file)} depends on files from ${other}`,
          );
        }
      }
    } finally {
      rmSync(scratch, { recursive: true, force: true });
    }
  });

  test(`${name}: no packaged file contains private paths, email addresses, or size quotas`, () => {
    for (const file of listFiles(skillDir(name))) {
      const label = relative(skillDir(name), file);
      const text = readFileSync(file, "utf8");
      assert.doesNotMatch(text, /(?:\/Users\/|\/home\/)[A-Za-z0-9._-]+/, `absolute home path found in ${label}`);
      assert.doesNotMatch(text, /[\w.+-]+@[\w-]+\.[\w.-]+/, `email address found in ${label}`);
      assert.doesNotMatch(text, /\b\d+\s*(?:lines?|LOC)\b/i, `line-count quota found in ${label}`);
      assert.doesNotMatch(text, /\bCloses #\d+/i, `concrete closing directive found in ${label}`);
    }
  });
}

test("existing wrapper behavior is preserved", () => {
  const preserved = {
    "chunk-plan-for-spec-kit": [
      "report that it is Spec Kit-ready and preserve it intact",
      "Do not initialize Spec Kit, invoke the specify workflow, create feature directories, or implement code",
      "Create a coverage matrix mapping every atomic source item",
      "Roadmap identifiers are stable backlog identities",
    ],
    "start-spec-feat": [
      "Do not continue into planning or implementation unless the user asks",
      "Initialize or repair project infrastructure only when the user requested setup or approved the change",
      "Let the installed Spec Kit workflow select the feature directory",
    ],
    "continue-spec-development": [
      "`SPECIFY_FEATURE_DIRECTORY` takes precedence over `.specify/feature.json`",
      "Treat a status-only request as read-only",
      "Do not create a commit, push, or pull request unless the user asks",
      "Mark a task `[x]` only after its implementation and required verification succeed",
    ],
  };
  for (const [name, phrases] of Object.entries(preserved)) {
    const text = skillText(name);
    for (const phrase of phrases) assert.ok(text.includes(phrase), `${name} lost: ${phrase}`);
  }
});

test("scenario fixtures cover every required case with a valid shape", () => {
  const scenarios = loadScenarios();
  const ids = scenarios.map((scenario) => scenario.id);
  assert.equal(new Set(ids).size, ids.length, "scenario IDs must be unique");
  assert.deepEqual([...ids].sort(), [...REQUIRED_SCENARIOS].sort());
  for (const scenario of scenarios) {
    for (const field of ["title", "situation"]) {
      assert.equal(typeof scenario[field], "string", `${scenario.file}: ${field}`);
      assert.ok(scenario[field].length > 0, `${scenario.file}: ${field} is empty`);
    }
    for (const field of ["skills", "expected", "forbidden", "anchors"]) {
      assert.ok(Array.isArray(scenario[field]) && scenario[field].length > 0, `${scenario.file}: ${field}`);
    }
    for (const skill of scenario.skills) {
      assert.ok(SKILLS.includes(skill), `${scenario.file}: unknown skill ${skill}`);
      assert.ok(
        scenario.anchors.some((anchor) => anchor.skill === skill),
        `${scenario.file}: no anchor for ${skill}`,
      );
    }
  }
});

for (const scenario of loadScenarios()) {
  test(`scenario ${scenario.id}: instruction anchors are present`, () => {
    for (const anchor of scenario.anchors) {
      assert.ok(scenario.skills.includes(anchor.skill), `${scenario.file}: anchor skill not listed`);
      const pattern = new RegExp(anchor.pattern, "i");
      assert.match(skillText(anchor.skill), pattern, `${anchor.skill} lacks: ${anchor.pattern}`);
    }
  });
}

test("Spec Kit guide links resolve inside the repository", () => {
  const markdown = readFileSync(guidePath, "utf8");
  for (const target of localLinks(markdown)) {
    const resolved = resolve(dirname(guidePath), target);
    assert.ok(resolved.startsWith(repoRoot + sep), `guide link leaves the repository: ${target}`);
    assert.ok(existsSync(resolved), `guide link target is missing: ${target}`);
  }
});
