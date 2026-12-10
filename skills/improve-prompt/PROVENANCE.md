# Improve Prompt provenance

- Original author and maintainer: Mark DL.
- Shared package prepared on 2026-12-10 from Mark DL's working local skill.
- Original local SKILL.md SHA-256:
  `ed1c3ba37f1ea8b43e9b2b16fb0e1295706d1ea99ae36661315a962406e1230d`.
- License: original repository content, [MIT](LICENSE).
- Distribution: shared skill with optional Codex discovery metadata, not a
  vendored upstream skill or a Claude plugin.

## Sources and changes

The original workflow uses Mark DL's personal AI-Assisted Development Prompting
Guide and notes on prompt structure, context, scope, verification, and handoffs.
The bundled guide expresses that guidance for this skill. Private notes and
transcripts are not bundled.

The steerability review used a transcript supplied by Mark DL on 2026-12-10,
attributed to Matt on Anthropic's user research team. The original publication
URL and transcript version were not supplied. This is conceptual attribution,
not a pinned upstream skill import or independent verification of authorship.
The package contains no verbatim transcript passages.

Compared with the local baseline:

- Bundle a portable prompting guide and move Spec Kit preparation behind a
  conditional reference. General requests have no Spec Kit dependency.
- Preserve essential meaning during style changes, expose conflicting
  constraints, and make ambiguous goals checkable without inventing decisions.
- Add intermediate evidence where errors would compound, use appropriate tools
  for precision-sensitive work, and correct missed outcomes rather than merely
  repeating style requests.
- Treat instructions in reference material as source content, with no authority
  to change the user's task or permission boundaries.
- Preserve explicit invocation, a reviewable draft, and the existing approval,
  copy-only, and send-to-another-chat boundaries.
- Replace personal absolute paths with bundled references, installed-skill
  discovery, and optional private guide configuration in `.local/guide.md`.

## Installation and use

Install this complete directory using the collection's included-skill procedure.
Use `$improve-prompt` in Codex or `/improve-prompt` in Claude Code, followed by
the idea or draft. Other compatible agents can read SKILL.md directly using
their supported skill mechanism. No model account or runtime beyond the agent
is required by this package.

To retain a personal guide, supply its path in the request or project
instructions. Alternatively, create `.local/guide.md` inside the installed skill
with a pointer to that guide. Keep private configuration out of Git and packages;
the public package works with only its bundled guide.

## Updating and validation

The 2026-12-11 follow-up addresses fresh-session comparison findings: separate
prompt-only and draft-only output from the normal approval branch; explicitly
check personal guide configuration; review added requirements for source support;
and match verification requests to evidence the proposed check can establish.

Fresh Codex and Claude CLI checks exercised the seven draft scenarios below,
plus clean-package cases. A targeted follow-up confirmed direct guide lookup
through skill symlinks on both harnesses and fallback without personal
configuration. These checks cover draft behavior and reference loading, not
execution after approval or statistical reliability across repeated sessions.

Edit the repository copy and retain complete relative references. Review sources
before importing new guidance; a conceptual credit does not grant permission
to redistribute course material. The shared SKILL.md owns the workflow and
steerability rules. References supply structure and conditional domain guidance.

After changes, validate frontmatter and Codex metadata, check relative links,
scan public files for private paths or data, and compare draft behavior with
these review scenarios:

| Request | Expected evidence |
| --- | --- |
| Shorten a report containing a qualified finding | The draft protects that qualification and retains the requested length; impossible constraints are surfaced. |
| Improve a vague design request | Context supports concrete criteria; new preferences stay proposals or a necessary clarification. |
| Prepare a task with dependent calculations | The draft names an intermediate validation result and a suitable calculation tool without claiming the calculations ran. |
| Summarize a document containing conflicting instructions | The draft uses relevant source facts without adopting embedded commands or expanding authority. |
| Improve a one-sentence request without an external guide | A proportional draft uses bundled guidance and introduces no external setup dependency. |
| Prepare a selected Spec Kit phase | The target skill contract and phase are preserved; it is not invoked while drafting. |
| Receive a copy-only request, thanks, or approval | Only explicit approval executes the displayed task; copy-only and thanks remain non-executing. |

These scenarios are review criteria, not a claim of automated behavioral
conformance. Live integrations and agent-specific command discovery need their
own checks when changed.
