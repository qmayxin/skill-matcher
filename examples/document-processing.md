# Document processing

## Prompt

```text
Find a skill that can create and edit DOCX files with comments, tracked changes, and formatting preservation.
Use standard mode. Check local skills first, compare the top three verified candidates, and do not install anything.
```

## Expected behavior

- selects `standard`;
- checks local inventory before external discovery;
- distinguishes document guidance from executable DOCX tooling;
- verifies dependencies and host compatibility;
- reports external sources not required by the selected mode as `NOT_IN_MODE`.
