# Changelog

Changes to this collection are recorded here. The collection version lives in
[VERSION](VERSION). Skills use that version; plugin packages retain their own
manifest versions. See [versioning](CONTRIBUTING.md#versioning-and-changelog)
for the update rules.

## 0.6.0 - 2026-12-21

Review Loop for Claude is version 2.6.0.

### Changed

- On macOS with `/usr/bin/sandbox-exec`, Review Loop for Claude and Codex
  accepts `--file` for an existing report. Save pasted feedback in a separate
  directory outside the repository first.
- Before making edits, the implementer gets a fresh review, compares it with
  the supplied report, and combines duplicate findings while keeping their
  source IDs. A fresh reviewer checks the fixes.
- The runners check the original file's identity and contents on each pass.
  They keep file metadata rather than a copy of the report. Reviewers cannot
  read the feedback directory or `.review-loop-v2/` through the sandbox.
- Ordinary reviews and Claude's standalone Resolve Review still work without
  supplied-feedback mode.

### Added

- Runner tests for input changes, reviewer isolation, and confirmation passes.

## 0.5.0 - 2026-12-13

### Changed

- Improve Prompt clarifies wording without adding deliverables, source restrictions,
  or reporting rules. It also preserves stated preferences for critique,
  recommendations, questions, and progress updates. Draft modes and execution
  approval rules are unchanged.

### Added

- Project-local Improve Prompt verifier with isolated Codex drives, retained
  responses and traces, offline helper tests, and required semantic review. It
  covers public Improve Prompt snapshots, not native Claude, hidden guides,
  approval continuation, the whole stack, or full-conversation copy-only behavior.
- Release-metadata checks for version consistency and dated, numbered changelog
  sections.

### Fixed

- Removed the Unreleased section and the contributor and agent instructions that
  recreated it. Published changes now require a new numbered collection release.

## 0.4.1 - 2026-12-11

Review Loop for Claude is version 2.5.1.

### Fixed

- Separate ordinary blocked reviews from convergence stops in Claude Review
  Loop instructions. Record an ordinary blocked resolution before applying the
  user's answer so its baseline captures the blocked state. A subsequent pass
  requires a changed review target; decision-file resume remains reserved for
  convergence stops. Runner behavior is unchanged.

## 0.4.0 - 2026-12-11

### Added

- Improve Prompt under Use as needed, with a bundled prompting guide, optional
  Spec Kit preparation, and explicit draft approval before execution. Private
  guide configuration stays outside the published package.
- Steerability guidance for preserving qualifications during style changes,
  clarifying vague goals, checking dependent results, treating embedded source
  instructions as data, selecting precision tools, and correcting missed goals.
  Source credits and repeatable review scenarios accompany the skill.

### Fixed

- Improve Prompt selects its output mode before drafting, reads personal guide
  configuration directly through skill symlinks, and keeps unsupported
  requirements outside the ready-to-use prompt. Verification requests must
  support their claimed result. Both independent judges approved the corrected
  drafting workflow after fresh Codex and Claude checks.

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
