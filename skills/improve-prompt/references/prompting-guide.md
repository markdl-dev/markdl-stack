# Prompting guide

Use this reference to supply the facts and boundaries for one request. The skill
owns the improvement and approval workflow; project instructions own enduring
project rules. Link relevant instructions or specifications instead of repeating
their entire procedures in the prompt.

## Prompt structure

Use the fields that matter. A short request does not need a form.

| Field | Useful content |
| --- | --- |
| Outcome | Who needs the result and what they should be able to do with it. |
| Context | Current behavior, accepted decisions, and relevant sources or code. |
| Task | The change, question, feature, or selected phase to address now. |
| Constraints | Requirements, compatibility, exclusions, and execution boundaries. |
| Examples | Expected behavior or a reference, specifying which aspect matters. |
| Completion | Observable evidence and where the requested work stops. |

## Prompting takeaways

- Connect the requested change to its purpose and current behavior.
- Prefer observable constraints. Name the response fields that must stay
  compatible or the states that permit an action instead of saying "best
  practices" and leaving the decision open.
- Explain what to reuse from a reference. A file may contain both useful patterns
  and behavior the user wants to replace.
- Choose a bounded unit of work. Dividing a roadmap into feature outcomes differs
  from dividing one feature into implementation tasks.
- Use a role when it clarifies the perspective or expertise needed. Concrete
  context and evidence usually matter more than an elaborate persona.
- For a failed attempt, supply the current artifacts, the unresolved problem, and
  the accepted decisions. Earlier conclusions may need to be checked again.

## UI and integration work

Use this section for UI, API, migration, or integration prompts.

Name the relevant states and interactions, including loading, errors, empty
data, and input modes when they affect the request. Preserve accepted behavior
rather than inventing states to complete a checklist.

Identify the authoritative behavior, contract, and design sources. Keep exact
field names, endpoint paths, error codes, and ownership rules. Surface source
conflicts for resolution.

Tie evidence to the claim. Screenshots support appearance checks; interaction
and integration claims need corresponding checks. Include the tested state,
viewport, or data when relevant, and distinguish failures from checks that could
not run. Separate required fixes from optional polish.

For a focused correction, name the element, state, observed result, and expected
result. Identify working behavior to preserve and relevant regression checks.

For a migration or handoff, name the agreed contract, preserved behavior,
allowed changes, dependencies, and first observable integration result. Check
the combined behavior as well as individual components. Label sample-data
evidence separately from live integration evidence.

## Operational work

Use this section for services, infrastructure, deployments, or automated analysis.

Identify the target environment, account, current state, and allowed operations.
Refer to credentials by their configured location rather than putting secrets
in the prompt. Name whether the request covers inspection, preparation,
validation, or a specific live action; keep its existing authorization boundary.

Specify the observation point and evidence needed. A valid configuration, a
running service, and a working public endpoint support different conclusions.
For changes needing recovery, identify the known-good baseline, failure signals,
and actual recovery coverage, including partial failure or repeated execution.

For automated analysis, define the input, required output fields, evidence, and
incomplete-result handling. Use a real schema or harness output mechanism when
the recipient supports it and the task requires machine-validated output.
Configure permissions and execution limits in the harness; prompt wording alone
does not enforce isolation or schema validity.
