# AI exposure evidence

Two measures are provided separately. Neither is a forecast of layoffs, a share of hours automated, proof of employer adoption, or a judgment about an individual worker.

| Source | What it measures | Coverage in this dataset |
| --- | --- | --- |
| [Anthropic Economic Index, March 27, 2025](https://www.anthropic.com/research/anthropic-economic-index-insights-from-claude-sonnet-3-7) | Task prevalence in the release's sampled Claude.ai usage, plus how people interacted with Claude in the sample where the interaction split is available. | 1,906 exact occupation-task matches across 519 O*NET occupations; 1,275 task observations have a published interaction split. |
| [Microsoft Working with AI, data v1.1](https://github.com/microsoft/working-with-ai/tree/550c00c9d1b054ac78b87da3a26165bace334779) | AI applicability derived from US Bing Copilot conversations from January through September 2024, using user goals, AI actions, completion, scope, and occupation work-activity weights. | 773 detailed 2018 SOC groups linked as group-level context to 916 O*NET occupations. |

## Files

- [Occupation index](evidence/ai-exposure/occupation-index.json): lookup by exact O*NET-SOC code, with canonical record path, Claude coverage counts, and a separate Microsoft group link.
- [Claude task observations](evidence/ai-exposure/anthropic-task-observations.jsonl): join to the O*NET task sidecars on the pair of occupation code and task ID. The percentage is prevalence within Anthropic's release dataset, not the percent of workers using AI. Mode shares retain Anthropic's original fractions and filtered share; fully filtered modes are null, not zero.
- [Microsoft group scores](evidence/ai-exposure/microsoft-soc-applicability.jsonl): join only via the detailed six-digit 2018 SOC group. The index does not attach the group's score to any child role as a role-level estimate.
- [Pinned sources, hashes and coverage](evidence/ai-exposure/summary.json).

An exact Claude match requires agreement on occupation code, task ID and task statement with the release's own O*NET crosswalk. Only case, equivalent Unicode composition and whitespace are normalized. Shared statements and changed crosswalks are not guessed. Of the 18,838 O*NET task rows, 15,367 had no published exact-string observation and 1,565 did not resolve to a unique, matching occupation/task pair. Neither counts as zero exposure. We do not sum task usage shares into an occupation score or blend the two sources.

For example, Graphic Designers have Claude usage observations for 9 of their 19 O*NET task statements. That is **match coverage**, not the share of graphic design AI can do. Software Developers have no exact Claude matches under this pass's strict rules, even though Microsoft publishes separate group context. A later pass can review the task-crosswalk misses or add a newer dated Claude layer without erasing this snapshot.

## Attribution and scope

Contains adapted aggregate data from the **Anthropic Economic Index**, Claude 3.7 Sonnet release (March 27, 2025), and **Kiran Tomlinson, Sonia Jaffe, Will Wang, Scott Counts, and Siddharth Suri**, [*Working with AI: Measuring the Applicability of Generative AI to Occupations*](https://arxiv.org/abs/2507.07935v7), NeurIPS 2026, data v1.1. Both releases are used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes: selection, strict joins to the Jobs dataset, field renaming, and missingness metadata. The O*NET 31.0 task crosswalk remains separately attributed to USDOL/ETA. No publisher endorses this adaptation.

This public pass does not ingest licensed WRDS, Revelio, Lightcast or job-ad text. Employer-level evidence and layoff outcomes belong in separate, provenance-checked analysis. For a future benchmark, add Eloundou et al.'s task-capability labels as a third, separately dated measure, not a substitute for observed usage. This import does not alter the canonical entity records or deploy the live MCP server.
