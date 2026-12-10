# Spec Kit prompt preparation

Use this reference only when Spec Kit is the selected workflow. Read the target
skill's current `SKILL.md` without invoking it. Prefer a user-supplied path;
otherwise inspect the recipient's installed skills or the named checkout. Avoid
assuming a particular home directory or that every catalog skill is installed.
If the target is unavailable, state that its current contract could not be
checked; prepare a draft from the known scope without claiming compatibility
was verified. Do not install missing skills or initialize a project to draft it.

| Intended work | Target and boundary |
| --- | --- |
| Assess a broad plan or release scope | `chunk-plan-for-spec-kit`; allow an already cohesive feature to remain intact; end after assessment or roadmap. |
| Specify one bounded outcome, standalone plan, or chosen roadmap entry | `start-spec-feat`; preserve accepted source scope; end after specification and necessary clarification. |
| Continue an existing feature | `continue-spec-development`; name the feature and exact phase, story, or task scope already requested. |

Carry source references, accepted constraints, and dependencies through without
inventing identifiers. Feature slicing and task decomposition inside one feature
are different decisions. A source plan does not automatically replace native
Spec Kit artifacts.

Ask about continuation scope when a missing phase choice materially changes the
request. A status-only prompt fits a status request; preserve an implementation
request's intended phase instead of quietly reducing it to status reporting.

Use the recipient's supported invocation syntax: `$skill-name` for Codex or
`/skill-name` for Claude Code. For another compatible agent, check its installed
invocation mechanism. Ask which recipient only when it is unknown and matters.
Keep the command and substantive task description together; refer to the skill
for its workflow instead of copying the whole procedure into the draft.

The user's accepted scope and the target skill's current contract take precedence
over older guide examples. Drafting a prompt does not launch the selected phase.
