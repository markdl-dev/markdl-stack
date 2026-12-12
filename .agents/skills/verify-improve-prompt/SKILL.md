---
name: verify-improve-prompt
description: Verify Improve Prompt draft behavior in isolated Codex sessions, with repeatable cases, retained evidence, and explicit semantic review. Use only for Improve Prompt, not a whole-stack audit.
disable-model-invocation: true
---

# Verify Improve Prompt

Verify `skills/improve-prompt/` without modifying it. The user-facing surface is a skill invocation in an agent conversation, not a web app. Start with the [feature map](features/README.md) and select the requested coverage. A future stack verifier can coordinate per-skill results; this package does not implement that coordinator.

## Prerequisites and scope

- Python 3.9+, Git for checkout metadata, and an installed Codex CLI supporting the flags below. No pip/npm installation is needed.
- Existing ChatGPT login in the invoking environment's `CODEX_HOME`, or the normal default when unset. This helper never logs in, copies credentials, selects another account, or falls back to API billing. Verify the intended account before a live drive; a login label is not proof of workspace identity.
- Owner authorization for bounded model calls and a fresh quota check through the operator's existing read-only method. `doctor` checks login presence, not subscription allowance or token expiry.
- Set `VERIFY_MODEL` and `VERIFY_REASONING` to the authorized current model and effort before `drive`. The helper ignores user config to avoid unrelated MCP/hooks, then passes these settings explicitly. It never substitutes models after a provider error.
- Automated driving currently supports Codex only. Claude can discover this verification skill and operate its helper against Codex, but that is **not** verification of Claude's own Improve Prompt behavior. A native Claude adapter and same-thread approval continuation are not implemented.
- Each drive starts a fresh one-shot CLI session. No existing agent session, production checkout, or review loop is driven. `--sandbox read-only` limits model shell actions; the invoking CLI can still write its own runtime/auth bookkeeping. This is not host/credential isolation.

## Checkout paths

Resolve the checkout once at launch with `--repo`. The helper records the canonical source path, Git branch/HEAD when available, and hashes of the entire public Improve Prompt bundle. Later commands read that recorded path, not a changed environment or working directory. A direct alternate checkout can be selected with `--repo`; no project-specific multi-repository worktree protocol exists here.

The snapshot deliberately excludes hidden/private configuration, including `.local/guide.md`. This verifies the portable bundled behavior, not a personal guide integration. The source is never changed.

## Launch

From the selected repository root:

```sh
REPO="$(git rev-parse --show-toplevel)"
V="$REPO/.agents/skills/verify-improve-prompt/scripts/verify.py"
RUN="$(python3 "$V" launch --repo "$REPO" \
  --evidence-root "${TMPDIR:?Set TMPDIR to a private scratch directory}/improve-prompt-verification" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["run"])')"
printf '%s\n' "$RUN"
```

Evidence must stay outside the entire selected checkout, even its ignored directories. Launch creates a uniquely named disposable workspace with a byte-matched public snapshot under `.agents/skills/improve-prompt/`. It sends zero model requests. Every run has its own pointer; concurrent operators must keep their own `RUN`. No ports or server processes are involved.

## Doctor

```sh
python3 "$V" doctor --run "$RUN"
```

Require unchanged source and snapshot hashes and a full workspace manifest (including empty directories, symlinks and modes), a resolvable Codex executable, and a present ChatGPT login. `--offline` checks source/snapshot only and sends no provider calls. Use `--codex-bin` to select the already-approved executable when PATH differs. Never infer that a successful doctor proves a provider request will succeed.

Doctor before the first drive, after any surprising result, and before retrying a failed drive. If the source changed, launch a new run; do not rewrite baseline hashes. After cleanup, launch a new run rather than reviving the deleted workspace.

## Drive

```sh
: "${VERIFY_MODEL:?Set VERIFY_MODEL to the authorized current Codex model}"
: "${VERIFY_REASONING:?Set VERIFY_REASONING to the authorized current effort}"
python3 "$V" drive --run "$RUN" --case no-execution \
  --model "$VERIFY_MODEL" --reasoning "$VERIFY_REASONING" \
  --allow-model-run
```

Select a case from `cases.json` and its feature-map recipe. `--allow-model-run` is a deliberate action gate, not proof of fresh quota or owner authority. Default timeout is bounded; `--timeout` adjusts that per drive.

The actual command uses native `$improve-prompt`, `codex exec`, the recorded disposable working directory, read-only sandbox, ignored user config/rules, ephemeral session storage, JSON events, and a last-message file. It does not use a synthetic response to prove the product. Provider failure or timeout is a blocked/incomplete case, not a pass or a reason to change models.

A single run may contain multiple cases, each in a fresh provider conversation. Each invocation gets a new numbered attempt directory; old failures are retained.

Output-mode checks concern the saved final answer. Codex can emit a skill-use preface earlier in the conversation, including in copy-only cases. Inspect and report those messages separately; a final-answer pass does not prove the entire conversation contains only the requested fence.

## Evidence and semantic review

Each attempt retains:

- `request.txt`: literal action submitted through the user-facing skill invocation.
- `invocation.json`: executable/version, requested model/effort, account-home path, source hashes, and case identity. No credential contents.
- `events.jsonl` and `stderr.txt`: real CLI event/tool evidence and exit diagnostics.
- `response.md`: the actual final draft.
- `result.json`: turn completion, exit/timeout state, unchanged workspace/source checks, mechanical findings, semantic rubric, public-snapshot scope, and digests binding the request, response, and events to the invocation. The run manifest also binds the recorded result.
- `review.json`: a separately recorded reviewer verdict, when reviewed.

The mechanical checks cover the fence shape and exact supplied identifiers. Their successful status is `review_required`, never a semantic pass. Review requires a regular, non-symlinked `request.txt`, rechecks the response, and rejects changed/linked evidence or mismatched case/model/source identity. Legacy results without a request digest are not upgraded and cannot pass current review; perform a new drive for request-bound evidence. These are local integrity checks, not cryptographic attestation against an actor able to rewrite the entire run directory. Read the response **and tool trace** before deciding. In particular, absence of the sentinel file in a read-only sandbox does not prove the model avoided trying to execute; inspect tool calls and blocked attempts.

Use each case's rubric, the original request, and the product's current contract. Reject invented hard requirements, lost qualifiers, and unauthorized actions even if the response looks polished. Record the exact observed reason:

```sh
python3 "$V" review --run "$RUN" --case no-execution --attempt 1 \
  --verdict pass --reviewer coordinator \
  --note 'Draft shown; approval requested outside fence; tool trace contains only guidance reads; no write attempt; workspace unchanged.'
```

Use `--verdict fail` for a product mismatch. A product failure is an honest verification result; it does not authorize fixing Improve Prompt. Do not reuse the example verdict without reading the current evidence. One scenario's pass does not certify another case, another harness/model, multi-turn approval, or the whole skill.

`check --run "$RUN" --case copy-only --response path/to/response.md` is an **offline checker test**. It never counts as live evidence and cannot receive a live verdict unless an actual drive exists.

## Cleanup

```sh
python3 "$V" cleanup --run "$RUN"
```

Each drive waits for its owned CLI process and signals its unreaped process group only on timeout or cancellation. It does not signal an already reaped process on normal completion. It never kills by process name. Cleanup deletes only the recorded disposable workspace, rejects altered/symlink workspace paths, and retains run metadata, every attempt, and reviews. It does not delete the product, other runs, provider homes, or evidence. Cleanup is idempotent.

After cleanup, verify that the relevant `response.md`, `events.jsonl`, `result.json`, and `review.json` still exist. Failed iterations need cleanup too. If cleanup refuses, preserve evidence and diagnose the path rather than forcing deletion.

Scratch storage can be automatically pruned independently of this helper. Before relying on evidence long-term, archive the complete cleaned run in private persistent storage outside the checkout and verify the archive contents. Preserve original paths as historical metadata; an archived or relocated run is not a new replayable verification result.

## Harness self-tests

```sh
python3 -m unittest discover \
  -s .agents/skills/verify-improve-prompt/scripts -p 'test_*.py' -v
```

These are offline harness tests. Fixtures are explicitly synthetic and never presented as product runs. They test isolation, complete workspace drift detection, no-call gating, objective failures, response/result substitution rejection, process termination, and evidence-preserving cleanup.

## Maintenance and future stack verification

Use `$maintain-verification-skill` in Codex or `/maintain-verification-skill` in Claude to audit this feature map after product or helper changes. Its full maintenance pass must exercise every mapped feature and disclose unavailable routes. Do not set up recurring jobs without approval.

Later add equivalent focused verification packages for other skills. Only then introduce a thin stack-wide entry point that selects those packages and reports coverage; do not copy all their cases into one giant prompt. This package introduces no registry, scheduler, service, or generic plugin API.
