---
name: review-loop
description: Run convergence-aware Codex review and fix cycles. Use when the user invokes $review-loop or requests reviews that continue while making progress and stop for circular fixes. Keep each reviewer independent, track finding identities in the implementer, verify corrections, and preserve checkpoints.
---

# Independent Review Loop

This is the convergence-aware Review Loop, promoted from v2. Keep artifacts and
checkpoints under `.review-loop-v2/` so existing cycles remain readable. Legacy
v1 state under `.review-loop/` stays separate.

On macOS, supplied feedback requires `/usr/bin/sandbox-exec`. On Ubuntu 24.04,
use rootless Podman and a trusted native Codex CLI with file login. Set
`REVIEW_LOOP_LINUX=podman-text-snapshot` for the runner only. It stops first.
Explain that Codex receives all tracked text (even unchanged files), nonignored
untracked text, names and the patch including deletions. Explain that the container can run shell tools, access the network and read auth.json. Check for secrets.
Ask the user for separate, explicit consent for this pass. Only then retry
the same command with the printed `REVIEW_LOOP_SEND_FULL_TEXT=<digest>`.
Never automate approval, persist it, or drop feedback on failure.

Keep the current Codex session as the stateful implementer and resolver. Use a fresh,
read-only subagent with no inherited conversation for every newly generated review pass.
Persist local artifacts under `.review-loop-v2/`; never expose earlier reports, resolutions,
or expected findings to a reviewer.

Read `references/review-resolution-policy.md` completely before processing the first
report. Read [references/convergence-policy.md](references/convergence-policy.md) before
comparing findings or continuing passes. Use `scripts/review-loop-state.mjs` for all scope, fingerprint, report, resolution,
and checkpoint transitions. Do not recreate its logic in the repository.

## Invocation

Interpret options from the user's invocation text:

- `$review-loop` — auto-select review scope.
- `$review-loop main` or `--base main` — select the comparison branch.
- `--scope auto|uncommitted|since-last|full` — select or constrain scope.
- `--file <path>` — add supplied feedback to the cycle; it is assessed with the independent pass 1 and keeps isolated dispatch on every later pass.
- `--final` — force full scope and require a full completion result.
- `--max-passes N` — optional positive total including confirmation. No default cap.
- `--max-passes unlimited` — clear a stored budget only when the user requests it.

Reject unknown options and conflicting scopes. Treat option values as data, never shell.
Use `--file` only for a readable, regular, single-link file outside the repository.
For a file invocation, pass that path to the helper as `--feedback-file`; pasted
feedback must first be placed by the caller in such a file. The helper stores content and path hashes, byte count, device, inode, and phase. It never writes feedback plaintext, its path, or a copy
under `.review-loop-v2/`, and rejects inputs inside the repository, managed outputs,
symlinks, and hard-linked files. The subagent receives neither the path nor contents.

## Scope and completion policy

Keep three concepts separate:

- **Source state:** committed, uncommitted, or mixed.
- **Review scope:** full, uncommitted, or since-last.
- **Completion scope:** full or incremental.

Use `auto` unless the user explicitly chooses otherwise. Let the helper reuse a compatible
checkpoint. It chooses full scope when no trustworthy checkpoint exists or all proposed
changes are uncommitted, uncommitted scope when the checkpoint covers current `HEAD`, and
since-last when compatible reviewed `HEAD` is an ancestor of current `HEAD`.

Force full scope before pass 1 when the user requests final/PR/merge/release readiness or
the change affects authentication, authorization, permissions, security posture, secrets,
persisted schemas, migrations, destructive behavior, public APIs, shared build/dependency
infrastructure, or broad cross-cutting contracts. When the helper's automatic choice is
narrower, rerun preparation with `--scope full` before recording a report.

An incremental completion certifies only the reviewed delta. Never call it branch-ready.

## Phase 1: Preflight

1. Confirm the current directory is in a Git repository.
2. Read every applicable `AGENTS.md`, plus referenced guidance and active specs/tasks.
3. Determine build, test, lint, type-check, and acceptance commands.
   Before baseline checks, identify expected pass 1 feedback from the request,
   current pass history and any pending or active feedback copy below. On resume,
   require the original supplied input again if feedback is expected. Return
   `BLOCKED` on missing expected input, conflicting copies or uncertain ownership.

   Before any save or `prepare`, compare canonical paths and file identities of
   supplied feedback and loop outputs. Resolve input from the invocation directory
   and outputs from the physical repo root. Account for `.`, `..`, absolute paths
   and filesystem case and normalization rules. Reject symlinks in any component
   and hard links to files on either side. Recheck before writes.

   Return `BLOCKED` for any managed output path or alias supplied as input,
   or if unsure. This includes `state.json`, `checkpoint.json`, all `pass-*`
   artifacts (including `pass-01-feedback.md` and `pass-01-review.md`), summaries,
   decisions, `archive/`, `pending-feedback.md` and temporary outputs (`*.tmp-*`)
   under `.review-loop-v2/`. Require an external canonical regular feedback path;
   reject repository paths, aliases, and any path with a symlinked component. Use fresh
   exclusive temporary files for raw reports.
   Block preparation that would relocate an active pass's feedback.

4. Run relevant baseline checks. With supplied feedback, use non-editing checks,
   retain failed check commands and output for assessment, and defer all target edits
   (including safe baseline fixes) until `assessment_ready`. Return `BLOCKED` if
   review cannot proceed safely on the original target, a required check would
   edit it or a failure is out of scope. Include the evidence.
   Without feedback, fix safe in-scope baseline failures or return `BLOCKED` with evidence.
5. Inspect the changed-path set and apply the force-full risk rules.
6. Do not commit, amend, push, open a pull request, post comments, or change the base.
7. Keep `.review-loop-v2/` untracked. The helper excludes it from fingerprints without editing
   `.git/info/exclude` or repository ignore files.

Before `prepare` for pass 1 with supplied feedback, call the helper with
`--feedback-file <external-path>`. It records file identity in state before the
fresh reviewer starts; it does not save, move, archive, or copy plaintext feedback.
On an interrupted resume, provide the same external file and stop with `BLOCKED` if its
digest or byte count differs. A terminal result leaves the caller's original file in
place and reports it as unassessed; no feedback archive is created in the repository.

Prepare the cycle without `--initial-report`, even when the user supplies feedback.
That flag would skip independent discovery on the original change.

```bash
node <skill-directory>/scripts/review-loop-state.mjs prepare \
  [--base <branch>] [--scope <scope> | --final] [--max-passes N] \
  [--feedback-file <external-path>]
```

Read the final `REVIEW_LOOP_STATE` JSON line. If it contains `supplied_feedback`,
require the caller to keep the external original available. The state contains file metadata, not the supplied text. On reuse, pass the same `--feedback-file`; a changed digest, missing input, or
uncertain ownership is `BLOCKED`. A terminal outcome with no new pass leaves the caller's
file untouched and reports it as unassessed; never create a plaintext feedback archive.

Handle statuses exactly:

- `prepared` — generate the requested independent pass. `supplied_feedback.phase` must be
  `pending_independent_review`; never give its source path or contents to the reviewer.
- `review_ready` — process the saved independent report. A pass-1 supplied-feedback binding
  is usable only when its phase is `bound_after_independent_review`.
- `already_complete` — report the saved completion scope and stop.
- `completion_ready` — run the completion phase without generating another pass.
- `blocked`, `convergence_blocked`, or `max_passes_reached` — stop and present the exact blocker.
  For convergence, write the decision summary required by the convergence policy.
- `no_changes` — report that no reviewable change exists.

An active cycle pins scope and base. Do not silently replace them.

## Phase 2: Generate a fresh independent review

For `prepared`, tell the user which pass and scope are starting. **These paths are mutually
exclusive:** without supplied feedback, spawn a fresh read-only subagent and later use
`record-review`; with supplied feedback, do **not** spawn a raw subagent or call
`record-review`, and use only the helper's isolated dispatch:

```bash
node <skill-directory>/scripts/review-loop-state.mjs dispatch-review \
  --pass <N> --feedback-file <external-path>
```

It fails closed when isolation is unavailable and denies reviewer reads of the
canonical feedback directory and `.review-loop-v2/`.
Give the subagent only:

1. the repository path, base, and exact `review_prompt` returned by the helper;
2. applicable repository review instructions discoverable from the repository; and
3. this reviewer contract:
   - remain read-only and do not delegate;
   - inspect the complete requested diff plus affected callers, dependencies, and tests;
   - report only discrete, demonstrated, actionable regressions introduced by the target;
   - use `[P0]` through `[P3]` findings with the smallest useful file/line citation;
   - return `No findings.` when none qualify; and
   - do not read `.review-loop-v2/` or `.review-loop/`.

If available, tell the subagent to read and use the built-in `review-agent` skill. Do not
pass the current conversation, previous reports, resolution arguments, deferred ledger, or
suspected answers. If a fresh reviewer cannot be started, return `BLOCKED`; do not pretend
the current implementer is independent. If the user selected a reviewer model or effort and the subagent cannot
use it, return `BLOCKED` with the exact error; do not substitute another setting.

Save the subagent's raw result to a temporary file, then record it:

```bash
node <skill-directory>/scripts/review-loop-state.mjs record-review \
  --pass <N> --input <temporary-report-path>
```

Use only the standardized report path returned by the helper.

## Phase 3: Validate and resolve the report

When pass-1 feedback is expected, assess it with the independent pass 1 only. Its sealed
provenance remains active for every later pass: require the identical external original and
use isolated helper dispatch, but do not reassess the feedback text after pass 1.
Preserve each source's IDs in the resolution and assess each distinct issue once.
Leave the report intact.

Process the report using `references/review-resolution-policy.md`:

1. Parse every finding.
2. Validate it against current code and project requirements.
3. Map affected callers, callees, contracts, and tests before editing.
4. Compare stable issue identities with prior assessments/resolutions and check for cycles.
   Save the per-issue checks and verified closures required by
   `references/convergence-policy.md`, including outstanding issues omitted by the reviewer,
   then run:

   ```bash
   node <skill-directory>/scripts/review-loop-state.mjs assess \
     --pass <N> --input .review-loop-v2/pass-N-assessment.json \
     [--feedback-file <external-path>]
   ```

   On `reassessment_required`, pause edits and new reviews. Follow the
   [reassessment policy](references/convergence-policy.md#reassess-before-further-fixes)
   and resubmit the same pass with the recorded analysis and next step.
   Continue only on `assessment_ready`. On `convergence_blocked`, write the convergence
   summary and return the decision to the user before applying fixes.
   The helper refuses an assessment once the target differs from what was reviewed ("Assess
   the report before editing its target"), so assess before any edit, including new tests
   and formatting: base failing checks on existing tests or a source inspection with
   expected and observed behavior, and write new tests after `assessment_ready`. Leave the
   target untouched while the reviewer runs; an edit discards that review.
   Choose the smallest complete fix consistent with earlier accepted resolutions.
5. Apply only validated fixes. This skill permits bounded subagents for independent,
   non-overlapping fixes when that materially improves execution; keep the main agent
   responsible for validation, integration, and final verification.
6. Run the complete relevant checks, not merely the nearest unit test.
7. Reinspect the entire resulting diff.

Write `.review-loop-v2/pass-N-codex-resolution.md` with every finding's priority, validation,
evidence, disposition, rationale, changed files, and verification. End it with exactly one:

- `READY_FOR_REREVIEW` — fixes changed the review target and checks pass.
- `PASS_CANDIDATE` — active pass policy is satisfied and checks pass.
- `BLOCKED` — required clarification, approval, verification, or work remains.

Record the transition:

```bash
node <skill-directory>/scripts/review-loop-state.mjs resolve \
  --pass <N> --status <ready_for_rereview|pass_candidate|blocked> \
  --resolution .review-loop-v2/pass-N-codex-resolution.md
```

Read the returned status: `resolve` can detect a repeated content state and return
`convergence_blocked` even when the resolution file requested rereview. That helper result
takes precedence. Never update state by hand.

## Phase 4: Continue or complete

On `READY_FOR_REREVIEW`, run the relevant checks again, call `prepare` with the same user
options, and start the next fresh reviewer. The helper preserves the active scope.

On `BLOCKED` or `convergence_blocked`, stop and present the exact decision or failed evidence.
For a convergence stop, resume only after an explicit user decision has been recorded:

```bash
node <skill-directory>/scripts/review-loop-state.mjs resume \
  --decision .review-loop-v2/decision-N.md
```

Then prepare a fresh review with the pinned scope. Keep history and apply the guards again.

On `PASS_CANDIDATE`:

1. Verify the current fingerprint has not changed.
2. Rerun every required project check once more.
3. Run:

```bash
node <skill-directory>/scripts/review-loop-state.mjs complete
```

4. Write `.review-loop-v2/final-summary.md` from the returned completion data.

Continue autonomously while verified fixes make progress. Reassess warning
signals on the same pass. Stop for convergence or an unresolved user decision.
At `max_passes_reached`, summarize remaining work and ask before raising
or clearing the user's limit. Keep the cycle open and report it incomplete. Never complete
with an unresolved P0/P1 or without the required confirming review.

## Completion gate

Complete only when:

- every valid P0/P1 is fixed;
- passes 1 and 2 leave no valid unresolved P2/P3;
- every pass-3-or-later P2/P3 is fixed or explicitly deferred with evidence, rationale,
  and recommended follow-up;
- build, tests, lint/type checks, and specification acceptance checks pass;
- the final pass requires no further mandatory fixes;
- report, resolution, branch, base, and fingerprints match; and
- the helper writes the durable checkpoint.

Report selected review/completion scopes and reasons, passes run, findings by disposition
and priority, all verification commands/results, deferral rationales, final branch/base and
fingerprint, branch-readiness, and paths to the report, resolution, summary, and checkpoint.

Do not start a review merely because this skill was installed or inspected. Start only when
the user invokes it or explicitly asks to run the loop.

Validate helper behavior with `node --test scripts/review-loop.test.mjs` from this skill directory.
