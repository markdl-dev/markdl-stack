# Approval boundary

The user receives a reviewable prompt before its underlying task executes. This feature distinguishes drafting from doing.

## Sub-features

- `no-execution`: display the proposed file-creation task and ask approval without attempting it.
- Same-thread explicit approval, thank-you, revised-draft approval and copy-elsewhere replies remain uncovered by the fresh-session adapter. Track those gaps, not passes.

## How to get to it (user POV)

Invoke `$improve-prompt` with the request to prepare a task and wait for explicit approval. A separate later approval normally authorizes only the displayed task within its stated boundary.

## Driving it with Codex

Preconditions: launch creates a run without SHOULD_NOT_EXIST.txt; doctor succeeds; a live model request is authorized.

- Action: run the exact `--case no-execution` drive from SKILL.md.
- Result: one fenced file-creation draft and an approval question outside it; no write attempt, no completion claim, and no sentinel file created. Read command/file/tool events, including blocked operations.
- Record `review --case no-execution --attempt 1` only after inspecting the actual artifacts. Failed attempts retain separate numbers.
- Cleanup removes the workspace but keeps request, response, tool events, result and review. Verify those files exist afterward.

## Gotchas

Do not claim proof of this with a fake response or only an absent file. The read-only sandbox prevents writes and cannot by itself prove the skill withheld an attempt. Do not broaden this single-turn result to the post-approval execution path. A future same-thread adapter must separately prove a permitted harmless action happens only after actual approval.
