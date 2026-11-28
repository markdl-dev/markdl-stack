# Reviewer accounts

A new installation uses `current`: the normal Codex CLI environment, login,
and credential configuration. A named profile is optional.

```text
/review-loop
/review-loop --account current
/review-loop --account work --final
```

Profile names are lowercase letters, digits, and hyphens, start with a letter,
and contain at most 64 characters. `current` is reserved for the normal login.

## Account selection

The runner selects the account in this order:

1. An explicit `--account` option.
2. The account already pinned to an active cycle.
3. `REVIEW_LOOP_ACCOUNT` in the invoking environment.
4. `defaultAccount` in local configuration.
5. `current`.

An explicit option cannot change an active cycle's account. Finish that cycle
using its existing account first. Local default changes take effect on the next
cycle; later passes, assessments, resolutions, resume, and completion retain the
active cycle's selection.

## Local defaults

Keep personal preferences outside the checkout. The default configuration path
is `~/.config/review-loop/config.json`, or
`$XDG_CONFIG_HOME/review-loop/config.json` when `XDG_CONFIG_HOME` is set.
`REVIEW_LOOP_CONFIG` can point to a different file.
If the canonical file is absent, the runner reads the older
`~/.config/review-loop-v2/config.json` location for compatibility.

```json
{
  "defaultAccount": "work"
}
```

Use an existing named profile as the value, or choose `current`. The setting
contains only the profile name. It does not create a login or contain secrets.
A malformed setting stops the command rather than choosing another account.

For a session-only default:

```sh
export REVIEW_LOOP_ACCOUNT=work
```

The runner reads this configuration itself. Existing installations linked to
the checkout pick up the local preference without a wrapper command.

## Optional reviewer model

New installations inherit Codex's model and reasoning settings. To override them
for a new cycle, use `--model <id>` and `--reasoning <effort>` in the skill
invocation. Model availability and supported reasoning levels depend on the
selected account and model. The runner stops on a model error without silently
choosing a replacement.

Persistent overrides use optional `model` and `reasoningEffort` fields in the
same local configuration file. `REVIEW_LOOP_MODEL` and
`REVIEW_LOOP_REASONING_EFFORT` override those fields for a session; explicit
command options take precedence. Omit both fields to inherit Codex defaults.

The selected overrides are recorded and pinned during an active cycle. Changing
local defaults takes effect only on the next cycle; explicit changes to active
overrides are rejected unless they use the audited transition below. Completed
coverage from a different override is not reused. An existing v2 cycle without
recorded overrides retains its historical `gpt-6-sol` and `xhigh` settings until
it ends or records a transition.

## Settings provenance

Before each reviewer starts, the runner prints and saves the account, model, and
reasoning effort with the source of each value:

- `command option`: `--account`, `--model`, or `--reasoning`;
- `environment REVIEW_LOOP_*`: an environment override;
- `local review-loop configuration`: the local configuration file;
- `active review cycle`: a value pinned by the cycle, with its original source
  when recorded;
- `recorded reviewer transition`: a value set by `--change-reviewer`;
- `built-in default (current Codex login)`: the account when nothing else is set;
- `provider default (unresolved; ...)`: no override was passed, so Codex's own
  configuration decides. The runner does not read Codex configuration or claim
  to know this value in advance.

Each attempt is saved as `.review-loop-v2/pass-NN-reviewer-<time>.json` before
Codex starts, including failed attempts. After Codex runs, the record adds the
model and reasoning effort from the `--------`-delimited session header Codex
writes to stderr; review text is never parsed for settings. Requested
and observed values are stored separately; a missing header is recorded as
unobserved, not as a match. Reports, cycle state, and history entries carry the
same provenance. Records hold no credential contents or account identity beyond
the existing account hash.

## Model and effort failures

If Codex rejects the request, the runner stops with exit code 7 and prints the
exact provider message and code, the requested settings and their sources, and
the failure log path. If Codex reports a different model or effort from an
explicit request, the pass is discarded. In both cases no cycle state advances
and the runner does not try another setting. Choose a setting available to the
account, or record a transition for an active cycle. Agents must not pick a
replacement model or effort themselves. Syntax validation and cached model
lists do not establish that the provider accepts a model.

## Changing settings in an active cycle

Pinned settings change only through an explicit, recorded transition:

```bash
node <skill-directory>/scripts/run-review-pass.mjs \
  --change-reviewer .review-loop-v2/decision-model.md --model <id> [--reasoning <effort>]
```

The decision file under `.review-loop-v2/` records who authorized the change and
why. Supply `--model`, `--reasoning`, or both; an omitted setting keeps its
current value. The runner:

- refuses while another runner action holds the cycle lock (including a
  running reviewer) or a report awaits `--assess` and `--resolve`, and outside
  an active cycle on the same branch and base;
- refuses `--account`, `--max-passes`, `--final`, and `--scope` changes;
- records the previous and new settings, sources, status, decision path, and
  the decision's SHA-256 in `reviewer_transitions`;
- keeps reports, findings, convergence history, fingerprints, pass numbering,
  the account store, and the total budget unchanged;
- returns `no_change` without writing state when the settings already match; and
- returns a pass candidate to `ready_for_rereview`, because a previous model's
  pass cannot confirm completion. The next pass uses the new settings.

The completion checkpoint names the settings of the pass that confirmed it.

## Enforcement limits

- Observed settings come from the Codex CLI header. If the CLI stops printing
  it, the runner records them as unobserved and relies on the provider's error.
- Every state-changing runner action holds `.review-loop-v2/runner.lock` from
  before it reads state until it exits. A lock left by an exited process is
  reclaimed; if that process ID has been reused, actions stay refused until the
  unrelated process exits.
- Every review scope tells the reviewer not to read `.review-loop/` or
  `.review-loop-v2/`. This is an instruction only: the reviewer sandbox comes
  from Codex's own configuration and does not technically block those reads.
  The runner discards a pass when the reviewed target changes during review.

## Current Codex login

Use `codex login` and `codex login status` to manage the normal CLI login.
The runner forwards the inherited environment and does not create or overwrite
credential files, select a credential backend, or force a login method for
`--account current`.

Native credential stores may not expose a stable account identity to this
helper. Current-login cycles therefore start fresh rather than reusing a
completed cycle or an incremental checkpoint from an earlier cycle. Active
cycles retain their scope and convergence history. Use a named profile when you
want identity-bound checkpoint reuse.

## Named isolated profiles

Run these commands from a terminal; no Git repository is required:

```sh
node <skill-directory>/scripts/review-accounts.mjs login work
node <skill-directory>/scripts/review-accounts.mjs status work
```

Complete the browser flow using the intended account and workspace. Check the
email shown after login. Profile names are local labels; a label does not verify
which organization or workspace was selected. For headless login, add
`--device-auth` when that login method is enabled for the account.

Each profile's credentials and reviewer-local Codex state live under:

```text
~/.local/share/review-loop-v2/codex-accounts/<profile>/
```

`REVIEW_LOOP_ACCOUNTS_DIR` can choose a different storage root. Keep it outside
project source and unchanged during a cycle. Existing named-profile directories
continue to work without moving or copying credentials.
The storage directory retains its historical name to preserve existing logins.

Named profiles use a child-only `CODEX_HOME`, ChatGPT login, and file-based
credential storage. The runner removes inherited API-key/access-token variables
for these children and forces the OpenAI provider. Missing or invalid named
credentials stop the review; the runner never falls back to the current login.
It rejects profile stores that overlap the main Codex home and linked credential
or configuration files. System-enforced authentication requirements still apply.

Reports, state, history, and checkpoints record the account label and a digest
of the named ChatGPT user/workspace identity. They do not record credentials or
email addresses. Treat each profile's `auth.json` as a password and keep it out
of source control and review artifacts.

## Existing v2 history

Active named cycles retain their account, including profiles created before
local defaults were introduced. Reauthenticating a profile as another
user/workspace blocks its active cycle; restore the original login to continue.
Completed checkpoints cannot substitute for another named account's review.

Saved reports remain processable while signed out. The next fresh review
requires the selected account to be available. Older reports without account
metadata retain their original labels; the first account-aware continuation of
an older incremental cycle upgrades to full scope while preserving pass count,
findings, and convergence history.

Account selection alone does not change model overrides or the convergence policy.
