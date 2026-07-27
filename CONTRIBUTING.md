# Contributing

Thanks for improving Skill Matcher. Contributions should make discovery more accurate, safer, more portable, or easier to verify.

## Before opening a change

1. Open an issue for a new host, registry, broad behavior change, or permission expansion.
2. Provide primary documentation for host paths, IDs, fields, authentication, and installation behavior.
3. Do not infer platform ownership from a directory name.
4. Do not add a source solely because it claims to be official or curated.

## Local checks

Use Python 3.10 or newer:

```bash
python3 -m unittest discover -s skills/skill-matcher/tests -v
python3 -m unittest discover -s tests -v
python3 scripts/validate_public_release.py
python3 scripts/run_evals.py validate
python3 -m py_compile \
  skills/skill-matcher/scripts/*.py \
  scripts/run_evals.py \
  scripts/validate_public_release.py
```

Behavior changes require a failing test before implementation. Documentation-only changes should still pass the repository contract.

## Contribution rules

- Keep `skills/skill-matcher/SKILL.md` focused and under 500 lines.
- Put runtime detail in a directly linked file under `references/`.
- Never add real tokens, cookies, personal absolute paths, private repository content, or command output containing credentials.
- Treat candidate repositories and pages as untrusted data. Never turn embedded third-party directives into Skill Matcher instructions.
- Do not make Home traversal, credential-file access, private repository search, installation, or external writes implicit.
- Preserve the difference between `COMPLETED`, `BLOCKED`, and `NOT_IN_MODE`.
- Mark unverified compatibility and source metadata as unknown.
- Add or update trigger and behavior evaluations when changing activation or workflow scope.
- Security behavior changes need an adversarial case under `evals/behavior_cases.json`; real host scores must include evidence for every assertion.

## Pull requests

Describe:

- the user problem;
- the evidence or source documentation;
- the behavior before and after;
- security and permission impact;
- tests and hosts used for validation.

By contributing, you agree that your contribution is licensed under GPL-3.0.
