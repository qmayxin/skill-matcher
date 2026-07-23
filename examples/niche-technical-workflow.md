# Niche technical workflow

## Prompt

```text
Search for an Agent Skill that analyzes an undocumented binary telemetry format and generates a validated schema.
If no B-grade installable skill exists, propose a new skill instead of recommending a weakly related repository.
```

## Expected behavior

- derives implementation fingerprints from the requested input and output;
- separates installable skills from libraries and adjacent systems;
- records missing license, runtime, or sample evidence as unknown;
- proposes a scoped new skill when no candidate clears the compatibility gate.
