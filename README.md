# markdl-stack

I'm Mark DL. I curate markdl-stack on GitHub for my work with coding agents.
Some skills are my own, some are adaptations, and others link to tools from other developers.
You’ll find credits and sources alongside setup guides and workflow examples.
**Still evaluating** means I’m trying a tool in my own projects.

Collection version: [0.12.2](VERSION) · [Changelog](CHANGELOG.md).
Plugins keep their own manifest versions.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://cdn.jsdelivr.net/gh/markdl-dev/markdl-stack@b13629a201951528333e45ad930b6ee46a6b5c2c/assets/catalog-dark.png">
  <img src="https://cdn.jsdelivr.net/gh/markdl-dev/markdl-stack@b13629a201951528333e45ad930b6ee46a6b5c2c/assets/catalog.png" alt="Mark DL casting with a keyboard beside five catalog groups: working on a feature, review and verification, fixing a bug, use as needed, and trying out." width="960" />
</picture>

[Working on a feature](#working-on-a-feature) · [Review and verification](#review-and-verification) ·
[Fixing a bug](#fixing-a-bug) · [Use as needed](#use-as-needed) · [Trying out](#trying-out) ·
[Spell combinations](#spell-combinations) · [Engineering standards](#engineering-standards) · [Install](#install-what-you-need) · [Documentation and attribution](#documentation-and-attribution)

<a id="catalog"></a>

## The spellbook

The Type column identifies skills, plugins and external commands. Review Loop has separate Codex and Claude packages. Spec Kit commands require a configured project.
Included adaptations credit the original author and record changes in
PROVENANCE.md. External entries link to their authors' distributions; built-in
skills come with their harness.

Most triggers use Claude's `/skill-name` notation. In Codex, use `$skill-name`
for standalone skills. Plugin and external commands follow their own guides.

### Working on a feature

#### Fast prototypes and POCs

I use Think to choose an approach and Figure It Out to test the riskiest assumptions. I'm still evaluating Craft Anything and REA.

| Name | Trigger / usage | Description | Type | Author / source |
| --- | --- | --- | --- | --- |
| [Think](https://github.com/tw93/Waza/blob/main/skills/think/SKILL.md) | `/think` | Compare approaches and choose one before you start building. | External skill | [tw93, Waza](https://github.com/tw93/Waza) |
| [Figure It Out](skills/figure-it-out/SKILL.md) | `/figure-it-out` | Test risky assumptions early, then build and verify a complex change in small steps. | Adapted skill | [Lauren Tan (poteto), pstack](https://github.com/cursor/plugins/tree/main/pstack); adapted by Mark DL |
| [Craft Anything](https://github.com/storytold/craft-anything/blob/main/crates/setup/src/skill.md) | `/craft-anything` | *Still evaluating.* Inspect a reference app or website before building a proof of concept. Requires Craft Anything's [CLI/MCP setup](docs/tools/craft-anything.md). | External skill / tool | [storytold](https://github.com/storytold/craft-anything) |
| [REA: Reverse Engineer Anything](https://github.com/morluto/rea/blob/main/.agents/skills/reverse-engineer-anything/SKILL.md) | `/reverse-engineer-anything` | *Still evaluating.* Study shipped software before building a prototype. Requires REA and, for binary decompilation, [Ghidra](https://github.com/NationalSecurityAgency/ghidra) or another native engine. [Setup](docs/tools/rea.md). | External skill / tool | [morluto](https://github.com/morluto/rea) |

#### Feature workflow

I pick from these based on where the feature stands. For an early experiment,
I also use [Think and Figure It Out](#fast-prototypes-and-pocs).

| Name | Trigger / usage | Description | Type | Author / source |
| --- | --- | --- | --- | --- |
| [Grill Me](https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md) | `/grill-me` | Before a feature or project, question assumptions and settle scope. Use [`/prototype`](https://github.com/mattpocock/skills/blob/main/skills/engineering/prototype/SKILL.md) during the discussion when an experiment would help. | External skill | [Matt Pocock](https://github.com/mattpocock/skills) |
| [Chunk Plan for Spec Kit](skills/chunk-plan-for-spec-kit/SKILL.md) | `/chunk-plan-for-spec-kit` | Split a large plan into features with clear boundaries, dependencies, and build order. Keep a focused plan together. | Skill | Mark DL |
| [Start Spec Feature](skills/start-spec-feat/SKILL.md) | `/start-spec-feat` | Check readiness and specify one feature or selected chunk. Requires [Spec Kit](docs/tools/spec-kit.md) initialized in the project. | Skill | Mark DL |
| [Continue Spec Development](skills/continue-spec-development/SKILL.md) | `/continue-spec-development` | Resume a feature from its specs and tasks, then continue the requested phase. Requires [Spec Kit](docs/tools/spec-kit.md) and existing feature artifacts. | Skill | Mark DL |

### Review and verification

I use these to review changes, clean up code, and check the app's behavior.

| Name | Trigger / usage | Description | Type | Author / source |
| --- | --- | --- | --- | --- |
| [Create Verification Skill](skills/create-verification-skill/SKILL.md) | `/create-verification-skill` | For a runnable app, create and prove a project-local skill that drives user paths and captures evidence. [Walkthrough](docs/tools/verification-skills.md). | Adapted skill | [Lauren Tan (poteto), pstack](https://github.com/cursor/plugins/tree/main/pstack); adapted by Mark DL |
| [Maintain Verification Skill](skills/maintain-verification-skill/SKILL.md) | `/maintain-verification-skill` | As the app changes, check an existing verification skill against source and live behavior. Repair map or harness drift and report product regressions. | Adapted skill | [Lauren Tan (poteto), pstack](https://github.com/cursor/plugins/tree/main/pstack); adapted by Mark DL |
| [Review Loop for Claude](plugins/claude/review-loop/README.md) | `/review-loop` (personal install); `/review-loop:review-loop` (plugin) | Review and fix a change in Claude using fresh Codex CLI reviewers. Track progress and stop for circular fixes. Supplied feedback supports macOS or opt-in Ubuntu text snapshots. [Setup and requirements](docs/tools/review-loop.md). | Claude plugin / personal skills | Mark DL |
| [Review Loop for Codex](skills/codex/review-loop/SKILL.md) | `$review-loop` | Review and fix a change in Codex using fresh, read-only subagents. Track progress and stop for circular fixes. Supplied feedback supports macOS or opt-in Ubuntu text snapshots. [Setup and requirements](docs/tools/review-loop.md). | Codex skill | Mark DL |
| [Simplify](https://code.claude.com/docs/en/commands) | `/simplify` | For code cleanup, review reuse, simplicity, efficiency, and abstractions. Use a separate correctness review. | Built-in skill | Anthropic |

### Fixing a bug

These commands require [Spec Kit's bug extension](docs/tools/spec-kit.md#fixing-a-bug).
Use the same `slug` through assessment, fixing, and testing. Command spelling
varies by integration; the examples use the dotted form.

| Name | Trigger / usage | Description | Type | Author / source |
| --- | --- | --- | --- | --- |
| [Assess bug](docs/tools/spec-kit.md#fixing-a-bug) | `/speckit.bug.assess <report> slug=<name>` | Assess a report against the code and propose a fix without editing product source. | External command | [GitHub](https://github.com/github/spec-kit/tree/main/extensions/bug) |
| [Fix bug](docs/tools/spec-kit.md#fixing-a-bug) | `/speckit.bug.fix slug=<name>` | Fix the cause identified in the assessment and record what changed. | External command | [GitHub](https://github.com/github/spec-kit/tree/main/extensions/bug) |
| [Test bug fix](docs/tools/spec-kit.md#fixing-a-bug) | `/speckit.bug.test slug=<name>` | After the fix, rerun the reproduction and relevant tests. Report verified, partial, or failed. | External command | [GitHub](https://github.com/github/spec-kit/tree/main/extensions/bug) |

### Use as needed

For help choosing a standards skill, see [Engineering standards](#engineering-standards).

| Name | Trigger / usage | Description | Type | Author / source |
| --- | --- | --- | --- | --- |
| [Go Backend Standards](skills/go-backend-standards/SKILL.md) | `/go-backend-standards` | Review Go HTTP services and JSON APIs offline using Mark DL's defaults. Keep your project's conventions when you apply the standards. Spec Kit is optional. | Skill | Mark DL |
| [Improve Prompt](skills/improve-prompt/SKILL.md) | `/improve-prompt` | Turn a rough idea or draft into a clear prompt, then review it before use. Works for everyday tasks and Spec Kit. | Skill | Mark DL; [guidance credits](skills/improve-prompt/PROVENANCE.md) |
| [Prototype](https://github.com/mattpocock/skills/blob/main/skills/engineering/prototype/SKILL.md) | `/prototype` | Explore a design question with a throwaway prototype. | External skill | [Matt Pocock](https://github.com/mattpocock/skills) |
| [Retro](https://github.com/mattpocock/skills/blob/main/skills/engineering/retro/SKILL.md) | `/retro` | After a coding session, identify useful improvements to instructions, automated checks, and tool use. | External skill | [Matt Pocock](https://github.com/mattpocock/skills) |
| [Spec Kit](docs/tools/spec-kit.md) | `/speckit.specify`, `/speckit.plan`, `/speckit.tasks`, etc. | Develop features through specifications, plans, and tasks. | External command | [GitHub](https://github.com/github/spec-kit) |
| [Standards Resource Review](skills/standards-resource-review/SKILL.md) | `/standards-resource-review` | Check whether a new source adds to or conflicts with an existing rule before you change it. | Skill | Mark DL |
| [Standards System Creator](skills/standards-system-creator/SKILL.md) | `/standards-system-creator` | Draft a reusable skill and standards for another language or framework. See [creator prerequisites](docs/tools/standards.md#create-a-new-system). | Skill | Mark DL |
| [Start Session](skills/start-session/SKILL.md) | `/start-session` | Work on tickets in parallel with one Git worktree per ticket. Check existing work, then add a ticket key to create or reuse its checkout. | Skill | Mark DL |
| [UI](skills/ui/SKILL.md) | `/ui` | Refine a screen using existing styles, then check the rendered layout and interactions across screen sizes. | Adapted skill | [tw93, Waza](https://github.com/tw93/Waza); adapted by Mark DL |
| [Unslop](https://github.com/poteto/noodle/blob/main/.agents/skills/unslop/SKILL.md) | `/unslop` | When prose feels stiff, remove filler and AI writing habits while preserving meaning and voice. | External skill | [poteto](https://github.com/poteto/noodle) |

### Trying out

I'm evaluating Setup Bug Duty alongside [Craft Anything and REA](#fast-prototypes-and-pocs).

| Name | Trigger / usage | Description | Type | Author / source |
| --- | --- | --- | --- | --- |
| [Setup Bug Duty](skills/setup-bug-duty/SKILL.md) | `/setup-bug-duty` | *Still evaluating.* Check your app after merges or releases. Use `preview` to spot missing platforms and review AI usage before you turn it on. Choose issues, draft fixes or both. Automated follow-up requires a trusted controller. | Skill | Mark DL |

## Install what you need

Ask your agent to read this README and [AGENTS.md](AGENTS.md), then say:

> Install the included skills from this checkout and the external catalog skills
> from their authors for my current agent. Preserve my existing installations.

The agent installs included skills from this checkout and external skills from
their authors' distributions. For example, Prototype comes from Matt Pocock's
repo, with its references. You don't need to look up an install command for
each author. Name individual skills if you only want part of the catalog.

The [installation procedure](docs/adopting-skills.md#install-from-the-catalog)
covers source selection, agent-specific packages, existing installations, and
verification. Built-in skills need no download. Tools that need a separate
runtime, account, or project setup are reported with their upstream setup guide.

## Use this catalog with an agent

Ask your agent to read this README and [AGENTS.md](AGENTS.md). It should check
for our adaptation first, read its provenance, and explain the options before
installing or adapting a tool. If you've already selected a version, that choice
carries forward. For installation requests, it follows the
[catalog installation procedure](docs/adopting-skills.md#install-from-the-catalog)
and runs the appropriate installer itself.

You can copy this prompt and replace `<tool name>`:

> Read this repository's README.md and AGENTS.md. Help me adopt `<tool name>`.
> Check for an existing adaptation and read its provenance. Compare it with the
> actual upstream source. If I haven't chosen a version, ask whether I want our
> adaptation, upstream as-is, or a fresh adaptation for my setup. Preserve my
> existing installations.

The [adoption guide](docs/adopting-skills.md) covers prerequisites, example
prompts, updates, and removal.

<a id="optional-workflow-examples"></a>

## Spell combinations

These are examples. Pick the parts you need.

### Plan a feature

**Choose a starting point**

- [Grill Me](https://github.com/mattpocock/skills/blob/main/skills/productivity/grill-me/SKILL.md) — What belongs in scope? Answer one question at a time.
- [Think](https://github.com/tw93/Waza/blob/main/skills/think/SKILL.md) — Which approach fits? Compare the trade-offs before coding.
- [Figure It Out](skills/figure-it-out/SKILL.md) — Will it work? Test the riskiest assumption first.

**Optional fast proof of concept**

- [Prototype](https://github.com/mattpocock/skills/blob/main/skills/engineering/prototype/SKILL.md) — Build a throwaway version of one interaction to see how it feels before committing to a design.
- [Craft Anything](https://github.com/storytold/craft-anything/blob/main/crates/setup/src/skill.md) (still evaluating) — Study a reference app or website.
- [REA: Reverse Engineer Anything](https://github.com/morluto/rea/blob/main/.agents/skills/reverse-engineer-anything/SKILL.md) (still evaluating) — Investigate how shipped software works.

**When ready to build**

[Chunk Plan for Spec Kit](skills/chunk-plan-for-spec-kit/SKILL.md) (optional) → [Start Spec Feature](skills/start-spec-feat/SKILL.md) → [Continue Spec Development](skills/continue-spec-development/SKILL.md)

Start with the question that could change your plan. If a quick test answers it, you can stop there. When scope is clear, go straight to Spec Kit. Split the plan only if it contains independent features.

### Fix a bug

[Assess bug](docs/tools/spec-kit.md#fixing-a-bug) → [Fix bug](docs/tools/spec-kit.md#fixing-a-bug) → [Test bug fix](docs/tools/spec-kit.md#fixing-a-bug)

For a bug report, use `/speckit.bug.assess`, `/speckit.bug.fix`, and `/speckit.bug.test` with the same slug. The [Spec Kit guide](docs/tools/spec-kit.md#fixing-a-bug) explains their required arguments.

### Review a change

[Simplify](https://code.claude.com/docs/en/commands) → [Review Loop](docs/tools/review-loop.md) → Run project verification → [Maintain Verification Skill](skills/maintain-verification-skill/SKILL.md) (optional)

For a change ready to review, use Claude Code’s `/simplify` for code cleanup and Review Loop for review and fix cycles (`/review-loop` in Claude, `$review-loop` in Codex). Run your app's verification skill to check user flows, and use `/maintain-verification-skill` when its saved checks need updating.

### Engineering standards

[Go Backend Standards](skills/go-backend-standards/SKILL.md) · [Standards Resource Review](skills/standards-resource-review/SKILL.md) · [Standards System Creator](skills/standards-system-creator/SKILL.md)

Go Backend Standards covers the defaults I use for Go services. Your project's
decisions come first. If `chi` already works for your team, keep it. A handler that exposes
SQL details to clients needs a fix whichever router you use.

For a Go service, [install](#install-what-you-need) just Go Backend Standards.
It works offline. Run either prompt in the service repository. In Claude,
replace the leading `$` with `/`.

- Before merging a change, try `$go-backend-standards review our JSON handlers. Respect our architecture, explain the impact of each finding, and cite the rule IDs. Leave files unchanged.`
- To give future contributors the same guidance, ask `$go-backend-standards apply the HTTP and JSON API standards. Keep our router and document local exceptions.`
  This copies the relevant files into `docs/standards/` and adds a pointer in
  `AGENTS.md`. Ask for a refresh when you want to pick up later changes.

When you find a useful article, open the checkout where you maintain the
standards and attach the article or your notes. Try
`$standards-resource-review compare these notes on test doubles with our Go standards. Show which rules already cover them and propose changes only.`
The [Go topic map](skills/go-backend-standards/TOPICS.md) helps you find the
existing rule before adding another one.

Starting standards for a different stack? Follow the
[creator setup](docs/tools/standards.md#create-a-new-system), then try
`$standards-system-creator preview a Rust standards skill with a testing topic. Show where the files would go without writing them.`
The generated standards stay in draft until you approve and validate them.

### Ticket workflow

[Start Session](skills/start-session/SKILL.md) → [Start Spec Feature](skills/start-spec-feat/SKILL.md) → [Continue Spec Development](skills/continue-spec-development/SKILL.md) → [Simplify](https://code.claude.com/docs/en/commands) → [Review Loop](docs/tools/review-loop.md) → [Maintain Verification Skill](skills/maintain-verification-skill/SKILL.md) (optional)

I used to spell out the same feature flow for each ticket in Claude. Using today's
skill names, I'd start with `/start-session PROJ-123` to prepare the worktree,
then `/start-spec-feat` and `/continue-spec-development` to specify and build the
feature. After the code changes came `/simplify` and `/review-loop`, with
`/maintain-verification-skill` when the app's checks needed updating.

Now I use **`/ticket PROJ-123`**. The project skill carries that sequence, switches
to the bug workflow when needed, and includes the app checks and evidence steps.
I don't have to spell out the prompt or remember each check.

My `/ticket` is a Claude project skill; it isn't bundled here. Shipping still
follows the project's approval rules. Once you know which combination works for
your project, you can save it as a skill too.

## Documentation and attribution

Maintainers can run [Verify Improve Prompt](docs/tools/verification-skills.md#this-repository-improve-prompt-verification)
inside this checkout to check changes to Improve Prompt. It stays local to this repository.

- [Engineering standards guide](docs/tools/standards.md) covers setup, source review, and how to maintain rule IDs.
- [Review Loop guide](docs/tools/review-loop.md): installation, accounts, models,
  invocation, and upgrading existing installations.
- [App verification walkthrough](docs/tools/verification-skills.md): generate,
  use, and maintain a project-local verification skill.
- [Spec Kit guide](docs/tools/spec-kit.md): feature planning and the bug workflow.
- [Third-party index](THIRD_PARTY.md): authors, sources, and licenses. Each
  included adaptation also has its own PROVENANCE.md.
- [Catalog guide](catalog/README.md) explains how to update the listings and regenerate the [JSON catalog](catalog/catalog.json).
- [Contributing](CONTRIBUTING.md): repository layout, packaging, promotion,
  publishing, and versioning rules.
- [Agent instructions](AGENTS.md): how agents maintain the collection and help
  users choose an adaptation.
- [Changelog](CHANGELOG.md): collection changes and component versions.

Original material is available under the [MIT license](LICENSE). Included
third-party material retains its own licenses and notices; see the
[source index](THIRD_PARTY.md).
