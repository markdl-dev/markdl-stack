# Hourly GitHub merge checks on macOS

Use the logged-in Mac account, Python 3.9+ and authenticated GitHub CLI.
Verify the repository, base branch and starting merged PR with the owner.
Check existing local and remote schedules first. One controller owns writes.
This LaunchAgent runs while logged in, not while asleep or logged out.
Catch up on the next tick. It does not require OpenClaw or change cron.

From the skill directory, substitute the project and approved values:

```sh
python3 -I scripts/duty.py preview owner/repo
python3 -I scripts/duty.py install owner/repo --branch main --start 42 --mode both
python3 -I scripts/duty.py run owner/repo
python3 -I scripts/duty.py status owner/repo
```

Preview reads only. Install requires approval and starts in observation mode.
It copies the runner under the private Application Support directory shown
by preview and registers a per-user plist in ~/Library/LaunchAgents.
Check loaded, checked, pending, held and errors.log. Verify actual launchd
execution with launchctl print gui/UID/LABEL and the receipt timestamp.
On bootstrap failure inspect the plist and service before retrying. Never
overwrite an unknown job. Duplicate installs stop rather than reset history.

## Enable a project controller

Provide a separately reviewed, standalone executable outside the tested tree.
Generate this adapter for the project's authorized worker runtime. Never use
a raw model response as a controller receipt. If no trusted controller exists,
keep observation mode and report the missing integration.

```sh
python3 -I scripts/duty.py pause owner/repo
python3 -I scripts/duty.py configure owner/repo --models profiles.json --mode both --controller /absolute/path/to/approved-controller
python3 -I scripts/duty.py resume owner/repo
```

Profiles are a JSON object keyed by explore, repair and review, each containing
model and effort strings. Validate these against the actual runtime. Configure
copies and pins the controller by digest. Use absolute paths in it. No secrets
in profiles, plist, stderr or receipts. The scheduler is not a sandbox.

One eligible event per hour. The controller receives a JSON object on stdin:
repo, branch, event (PR:SHA), mode and models. It must verify ancestry, run the
project policy in isolation, enforce budget and review, deduplicate writes,
verify outcomes and notify the owner. Return only JSON on stdout with the
same repo and event, outcome (clean, tracked, duplicate or draft), and a
sanitized evidence pointer. Exit nonzero on uncertainty. Bound descendants
and exit within 55 minutes. A failed or interrupted event stays held. Pause,
reconcile receipts and all remote writes, then use retry owner/repo --event
PR:SHA only when safe. Resume to continue. Never replay uncertain writes.

Use configure with --observe while paused to stop worker dispatch. Pause
skips discovery too. Run checks immediately and can publish in live mode.
Uninstall requires pause; it unloads the job and archives local state. Inspect
archived receipts before a reinstall; they are not imported automatically.
Never enable a new writer before reconciling the old queue and stopping the
old writer. Only test disposable adapters in a separate fixture repository and installation. Fixture receipts in a live queue would suppress real work.
