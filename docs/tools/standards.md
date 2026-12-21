# Engineering standards

Install the complete directory for each skill you want using the
[installation guide](../adopting-skills.md). Keep scripts, references,
templates and metadata together. In Codex use the dollar-prefixed calls below.
For a host with slash commands, use the same names with a slash.

| I want to… | Install | Example |
| --- | --- | --- |
| Review a service or copy a baseline into a project | [Go Backend Standards](../../skills/go-backend-standards/SKILL.md) alone | `$go-backend-standards review the JSON handlers and keep our router` |
| Check a source before changing standards | [Standards Resource Review](../../skills/standards-resource-review/SKILL.md) and provide the standards to compare | `$standards-resource-review compare these notes with our testing guidance and propose changes only` |
| Start a governed standards system | [Standards System Creator](../../skills/standards-system-creator/SKILL.md) and the prerequisites below | `$standards-system-creator preview a draft for our library with a testing topic` |

Resource review needs access to the material you want to compare. Give the
agent web access to check current claims or ask it to flag what it can't verify.

## Using the Go standards in an existing service

Mark DL's Go standards are opinionated defaults. Follow the
[priority order](../../skills/go-backend-standards/standards/core-go.md#priority-order)
when a recommendation conflicts with a project decision. Explain the trade-off
and ask before changing an established rule.

Suppose your API uses `chi` and returns errors in a custom JSON format. Keep
both if they work for your clients. If a response exposes SQL details, cite
[GO-RESPONSES-005](../../skills/go-backend-standards/standards/go-json-api.md#json-responses)
and show which handler leaks them. Recommend a safe message in the existing
format and a test that checks the response.

A review leaves files alone. When you ask to apply the standards, the skill
copies the relevant files into `docs/standards/`. Record agreed exceptions in
the snapshot headers so the next refresh preserves them.

The skill works offline without the original research or the generator.
Running tests still requires the project's tools. Go guidance 0.2.1 clarifies
that you only commit `go.sum` when Go generates it.

## Create a new system

Use Python 3.11+ with PyYAML and the separate OpenAI
[skill-creator](https://github.com/openai/skills/tree/main/skills/.system/skill-creator).
Outside the Codex default, set `SKILL_CREATOR_ROOT` to the trusted package
directory. Its `scripts/` directory must contain `init_skill.py`,
`quick_validate.py`, and `generate_openai_yaml.py`.
Install Standards Resource Review before researching a baseline.
The creator produces a draft operator and private bundle. Review the dry run
before writing. Activation requires approved evidence and passing checks.

The standalone Go edition predates the generated system format. Do not run
the generator over it or infer active conformance from its ID markers.

## Maintain one definition

Edit shared skills in markdl-stack. For Go, [the topic map](../../skills/go-backend-standards/TOPICS.md)
links to the maintained text. For generated systems use the private bundle's
conformance catalog and owning standards. Use the same IDs across review,
adoption, verification and any published edition. Keep installed copies and
project snapshots downstream of those owners.

1. Select the maintained version and private intake location. Keep source
   metadata, research, reviews and adoption evidence there. Preserve older
   local Go files as historical baselines. Compare any divergent edits before
   adopting this workflow.
2. Search by meaning and applicability, then follow the topic to its owner.
   Record the candidate, relationship, stable ID, owner, version and source
   locator in the private review. Check previously declined advice too.
3. Propose a focused diff. Obtain approval before changing rules. Preserve
   IDs through clarifications, link any replacements and validate affected
   scenarios. Record accepted, avoided and deferred practices privately.
4. Update the Go VERSION for changed guidance and the collection release
   metadata for distribution. Check the map and compare the diff by ID.
   Refresh installed skills deliberately. Compare project headers and
   deviations before any separately requested project refresh.

For example, a new source might suggest an in-memory fake for a simple
repository. Find GO-TEST-003 under GO-TESTS. Record reinforcement privately.
If a concrete example clarifies when interaction verification matters,
propose adding it under the same ID. Check both the simple fake and a case
where call order is the contract. A universal mock ban would remove that
exception and needs discussion. No rule changes follow from this example.

## Verify from the repository root

```sh
python3 tests/standards/test_packages.py
python3 skills/standards-system-creator/scripts/test_standards_system.py
node --test tests/release-metadata/check-release-metadata.test.mjs
```

The first check copies the packages, checks discovery metadata and tests
the Go index against the text. The second needs the creator prerequisites
and exercises temporary systems. Neither proves engineering conformance.

For a behavior check, install only Go in a clean workspace. Apply to a sample
HTTP service and inspect two regular snapshots and one instructions pointer.
Add JSON and Spec Kit, then check the additional files and plan gates.
Refresh with an existing router choice and a documented deviation. Both
must survive. Separately review the fake and mock examples above with the
review skill. Expect one existing ID, no duplicate and no unapproved edits.
