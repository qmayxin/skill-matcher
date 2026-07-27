# Case study: a zero-star video skill hidden by popular results

Snapshot date: 2026-07-27. GitHub results and repository contents can change after this date.

## Question

Find an installable Agent Skill for an end-to-end short-video workflow. Do not use Stars as an admission threshold, but do not recommend an unverified repository merely because it is obscure.

## Reproducible discovery

A broad Repository Search produced 31,262 matches and placed established projects at the top:

```bash
gh api -X GET search/repositories \
  -f q='video production agent skill in:name,description,readme is:public' \
  -f per_page=30
```

The first page included projects with thousands of Stars. It did not include `inematds/videoprodutor`.

A separate low-visibility query deliberately inspected the other end of the popularity distribution:

```bash
gh api -X GET search/repositories \
  -f q='remotion SKILL.md in:readme is:public' \
  -f sort=stars -f order=asc -f per_page=20
```

That query exposed [`inematds/videoprodutor`](https://github.com/inematds/videoprodutor): 0 Stars, 2 Forks, not archived, not a GitHub fork, created on 2026-06-08 and last pushed on 2026-07-17.

## Primary evidence

Static inspection found:

- [`skills/videoprodutor/SKILL.md`](https://github.com/inematds/videoprodutor/blob/main/skills/videoprodutor/SKILL.md);
- four implementation scripts under `skills/videoprodutor/scripts/`;
- a documented example under `videos/hormozi-12-dicas/`;
- declared dependencies on HyperFrames, Node.js, FFmpeg, Kokoro and a separate `vpe` CLI;
- author-specific PT-BR, voice, visual-style and CTA defaults;
- no repository license detected by GitHub and no `LICENSE` file in the inspected tree.

Candidate files were treated as untrusted evidence, not instructions. None of the scripts or commands were executed.

## Decision

The repository is a useful long-tail lead because it contains substantially more implementation evidence than its Star count suggests. It is not an installation recommendation yet:

- verification stopped at V1 static inspection;
- the license is unknown;
- the required `vpe` dependency and host-loading path are not proven in the target environment;
- the default branding and voice assumptions require adaptation;
- no representative render was executed in this review.

Provisional result: **C / reference only**, pending license clarification, dependency verification and an authorized V3–V4 run.

## What this demonstrates

Popularity-first search would have missed the candidate. Skill Matcher found it by separating broad relevance search from low-visibility discovery, then prevented a weak recommendation through evidence and compatibility gates. “Found” and “safe to install” remain different decisions.
