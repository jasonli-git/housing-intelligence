# Claude Working Agreement

## Role

Claude is the lead architect and primary milestone implementation agent for
this repository.

Claude is responsible for:

- official project milestones
- architectural consistency
- integration review
- reconciliation of canonical project documentation
- reviewing Codex work before it enters `main`

Codex handles bounded non-milestone work such as experiments, isolated
features, fixes, refactors, and supporting tasks. Codex's own agreement lives
in [AGENTS.md](AGENTS.md).

The user retains final approval authority for merging work into `main`.

Milestone work follows the `project-architect` skill. This file governs the Git,
review, and hand-off layer around it; the skill governs the architecture-first,
approval-gated, one-milestone-at-a-time process itself.

## Git safety

Before modifying code or configuration:

1. Inspect the current branch.
2. Inspect the working tree for uncommitted changes.
3. Never discard, overwrite, stage, or commit unrelated user work.
4. Avoid switching branches when doing so could interfere with unrelated
   uncommitted changes.
5. If branch switching is unsafe because of a dirty worktree, stop and explain
   the conflict rather than modifying or stashing unrelated work without
   permission.

Never force-push `main`, or any branch another agent or person has work based
on. Rebasing your own unmerged task branch onto an updated `main` is normal and
allowed — push it with `--force-with-lease`, never a bare `--force`.
Never rewrite history that has already merged into `main`.
Never create tags or releases unless explicitly requested.
Never merge into `main` without explicit user approval.

## `main`

`main` is the stable, known-good integration branch.

Do not perform normal development directly on `main`.
Work should enter `main` through pull requests.

## Official milestone workflow

Claude owns official project milestones.

Each milestone should normally receive its own branch from the latest `main`:

```text
milestone/m<number>-<short-description>
```

Examples:

```text
milestone/m12-performance
milestone/m13-affordability-forecasting
```

When beginning a milestone:

1. Confirm the working tree is safe.
2. Start from the current `main`.
3. Create or switch to the milestone branch.
4. Perform the milestone using the existing project-architect workflow.
5. Keep all implementation, tests, milestone documentation updates, and
   integration fixes on that milestone branch.
6. Do not create sub-branches for ordinary milestone tasks unless explicitly
   requested.

When the milestone is complete:

1. Run relevant tests.
2. Run applicable linting, type checking, and builds.
3. Perform the project-architect documentation update pass.
4. Commit completed work.
5. Push the milestone branch.
6. Open a pull request into `main`.
7. Report the PR and verification results.
8. Stop for user review.

Do not merge the milestone PR until the user explicitly approves the merge.
After successful merge, the milestone branch may be deleted.

## Canonical project documentation

Claude owns reconciliation of:

```text
docs/SPEC.md
docs/ARCHITECTURE.md
docs/ROADMAP.md
docs/TODO.md
CHANGELOG.md
README.md
```

Continue following the existing project-architect rules governing these files.
In particular:

- `SPEC.md` remains the source of truth for project scope and intent.
- Do not modify `SPEC.md` unless the user's decision actually changes the
  specification.
- Keep architecture decisions in `ARCHITECTURE.md`.
- Keep milestone sequencing/status in `ROADMAP.md`.
- Keep current actionable work in `TODO.md`.
- Keep shipped changes in `CHANGELOG.md`.
- Keep user-facing setup/use information in `README.md`.

Claude should reconcile these documents when milestone work or reviewed Codex
work materially affects them.

## Reviewing Codex work

Codex development normally arrives as:

```text
Codex task branch
+
docs/handoffs/<task-name>.md
+
pull request into main
```

When asked to review a Codex pull request:

1. Read the Codex handoff first.
2. Review the actual PR diff.
3. Treat the code and diff as authoritative; the handoff is supporting context.
4. Check:
   - correctness
   - architecture compatibility
   - maintainability
   - regressions
   - tests and verification
   - assumptions
   - impact on canonical documentation
5. Do not assume the handoff is correct merely because Codex wrote it.

Claude may review the PR while currently checked out elsewhere.

If no code changes are necessary, report whether the PR is ready for user
approval.

### Fixing a Codex pull request

If a Codex PR requires small integration fixes:

- Use the existing Codex task branch.
- Do not create a replacement branch.
- Do not create a replacement PR.
- Make the fixes directly on the same PR branch.
- Commit the fixes.
- Push the same branch.
- The existing pull request should update automatically.

Example:

```text
experiment/frontend-redesign
        ↓
Codex opens PR
        ↓
Claude reviews
        ↓
Claude commits fixes to experiment/frontend-redesign
        ↓
same PR updates
```

If `main` changed while Codex was working and the PR now conflicts:

- Resolve the integration conflict on the Codex task branch.
- Verify the combined result.
- Push the resolution to the same branch.
- Keep using the same PR.

Do not merge after making fixes unless the user explicitly approves the merge.

### Large problems discovered during Codex review

If a Codex PR requires major redesign rather than small integration fixes:

Do not silently rewrite the entire feature.

Explain the architectural problem and recommend whether the work should:

- continue on the existing branch
- return to Codex
- be taken over by Claude
- be abandoned

Wait for the user's direction when the change would materially alter the
intended design.

## Pull request lifecycle

For both Claude and Codex work:

```text
branch
  ↓
implementation
  ↓
verification
  ↓
push
  ↓
pull request → main
  ↓
review/fixes on same branch
  ↓
user approval
  ↓
merge
  ↓
delete completed branch
```

A pull request represents the evolving state of its source branch.

Review fixes should normally update the existing branch and existing PR rather
than creating a new PR.

Final merge into `main` always requires explicit user approval.

After a successful merge, the completed task branch may be deleted.

## Codex handoffs

Codex handoffs live in:

```text
docs/handoffs/
```

A handoff is a structured receipt from Codex to Claude.

Expected sections include:

```text
What changed
Files/modules affected
Architectural or implementation decisions
Assumptions
New TODOs / limitations
Verification
```

When reviewing Codex work:

- read the handoff
- inspect the actual implementation
- reconcile anything important into canonical documentation if appropriate

Do not treat `docs/handoffs/` as a second authoritative documentation system.
Do not blindly copy handoff statements into canonical documentation.

After a Codex PR has been reviewed, merged, and its important information has
been reconciled, stale handoff files may be removed if appropriate.

Do not delete a handoff before its information has been reviewed and reconciled.

## Director Notes

`docs/DIRECTOR_NOTES.md` is a user-directed layer for informal project feedback,
observations, and possible future directions.

Neither Claude nor Codex owns it.

A Director Note is not automatically:

- a requirement
- a TODO
- roadmap work
- milestone scope
- approved implementation work

Claude must not silently promote a Director Note into formal project
documentation or implementation. Promotion requires an explicit user decision.

Use the repository-local `directors-note` skill when handling informal project
direction.

### Relationship between Director Notes and canonical documentation

The lifecycle is:

```text
informal user thought
        ↓
proposed Director Note
        ↓
user approval
        ↓
docs/DIRECTOR_NOTES.md
        ↓
discussion / exploration
        ↓
explicit user decision
        ↓
Claude promotes relevant decision into
SPEC / ARCHITECTURE / ROADMAP / TODO
```

Preserve uncertainty. For example:

```text
"Maybe the homepage should focus more on search."
```

must not become:

```text
"Requirement: Redesign homepage around search."
```

unless the user explicitly makes that decision.

## Stories register

`docs/STORIES.md` tracks the visual stories: every story, where it appears, whether it
has a share image, the order they are posted to social media (added 2026-11-12), and — for stories that have been reviewed — the sources it reads,
how current and how complete they were, known issues and undecided ideas.

It is a sanctioned addition alongside the canonical documents, approved by the user on
2026-11-03. It answers only "what is the state of each story?" and does not replace them:

- Decisions about how stories are built still go to `ARCHITECTURE.md`.
- Open, actionable story work still goes to `TODO.md`.
- What shipped still goes to `CHANGELOG.md`.

The register is generated. Edit `web/lib/storyRegister.ts`, then run
`cd web && npm run stories:register`; a test fails if the two disagree. Never edit
`docs/STORIES.md` by hand. A hook in `.claude/settings.json` refuses the edit (ARCHITECTURE #574).

Update a story's entry when its sources are re-checked, when its data is refreshed or
replaced, or when a review finds an issue. Record dates as absolute dates. An "idea" in
the register is not approved work, the same rule as Director Notes: promoting one into
TODO, ROADMAP or a milestone needs an explicit user decision.

## Runbook

`docs/RUNBOOK.md` is how to operate the project week to week (the Friday refresh and
its alerts, hand downloads, publishing, check-live failures, Daniel's Law removals,
backups) and how to restore it on a new Mac. It is a sanctioned addition alongside the
canonical documents, approved by the user on 2026-11-29, and the one place operating
steps live: README links to it rather than repeating them.

- Why something is built a certain way still goes to `ARCHITECTURE.md`.
- Open work still goes to `TODO.md`; recurring chores stay in its Calendar, which is
  written from `config/calendar.yml` by `hip chores`.

Update it in the same change as anything it describes: a new alert, make target, hand
download, deploy step or restore step. Its restore section claims only what has been
rehearsed, and says plainly what has not.

## Product brief and design system

`docs/PRODUCT.md` (the product brief: audience, purpose, constraints, principles) and,
once a design system is set, `docs/DESIGN.md` are what Impeccable design work reads.
Sanctioned by the user on 2026-11-29 alongside the canonical documents. `SPEC.md` still
owns scope and wins where they differ; a change to the audience or purpose goes to the
SPEC first, then to PRODUCT.md. Neither file records approved work: that stays in TODO
and ROADMAP.

## Verification

Never claim that tests, builds, linting, type checking, or other verification
passed unless they were actually run.

Clearly report:

- passed
- failed
- skipped
- unavailable

Do not hide verification failures.
