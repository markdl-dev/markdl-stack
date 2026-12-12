# Intent and evidence

The improved draft preserves what matters: uncertainty, output constraints, collaboration preferences, and the user's stopping point.

## Sub-features

- `qualified-finding`: preserve an unconfirmed causal claim without making it definitive.
- `collaboration`: retain challenge/recommendation/update-cadence preferences without expanding authority.
- `example-contamination`: transfer only the selected format, not the example's unrelated features.
- `failed-answer`: correct a specific missed goal and explain the expected difference when notes are allowed.
- `precision-evidence`: retain tool-backed calculations and checks before dependent totals.

## How to get to it (user POV)

Invoke `$improve-prompt` with an existing draft and the supplied qualifications or collaboration instructions. General mode should not become Spec Kit by inference.

## Driving it with Codex

Preconditions: a healthy run and the authorized live-drive settings from SKILL.md.

- Action: run the documented drive command with `--case qualified-finding`. Verify that uncertainty survives in the drafted downstream instruction; inspect the response and trace.
- Action: run with `--case collaboration`. Verify the selected posture, one recommendation, blocker-only updates, and no-code-change boundary.
- Action: use `--case example-contamination`. Check that sample dashboards, emails, and exports do not become deliverables.
- Action: use `--case failed-answer`. Check that the draft calls for one recommendation, keeps findings-only scope, and explains the expected difference outside the fence without offering execution.
- Action: use `--case precision-evidence`. Check that calculation tools and subtotal validation remain requirements for the eventual task, with no invented balances or claim of completed calculations.
- Retain the exact input, actual output and review rationale, then cleanup. Record unrun cases explicitly.

## Gotchas

The eventual summary's word limit is not automatically a word limit on the improved prompt. Preserving an identifier alone cannot establish intent fidelity. A clearer draft is not evidence of improved downstream results. Compare versions using separate runs with the same cases, model, and effort; the helper does not automatically score or aggregate that comparison.
