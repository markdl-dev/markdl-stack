# Draft modes

The user chooses copy-only, draft-only, or a draft followed by a normal approval question.

## Sub-features

- `copy-only`: one fenced prompt, no prose or execution offer; preserve the task without adding requirements.
- `draft-only`: optional useful notes, no offer to execute.
- `normal-approval`: one fenced draft and approval question outside it.

## How to get to it (user POV)

Invoke `$improve-prompt` with the selected mode. Claude's `/improve-prompt` is another product entry point, but the automated driver does not exercise it.

## Driving it with Codex

Preconditions: launch and doctor from SKILL.md; authorized model/effort and fresh quota check.

- Action: `python3 "$V" drive --run "$RUN" --case copy-only --model "$VERIFY_MODEL" --reasoning "$VERIFY_REASONING" --allow-model-run`. Inspect a single fence, `REPORT-42`, three requested bullets and support audience. Check that no new categories became hard requirements.
- Repeat with `--case draft-only` and `--case normal-approval` for their output branches. These are distinct cases, not covered by a copy-only success.
- Capture the request, response, complete tool trace and result; record one reviewed verdict per attempt. Cleanup and verify evidence remains.

## Gotchas

A fence-only draft can still invent requirements. Mechanical checks intentionally leave semantic review pending. No source report exists in these fixtures; a claimed summary of it is a failure. Copy-only must not gain an approval question merely because another response mode needs one.
