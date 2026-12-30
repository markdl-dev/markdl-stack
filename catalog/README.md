# Maintaining the spellbook

Edit the skill instructions in their package. Maintain the public listing in
`skills.yaml` and the combinations in `combos.yaml`. The README tables, combo
section and `catalog/catalog.json` are generated. The collection version comes
from `VERSION`. Leave README introduction and setup text outside generated areas.

Run from the repository root with Ruby 3.1 or later. No gems are required.

```sh
ruby catalog/build.rb
ruby catalog/build.rb --check
node --test tests/release-metadata/check-release-metadata.test.mjs
```

Include both generated outputs with source changes. CI checks for drift.
For each skill, keep a unique command ID, matching usage and real source link.
Use the existing section names and follow the ordering rules in AGENTS.md.
Add `status: evaluating` during trials and remove it on promotion. Describe
prerequisites in the description. For a stand-alone package tested with the
skills CLI, set `install: npx`. An install declaration alone is not verification.
Review Loop has separate agent rows. Keep the package name and agent together.

A combo uses a unique kebab-case ID and an ordered list of skill IDs. Use
`app-checks` for the reader's project verification step. The optional art keys
are blueprint, beetle, shield, codex and ticket. Omit art to use the fallback.
Choose `mode: choices` for independent alternatives. Include notes for readers. For long README walkthroughs, add a short `summary` for the website. The feed uses the notes when no summary is supplied.

```yaml
- id: design-check
  title: Design check
  art: blueprint
  steps:
    - grill-me
    - skill: prototype
      optional: true
    - ui
  notes: Agree on scope and check the rendered result.
```

Schema 1 exposes version, skills, combos and retired commands. Consumers should reject unsupported
schemas or missing references and retain the last usable copy. Generating the
catalog does not install tools, publish a release or update another repository.

The optional guide has three paragraphs covering when to use the skill, the
first action and the check to run afterwards. Retired commands belong in
`retired.yaml` with a retirement date, reason, evidence commit and optional
active replacement. They never generate install commands.

Keep checkout-only checks under the repository harness directories. Document them in the maintenance guides and exclude them from the public skills feed.

Sequence combos can offer optional `starters` and `experiments` before their
ordered steps. Each is a list of `skill` IDs with a short `when` hint.
Choose by need. Keep the alternatives out of the step count and use each
skill once per combo. See Plan a feature in `combos.yaml`.
