# Contributing to @@DISPLAY@@

Thanks for helping. Small, focused pull requests are easiest to review.

## The no-stress promise

Nobody is graded here. A typo fix, a clearer sentence, a new test case or a half-formed idea in an issue all count as real contributions. If you are unsure, open the issue anyway and we will work it out together. Questions are welcome, and so are first-timers.

## Setup

Use Python 3.8+ and keep compatibility with the CI matrix. There are no runtime packages to install.

```bash
python3 -I tools/build.py
python3 -I tools/build.py --check
python3 -I -W error -m unittest discover -s tests
```

On Windows, use `py -3 -I` in place of `python3 -I`.

## Where things live

- `skills/@@NAME@@/` contains the skill, CLI, evidence rubric and references.
- `product.json` holds the display name, facts, evidence and diagram content.
- `docs/README.en.md.in` and `docs/README.ar.md.in` are the README sources. `tools/templates/` holds the community templates.
- Run the build after editing a source. It generates the READMEs, manifests, adapters, vendor copies, diagrams and community files.

## Rules

1. Use the standard library. Keep shipped scripts offline and read-only.
2. Every new check or rule gets a test that triggers it and a test that shows it does not fire on valid input.
3. Keep the facts and evidence ledger in sync with the code and tests.
4. Examples use fictional names, never a real company, person or project.
5. Keep `SKILL.md` under 500 lines; put detail in `references/`.
6. Windows: use `py -3` in docs next to `python3`, and keep console output readable on cp1252 consoles.

## Reporting problems

Use the issue templates. For security problems read `SECURITY.md` instead.
