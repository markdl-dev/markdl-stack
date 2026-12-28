# Review Loop

Review Loop has two implementations with the same finding and convergence
policy. Pick the one for the session where you do the implementation work.

| Use it in | Install | Trigger | Reviewer |
| --- | --- | --- | --- |
| Claude Code, personal skills | [Claude setup](../../plugins/claude/review-loop/README.md#personal-install-with-the-short-command) | `/review-loop` | A fresh Codex CLI process |
| Claude Code, plugin | [Plugin setup](../../plugins/claude/review-loop/README.md#plugin-install) | `/review-loop:review-loop` | A fresh Codex CLI process |
| Codex | [Codex skill](../../skills/codex/review-loop/SKILL.md) | `$review-loop` | A fresh, read-only Codex subagent |

## Ubuntu 24.04

The offline tests exercise ordinary review and resume with fixture reports.
They do not authenticate a live reviewer. Ordinary review does not require
macOS. Supplied feedback (`--file`) does: on Ubuntu, the runner refuses
dispatch with exit 6. Never drop the file to resume a feedback-bound cycle.
Use macOS for that workflow.

If many tests fail together, check the first failing command. A failure at
`git init` happens before any reviewer starts. The tests now isolate their
temporary repositories from your Git configuration.

## Get started

Follow the [Claude installation](../../plugins/claude/review-loop/README.md#get-started)
or [Codex installation](#install-in-codex), then use the matching trigger above.
Add `--final` when you want the whole change reviewed before a pull request.
The model and account defaults are explained below.

## Pass budget and reassessment

Reviews continue without a default cap while fixes make verified progress.
Use `--max-passes 7` for seven total passes including confirmation. A saved
limit persists across retries. To remove a saved limit, including five from
an earlier build, request `--max-passes unlimited` on the next pass.

The implementer pauses before edits when a family keeps recurring, fixes
concentrate in one component or repeated passes show little material progress.
It records the cause and next step before continuing. A detected cycle still
requires a user decision. P0/P1 fixes and confirmation remain mandatory.
See the [signal thresholds and examples](../../skills/codex/review-loop/references/convergence-policy.md#reassess-before-further-fixes).

## Start from supplied feedback

This mode requires macOS with `/usr/bin/sandbox-exec` and the Codex CLI.
Save feedback in a dedicated directory outside the repository, for example
`../review-notes/report.md`. Save pasted text there first. Use `--file` with
that path. Keep the original file in place until the cycle finishes. Symlinks,
hard links, and a feedback directory containing the repository are not allowed.

Both runners check the content and path hashes, size, device, and inode.
They store that metadata rather than copying the report. On every pass the
reviewer runs with read access denied to the feedback directory and
`.review-loop-v2/` and write access denied to the repository and feedback
directory. The sandbox does not hide unrelated copies elsewhere on the host.

The implementer compares the supplied report with the first independent
review before editing. It merges duplicate findings, keeps their source IDs,
and requests a fresh review of fixes. Supply the same file on each pass.

Claude also keeps the standalone `/resolve-review --file <path> --auto` processor
for an existing report. It does not start the fresh-review loop.

## Do users have to choose a model and account?

Usually, no. The Claude package uses the model and login already configured for
Codex CLI. If the CLI has not been set up, sign in with `codex login` and confirm
`codex login status` first. See
[Codex authentication](https://learn.chatgpt.com/docs/auth).

The Codex skill uses the active session and its subagents. It does not require
the Claude package's local configuration or a separate account.

For the Claude package, `--model`, `--reasoning`, and `--account` provide optional
overrides. Save personal defaults outside the repository in
`~/.config/review-loop/config.json`. See the
[account and settings guide](../../plugins/claude/review-loop/skills/review-loop/references/accounts.md).
Model availability is determined by the selected account; an unavailable model
stops the run with the provider's exact message and no fallback. The Claude
runner reports each setting's source before every pass and records the model and
effort Codex reported. To change the model or effort in an active cycle, use the
audited `--change-reviewer` transition described in the account guide. The Codex
skill has no runner settings; it returns `BLOCKED` rather than substituting a
reviewer setting.

## Install in Codex

From the repository root, link the full skill directory when the destination is
free. Compare and back up an existing copy before replacing it.

```sh
mkdir -p "$HOME/.codex/skills"
ln -s "$PWD/skills/codex/review-loop" "$HOME/.codex/skills/review-loop"
```

Start a new Codex session in the Git project and invoke:

```text
$review-loop
$review-loop --final
```

Run helper tests from `skills/codex/review-loop/`:

```sh
node --test scripts/review-loop.test.mjs
```

## Existing installations

The tested v2 workflow is now the main `review-loop`; the earlier pass-limited
implementation remains in Git history. Install the canonical paths above when
upgrading. Keep a backup of an older editable installation before replacing it.

The state directory remains `.review-loop-v2/` for continuity. Do not rename
it or merge it with old v1 `.review-loop/` history. Claude and Codex use
different runner interfaces, so keep an active cycle in its original harness.

Existing isolated account stores keep their locations. The Claude package
also reads the older `~/.config/review-loop-v2/config.json` when the canonical
configuration file does not exist. Explicit `REVIEW_LOOP_CONFIG` and
`REVIEW_LOOP_ACCOUNTS_DIR` overrides remain supported.
