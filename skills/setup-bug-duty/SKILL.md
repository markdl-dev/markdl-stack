---
name: setup-bug-duty
description: "Set up or repair a project's post-merge or post-release user journeys and agent follow-up. Invoke /setup-bug-duty or $setup-bug-duty explicitly. Use preview for a read-only plan."
disable-model-invocation: true
---

# Set up bug duty

Install the checks in the project. The setup skill does not run on every event.

## 1. Choose the event and the user outcome

For preview, inspect only. Return the proposed event, target, journey,
permissions, stage models, idle cost and tests without running the app, writing files or changing jobs.

Read project instructions, CI, deployment records, existing jobs and verification
tools. Identify the default branch and the owner of any existing automation.
Update one matching job rather than adding a second worker.

- For merges, select only merged PRs into the requested branch. Resolve the
  immutable merge result, including squash or rebase, from the host.
- For distributed packages, verify the released digest and exercise the
  installed command in a disposable directory.
- For hosted releases, wait for successful deployment to the approved test target.
  Verify its build ID against the released artifact. A branch tip or tag alone
  does not identify the running build.

Write down one critical user action, the visible result and one boundary case.
Record the event, target, worker identity, time limit and stop switch in the
project runbook. Leave missing permissions or budget as explicit activation
gates. Setup alone never authorizes spending, production access or publication.

## 2. Prove the journey locally

Reuse a working project driver. If none exists, use Create Verification Skill
when available or build the smallest native browser, device, CLI or API test.
Use disposable fixtures, deny unintended network access, and verify cleanup on
failure. Drive the actual interface. For example, create a note, reload and
search for it, then search for a missing note. Name any simulated boundaries.

Supply one repeatable command with pinned prerequisites. Run it on a known
good build, then introduce a temporary fault in a disposable copy. Confirm
the command fails for the intended symptom and passes after restoration.
Keep traces private and redact credentials and user data. Stop if isolation
or the failing control cannot be demonstrated.

## 3. Wire the runner and the agent

Implement a bounded, read-only CI check at the exact revision. Keep write
credentials out of the app and test process. Treat event text, app content,
artifacts and logs as untrusted. Never execute contributor code in a privileged
trigger. Use an approved separate worker for investigation and PR creation.

Prefer host events or a scheduled API query before starting any model. On an
empty queue, start no workers. If the scheduler itself uses a model, disclose
the idle cost and expose its model setting only if the host supports it.

Accept separate model and reasoning effort choices for exploration, repair
and independent review. For example:
`/setup-bug-duty preview explore=light:low repair=strong:medium review=strong:medium`.
Resolve aliases against the approved runtime catalog. Save the selected IDs
and efforts in project settings only outside preview. Pin the worker to an
owner-approved settings revision. Document how to edit and repin it.
Verify actual worker settings against the request. Block unsupported stages
without silently substituting models or granting additional permissions.

Give the controller this procedure:

1. Claim the repository, event ID and revision atomically in durable job
   history. Reconcile missed events from the host with pagination. Resume
   expired claims after checking for an existing PR. Never cancel an older
   merge just because a newer one arrived.
2. Run a time-limited, read-only explorer on every event, even on green.
   Exercise the changed feature and one related path suggested by the diff. Replay failures in isolation. Compare the previous build and current
   default branch. Distinguish product bugs from flaky checks, missing services
   and stale fixtures. Bound retries and report unresolved cases to the owner.
3. Search by symptom across open and closed fixes. For a confirmed, still
   present defect, send sanitized reproduction evidence to the repair worker.
   Have it add a failing regression test on a fresh branch, fix the
   cause, rerun the journey and project checks, and obtain independent read-only review.
4. Claim the defect across revisions and recheck for existing PRs under the
   lock. If authorized, open one draft PR with sanitized steps, expected
   and observed results, affected build, regression proof and coverage limits.
   Otherwise return the patch for review. Never merge or deploy. Escalate a
   recurring failed repair instead of creating another automatic PR.
5. Save the outcome, evidence pointer and PR link before acknowledging the
   event. Keep blocked work visible without starving later events.

## 4. Verify activation separately

Replay a matching event twice and a nonmatching event once: expect one
investigation and no duplicate. Test two rapid events, worker interruption,
missing credentials and a known duplicate. Use a dry-run publisher for these
checks. Verify that no clean run creates a PR and no blocked run reports clean.

Verify worker receipts: no repair on green without a confirmed defect, no
review before a patch, and no worker on idle. Test an unavailable model.

Report the command, checks run, job location, worker access, first real event
receipt, pause and catch-up procedure. Distinguish prepared files, enabled
trigger, observed execution and verified PR delivery. If the worker cannot
run, give the exact missing prerequisite and the manual replay command.
