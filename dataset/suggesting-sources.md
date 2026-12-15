# Suggest data or sources

Give this prompt and the dataset directory to a research tool. Suggestions are reviewed before any record changes.

> Read manifest.json, record.schema.json, coverage.json, and the records relevant to your assignment. Pick one entity family and a small batch of missing fields. Prefer primary sources: official company careers and ATS pages, business registries, archived O*NET releases, education catalogs, exam issuers, or licensing agencies. Wikipedia redirects and categories are discovery leads, not proof of equivalence. Verify the exact entity and field against the source.
>
> Return one JSON object per suggestion, one per line. Each object must have record_path (relative to dataset/records), field_path (such as facts.typical_entry_education), proposed_value (of the schema's type), source_url (direct URL), source_locator (section, row, or identifier), checked_on (YYYY-MM-DD), support (one sentence explaining what the source actually establishes), and limits (scope or uncertainty). If you find only a lead, set proposed_value to null and explain what still needs verification. Never interpret a missing value as absence. Do not overwrite data or publish changes.
>
> For organizations, distinguish common name, legal entity, and employer; separate careers pages and ATS boards from individual posting URLs. Do not infer an opening, headcount, or sponsorship from an SEC record or careers homepage. Keep skills, knowledge, abilities and experience distinct. Include no personal information, credentials, or private résumé data.

For a new entity, use the relevant blank template and provide primary identity evidence and a suggested relative path. Send the suggestions for review before editing published records.
