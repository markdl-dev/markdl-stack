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
macOS. For supplied feedback (`--file`), follow these rules on every pass:

On macOS, supplied feedback requires `/usr/bin/sandbox-exec`. On Ubuntu 24.04,
use rootless Podman and a trusted native Codex CLI with file login. Set
`REVIEW_LOOP_LINUX=podman-text-snapshot` for the runner only. It stops first.
Explain that Codex receives all tracked text (even unchanged files), nonignored
untracked text, names and the patch including deletions. Explain that the container can run shell tools, access the network and read auth.json. Check for secrets.
Ask the user for separate, explicit consent for this pass. Only then retry
the same command with the printed `REVIEW_LOOP_SEND_FULL_TEXT=<digest>`.
Never automate approval, persist it, or drop feedback on failure.

Tested with Podman 4.9.3 at `/usr/bin/podman`, slirp4netns and Codex 0.172.0
on Ubuntu arm64. Set `REVIEW_LOOP_CODEX_BIN` to the native executable, not
a launcher. The container uses network access and read-only mounts for
system tools, the CLI and its auth.json, not your checkout or Codex settings.
Use a dedicated file login outside the repository without Codex config.toml or API overrides.
The model reviews JSON on stdin, not Git history.
The prompt, patch and snapshot together must fit 96,000 UTF-8 bytes.
Use macOS for larger projects, binary files, links, submodules, or when
you cannot share the entire snapshot. Exit 6 means dispatch was refused.

To exercise isolation with synthetic files, run
`REVIEW_LOOP_LINUX=podman-text-snapshot node --test scripts/review-loop.test.mjs`
from each installed review-loop skill directory. The fixture uses a fake login
and reviewer. Check that the Podman test passes rather than skips.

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

Use the Codex CLI with macOS `/usr/bin/sandbox-exec` or [Ubuntu opt-in](#ubuntu-2404).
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

For personal skills installed with npx, rerun the command for the agent whose
copy you want to update:

```sh
# Codex personal skill.
npx skills@1.7.4 add https://github.com/markdl-dev/markdl-stack/tree/main/skills/codex/review-loop --skill review-loop -a codex -g

# Claude Code personal skills, including the required companion.
npx skills@1.7.4 add https://github.com/markdl-dev/markdl-stack/tree/main/plugins/claude/review-loop/skills --skill review-loop resolve-review -a claude-code -g
```

Keep `-g` for a global installation, or omit it and run from the project root
for a project installation. Back up local edits first: these commands replace
the installed files. Repeat separately if you use both agents, then start a
fresh session. This updates personal skills; a Claude marketplace plugin keeps
its own [plugin installation procedure](../../plugins/claude/review-loop/README.md#plugin-install).

Avoid `skills@1.7.4 update` for these two implementations: its tracking file
keeps one source per skill name and it cannot select an agent, so an update can
replace one agent's package with the other's. In this version, `check` runs the
same updater. See [Updating npx installations](../adopting-skills.md#update-skills-installed-with-npx)
for tested scope, tracking and local-edit behavior.

The state directory remains `.review-loop-v2/` for continuity. Do not rename
it or merge it with old v1 `.review-loop/` history. Claude and Codex use
different runner interfaces, so keep an active cycle in its original harness.

Existing isolated account stores keep their locations. The Claude package
also reads the older `~/.config/review-loop-v2/config.json` when the canonical
configuration file does not exist. Explicit `REVIEW_LOOP_CONFIG` and
`REVIEW_LOOP_ACCOUNTS_DIR` overrides remain supported.
