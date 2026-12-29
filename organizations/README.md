# Organizations

What Steno knows about each real organization it's used in. **Git ignores everything in this folder except this page,** so none of it reaches the public repository.

The four pillars belong to the whole organization, not to one repository. Onboarding creates this from the blank templates:

```
organizations/
  blocked-words.txt       names that must never appear in a commit
  <organization>/
    CLAUDE.md             the one-page summary, loaded in every session here
    settings.md           each repository's checks, risky areas, what agents must not touch
    gaps.md               what's still missing, and who could fill it
    domain/               the business, its words, and how things work today
    architecture/         what exists, how it connects, and what the data means
    rules/                what every change must respect
    history/
      projects/
        <project>/
          overview.md     the goal, the status, and links to its tickets
          decisions/      what was decided for this project, and why
          changes/        one record per piece of work
      decisions/          decisions that reach beyond one project
      incidents/          what happened, the cause, and the fix
      changes/            work that isn't part of a project
    evals/                tasks and results
    repos/                all the organization's repositories, side by side
```

Start with one file per folder, and split it only when it gets hard to read.

- Never add a file from here with `git add --force`.
- Never write passwords or keys here.
- Git doesn't back this folder up. Deleting it, or running `git clean -x`, loses it for good.
