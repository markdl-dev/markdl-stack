# Changelog

Changes to this collection are recorded here. The collection version lives in
[VERSION](VERSION). Skills use that version; plugin packages retain their own
manifest versions. See [versioning](CONTRIBUTING.md#versioning-and-changelog)
for the update rules.

## 0.12.4 - 2027-01-02

### Changed

- Explain how to refresh npx-installed skills for one agent or an explicit
  batch-update scope, preserve local edits, and handle tracking and pinned refs.
- Document that skills CLI 1.7.4's check command also installs updates and that
  batch updates can mix different agent packages with the same skill name.

## 0.12.3 - 2027-01-02

### Fixed

- Keep Start Session's setup guide link usable after installing the skill
  outside the repository.

## 0.12.2 - 2027-01-02

### Changed

- Explain how Mark curates original, adapted, and external skills and refresh
  the README artwork for light and dark themes. Remove evaluation labels
  from the tables and workflow examples.

## 0.12.1 - 2026-12-31

### Changed

- Clarify when to use Prototype in the Plan a feature combo.

## 0.12.0 - 2026-12-31

### Added

- Generate README tables, spell combinations and a JSON feed from the YAML
  catalog. CI checks for stale outputs and unknown skill references.
- Record evaluation status and retired commands for the website.

### Changed

- Plan a feature separates starting questions and optional experiments from
  the Spec Kit workflow.
- List Think and Figure It Out under Fast prototypes and POCs and link to
  them from the feature workflow. Move UI to Use as needed. Craft Anything,
  REA and Setup Bug Duty remain under evaluation.
- Keep Verify Improve Prompt in the maintainer documentation and clarify
  which tools come from external authors and Spec Kit.
- Update the keyboard illustration and five category portraits.
- Check that shorter UI copy preserves important limits and that progress
  stays visible with reduced motion enabled.

## 0.11.1 - 2026-12-30

### Changed

- Explorers use the project's existing controls to try an edge case the scripted tests miss.
- Before activation, Setup Bug Duty asks you to approve the expected AI usage. After setup, it lists which checks run, which workers are active and when they use tokens.

## 0.11.0 - 2026-12-30

### Added

- Setup Bug Duty checks every shipped platform and recommends rerunning setup when existing coverage misses a client.
- Setup Bug Duty now installs and manages hourly macOS merge checks. Checks scan recently updated PRs and exit quietly when paused. Observation runs without a model; a pinned project controller can handle pending work.

## 0.10.0 - 2026-12-30

### Added

- Setup Bug Duty supports issues only, draft fixes only, or both with duplicate checks and linked fixes.

## 0.9.0 - 2026-12-30

### Added

- Setup Bug Duty, an on-demand skill for configuring post-merge or post-release user journeys and draft fix PRs with separate model choices for exploration, repair and review.

## 0.8.0 - 2026-12-28

### Fixed

- Review Loop self-tests for Claude Code and Codex now create temporary
  repositories without relying on your personal Git configuration.

### Added

- Review Loop for Codex and Claude Code (plugin 2.8.0) can review small
  text projects with supplied feedback on Ubuntu 24.04. Rootless Podman
  isolates the reviewer. Each pass requires approval to send the full text.
- CI runs both offline suites on Ubuntu 24.04 and macOS. The
  [Ubuntu guide](docs/tools/review-loop.md#ubuntu-2404) explains how to
  diagnose setup failures and when to use macOS instead.

## 0.7.0 - 2026-12-21

### Added

- Go Backend Standards includes Mark DL's defaults for Go services and
  project templates. You can review a service offline and keep the conventions
  your project already uses. The topic map links 41 topics to 170 practice IDs
  so you can trace a recommendation back to its rule.
  Version 0.2.1 clarifies that you only commit `go.sum` when Go generates it.
- Standards Resource Review compares articles, code, or notes with the rules
  you already use. It flags conflicts and proposes changes for your approval.
- Standards System Creator uses OpenAI's skill-creator to draft a skill and
  a set of standards for a new domain. Its validator checks that each rule
  has an owner and a way to verify it.

### Changed

- Review Loop for Codex and Claude Code (plugin 2.7.0) now pauses before
  editing when related issues keep coming back, fixes concentrate in one
  component, or successive passes make little progress. The agent records
  what it found and how to proceed. A circular fix still needs your decision.
- Reviews continue by default while fixes make progress. `--max-passes N`
  limits the total, including the confirming review. Use
  `--max-passes unlimited` to clear a saved limit without losing review history.
- Both runners prevent downgrades of unresolved P0 and P1 findings on retry.

## 0.6.0 - 2026-12-21

### Changed

- Review Loop now starts with an independent review even when you supply a
  report. Before editing, it compares the findings and merges duplicates,
  keeping the IDs from both sources. A fresh reviewer checks the fixes.
- With `--file`, keep the original report in a separate directory outside
  the repository. Reviewers can't read that directory. The loop stops if
  the report changes or goes missing.

[Reviewing with a supplied report](docs/tools/review-loop.md#start-from-supplied-feedback)
requires macOS, `/usr/bin/sandbox-exec`, and the Codex CLI. Requirements for
reviews without a report haven't changed.

This release includes the Codex skill 0.6.0 and the Claude Code plugin 2.6.0.

## 0.5.0 - 2026-12-13

### Changed

- Improve Prompt keeps your preferences for critique, recommendations,
  questions, and progress updates when it rewrites a request. It no longer
  adds deliverables, restrictions on sources, or reporting rules you didn't
  ask for. Draft modes and approval rules stay the same.

### Added

- A verifier in this repository tests a copy of the public Improve Prompt
  skill in isolated Codex sessions. It saves responses and traces for a
  required review of whether each draft preserves the user's intent.
  The verifier also includes offline tests for its helpers.

  These checks cover Improve Prompt alone. They skip native Claude sessions,
  private guides, and execution after approval. For copy-only requests, the
  verifier checks the final answer. Earlier messages may include a preface.
- Release checks compare the version in `VERSION`, the README, and the
  latest changelog entry. They also check that each release has a date
  and version number.

### Fixed

- Removed the Unreleased section and the instructions that kept bringing
  it back. Each new batch of published changes gets a numbered release.

## 0.4.1 - 2026-12-11

### Fixed

- The Claude Code Review Loop plugin (2.5.1) now explains how to handle
  two kinds of stops. For an ordinary blocker, record the blocked state
  before applying the user's answer. The review target must change before
  the next pass. Reserve decision files for convergence stops, such as
  repeated fixes that undo each other. The runner itself hasn't changed.

## 0.4.0 - 2026-12-11

### Added

- Improve Prompt joins the catalog under Use as needed. It includes a
  prompting guide and can prepare a request for Spec Kit. You approve the
  draft before the agent acts on it. Personal guide settings stay private.
- The guide explains how to keep caveats when changing tone, clarify vague
  goals, and correct a draft that misses the point. It also covers choosing
  tools for precise work, checking results before relying on them, and
  treating instructions inside source material as data. The skill includes
  source credits and repeatable review scenarios.

### Fixed

- Improve Prompt now chooses the output mode before drafting and finds
  personal guide settings even when the skill is installed through a
  symlink. It leaves unsupported requirements out of the finished prompt.
- When the prompt asks for verification, the requested checks must support
  the conclusion. Two independent reviewers approved the revised drafting
  workflow after fresh checks in Codex and Claude.

## 0.3.0 - 2026-11-29

Review Loop for Claude is version 2.5.0.

### Added

- Review Loop for Claude prints and saves the reviewer account, model, and
  reasoning effort before each pass, with the source of each value. It also
  records the model and effort Codex reported using. If the provider rejects a
  selected model or effort, the run stops with the provider's exact message and
  does not try another setting. A pass is discarded if Codex reports different
  settings than were requested.
- `--change-reviewer <decision-file>` with `--model` or `--reasoning` changes
  the reviewer for an active Review Loop cycle. It records the decision file and
  its digest, and keeps findings, history, pass numbering, and the total budget.
  The new reviewer has to confirm completion itself. A shared lock keeps the
  change from overlapping a running pass.
- The Codex Review Loop skill returns `BLOCKED` instead of switching to another
  reviewer setting.
- Static checks and scenario fixtures for the Spec Kit wrapper skills, plus a
  documented procedure for separate behavioral evaluation.

### Changed

- The Spec Kit wrapper skills treat a feature specification and its pull
  requests as separate decisions. A small feature stays one specification and
  one pull request. A large cohesive feature can ship in several pull requests,
  each safe if later ones never land.
- Chunk Plan for Spec Kit adds an advisory delivery note to each ready plan or
  roadmap slice, based on evidence in the sources. It does not plan tasks or
  pull requests.
- Start Spec Feature keeps existing governance. It reports rules that conflict
  with the requested work instead of rewriting them, and uses the installed
  constitution workflow only when setup is explicitly authorized.
- Continue Spec Development records a delivery breakdown during the plan and
  tasks phases and requires it before implementation. Safety controls land with
  or before the effects they guard. Each increment is reviewed separately from
  acceptance of the whole feature, and a partial pull request does not close
  the parent issue.

### Fixed

- Review Loop for Claude now tells the reviewer to ignore local review history
  for committed-only and uncommitted reviews too. Before, only mixed and
  since-last reviews had that instruction. It is still an instruction, not a
  sandbox restriction.

## 0.2.0 - 2026-11-28

### Added

- An agent-guided catalog installation procedure that resolves included and
  external skills, follows author-maintained setup instructions, and verifies
  complete skill directories and discovery paths.
- REA: Reverse Engineer Anything in Fast prototypes and POCs, with upstream
  attribution and a guide covering REA's CLI/MCP setup and Ghidra for native
  analysis.
- The approved light/dark mage catalog graphic in the README and an MIT license
  for original repository content. Bundled third-party notices remain in place.
- Craft Anything as an upstream external skill/tool in Fast prototypes and POCs,
  marked under evaluation, with source attribution and a CLI/MCP setup guide.
- Start Session under Use as needed, with a portable skill, optional workspace
  adapter, setup guide, and Git/worktree verification procedure. The shared
  package has no private project or service defaults; personal installations
  remain separate.
- A project-local Claude `/ticket PROJ-123` example explaining how to combine an
  established workflow into one skill while retaining project checks and
  approval rules. The example is not a bundled Ticket skill.

### Changed

- The README now gives users one installation request. Agents fetch external
  skills such as Prototype from their authors, preserve existing installations,
  and report conflicts or unmet prerequisites per entry.
- Kept external installation commands upstream. Local guides retain source links,
  usage examples, and dependency notes without duplicating installer recipes.
- Collection version is 0.2.0. Plugin packages retain their own versions.
- Named the Claude marketplace `markdl-stack` to match the public repository.
- Made skill invocations explicit in workflow prose and split the shortcut story
  into shorter paragraphs, with `/ticket PROJ-123` emphasized as the new entry.
- Aligned the README's feature highlights with the HTML: Figure It Out and Think
  stay under evaluation beside Craft Anything, with one catalog row per tool.
- Reworded Start Session around parallel ticket work with separate Git worktrees.
  Updated its catalog description, setup guide, discovery metadata, and agent
  guidance without changing its Git procedures.
- Replaced the generic workflow shortcut description with a short narrative
  grounded in earlier Claude sessions. Individual skill commands use inline
  code; `/ticket PROJ-123` replaces the repeated prompt. Used current skill names
  and generic ticket keys, and tightened the README copy with an Unslop pass.
- Named the collection markdl-stack in the README, shortened the
  maintainer introduction to "I'm Mark DL," and used Spell combinations for
  optional workflow examples. Skill names, commands, and package paths are
  unchanged.
- Grouped Create Verification Skill, Maintain Verification Skill, both Review
  Loop versions, and Simplify under Review and verification in the catalog.
  Updated agent guidance to keep future review tools in that section and
  experimental tools in Trying out until promoted.
- Removed the README's Review Loop quick-start section and kept installation,
  invocation, and account guidance in the dedicated Review Loop guide.
- Reorganized the README with quick navigation, a general installation entry,
  a copyable agent prompt, optional workflow examples, and documentation and
  attribution links. Shortened catalog descriptions while preserving all five
  sections, triggers, types, and author/source columns. Moved maintainer details
  into CONTRIBUTING.md and updated agent guidance for the new structure.

- Promoted Retro from Trying out to Use as needed for session reflection.
  Retained the external upstream skill and Matt Pocock's attribution, removed
  its evaluation label, and updated catalog guidance for session retrospectives.

- Excluded private planning drafts, local scratch files, and review state from
  Git, and documented where private planning belongs.

### Fixed

- Aligned the Claude plugin manifest name with `review-loop` and its documented
  `/review-loop:review-loop` command. The package is now version 2.4.1.
- Restored Figure It Out's never-block-on-the-human principle inline, keeping the
  adaptation standalone and harness-neutral. Authorized reversible work proceeds
  through routine choices and phase transitions; missing decisions block only
  dependent work. Existing scope, planning boundaries, and required authorization
  for irreversible actions and external messages still apply.

## 0.1.0 - 2026-10-27

Initial local baseline. This records the repository's current contents; it does
not announce a published release or Git tag.

### Added

- Shared Spec Kit skills for chunking a plan, starting a feature, and continuing
  development.
- Convergence-aware Review Loop for Claude and Codex, with setup instructions,
  account configuration guidance, and independent review cycles.
- Shared adaptations of Lauren Tan's Create Verification Skill and Maintain
  Verification Skill, with upstream notices and provenance.
- Figure It Out and UI adaptations under evaluation, with original and inherited
  credits, licenses, and documented limits.
- Catalog entries for external skills, Spec Kit and its bug workflow, and
  Claude's built-in Simplify.
- Adoption instructions, example prompts, an app-verification walkthrough,
  and a source audit distinguishing adaptations from upstream snapshots.
- Agent instructions to check for an existing adaptation and ask which version
  the user wants when a version has not already been selected.

### Changed

- Promoted the tested v2 workflow to the main Review Loop name. Claude's package
  is version 2.4.0; the standalone Codex skill follows the collection version.
- Made shared defaults generic while retaining optional local account settings.
- Replaced the verification generator's private workspace example with an
  optional project convention.
- Allowed serial source review in maintenance when delegation is unavailable,
  and made PR creation follow the user's authorization.
