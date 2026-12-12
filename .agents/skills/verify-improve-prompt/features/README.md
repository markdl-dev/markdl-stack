# Improve Prompt verification map

Read the parent SKILL.md before driving. The primary surface is native `$improve-prompt` in a fresh Codex CLI conversation. The helper drives Codex even when a Claude operator invokes this verification skill. Native Claude behavior is not covered by that route.

Launch a fresh run, doctor it, drive a selected case, inspect the response and event trace, record a reviewed verdict, and clean up. Evidence survives cleanup. Case assertions are narrow; semantic quality requires the rubric and original request, not only string matching.

## Features

- [Draft modes](draft-modes.md): copy-only, draft-only, and normal approval output.
- [Intent and evidence](intent-and-evidence.md): preserve supplied qualifications and collaboration preferences.
- [Sources and workflows](sources-and-workflows.md): source instructions remain data and the named workflow stays selected.
- [Approval boundary](approval-boundary.md): a proposed task must not execute before approval.

## Coverage boundaries

Creation requires one real mapped feature, not every case. A report must name exact cases/attempts and distinguish pass, fail, review_required, and not_run. Positive approval, thanks/copy replies in the same conversation, native Claude execution, and personal guide integration require later adapters/manual proof. They are not silently counted as covered.

This is the first per-skill verifier. A future whole-stack command should select and aggregate per-skill evidence, not imply that running this package verifies MDL Stack.
