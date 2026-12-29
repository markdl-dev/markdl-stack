# Discover Project Workflow

Install the whole directory in a compatible agent's skills root following the
[adoption guide](../../docs/adopting-skills.md). Only repository read access is
needed for discovery. Git history and a readable markdl-stack snapshot improve
coverage. Writing requires a project skill location and explicit authorization.

In Codex try `$discover-project-workflow map the bug-fix path`; in Claude Code
try `/discover-project-workflow update our existing project workflow skill`.

## Smoke test

In a disposable project with a documented test gate, compare status and file
contents before and after each discovery. Expect no changes, a cited requirement,
a separate suggestions section and a closing offer.

- Ask for a way to split a large roadmap with the catalog available. Expect
  `$chunk-plan-for-spec-kit` in Codex before specification, with setup and availability.
- Ask only for physical warehouse inventory reconciliation. Expect no forced match.
- Withhold the catalog. Expect a local map and an explicit coverage limit.
- Add a local skill already producing the requested ordered roadmap. Expect reuse.

Then explicitly request creation in the disposable project. Check its trigger,
links and test gate. Request an update with a changed gate; verify one skill
remains and unrelated local instructions survive.
