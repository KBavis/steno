# Systems

What Steno knows about each real system it's used on. **Git ignores everything in this folder except this page,** so none of it reaches the public repository.

Onboarding creates one folder per system from the blank templates:

```
systems/
  blocked-words.txt   names that must never appear in a commit
  <system>/
    settings.md       how to run checks, risky areas, what agents must not touch
    context/          domain, architecture, rules, history
    records/          one per change: the plan, the proof, and the reasons
    evals/            tasks and results for this system
    repos/            the system's repositories, cloned here
```

- Never add a file from here with `git add --force`.
- Never write passwords or keys here.
- Git doesn't back this folder up. Deleting it, or running `git clean -x`, loses it for good.
