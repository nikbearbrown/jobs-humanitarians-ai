# Irreducibly Human Work Lexicon pass

We examined all **3,754 canonical entries** at [lexicon commit 5a2b44d](https://github.com/nikbearbrown/irreducibly-human-work-lexicon/tree/5a2b44df6f3af543a7c924d27aefd58047a5009f). This is a count of concepts, not completed profiles or independently verified skills. The lexicon's broad skills grouping includes tools, languages, methods, libraries, frameworks, platforms and standards. Its literal `skill` kind accounts for **723** entries. See the [machine-readable summary](evidence/work-lexicon/summary.json) for all kinds.

## Checked additions

- **120 existing O*NET-backed records** now carry a stable Work Lexicon ID: 35 skills, 33 knowledge areas and 52 abilities. The element code, canonical name and family had to agree across the lexicon and the Jobs MCP's pinned O*NET release. No ratings or definitions were overwritten.
- **29 identities checked from primary sources**: 19 technologies (including existing Python), six applied skills, two knowledge areas and two certifications. This is **28 new canonical records** and one enriched existing profile. Examples: [Project management](records/skills/project-management/README.md), [Statistics](records/knowledge/statistics/README.md), [PostgreSQL](records/technologies/postgresql/README.md), [CAPM](records/certifications/certified-associate-in-project-management/README.md).
- **3,605 entries remain unlinked**, not rejected or confirmed absent. No draft definitions, Wikipedia prose, inferred synonym links, badge images, or unverified capabilities were transferred. No new abilities outside O*NET were added in this pass; proposed traits need a separate work-style vs. ability review.

The [crosswalk JSONL](evidence/work-lexicon/crosswalk.jsonl) records the canonical lexicon ID, Jobs MCP path, and the match basis. The [checked source table](evidence/work-lexicon/checked-sources.json) is limited to the independently sourced additions. Version control and design of experiments are represented as **applied skills**, with that distinction explicit in the crosswalk. PostgreSQL and SQL remain technologies, not evidence that someone can administer a database or write queries. Certifications hold issuer evidence, not a claim of proficiency or a statement that an employer requires the credential.

Next fill high-value skill and knowledge entries from primary sources, then verify credentials against issuer catalogs. Keep candidate links separate from checked records. The schema adds a typed `work_lexicon` external ID. This is a public research dataset change, not a live MCP deployment.

Reproduce from the pinned lexicon checkout: `python3 scripts/enrich_public_lexicon.py /path/to/irreducibly-human-work-lexicon`. Validate with `python3 scripts/check_public_lexicon.py`.
