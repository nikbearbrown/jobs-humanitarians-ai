# Jobs MCP public research dataset

This is the starting point for tool-assisted research, not a live job feed or a production MCP deployment. Start with [records.jsonl](records.jsonl) for bulk review or [records/](records/) to inspect one JSON record. Every applicable data field is present, even when it has no verified value.

| File | Use |
| --- | --- |
| [manifest.json](manifest.json) | Record paths, counts by type and snapshot date |
| [record.schema.json](record.schema.json) | Validate the public record shape |
| [templates/](templates/) | Blank records for each type; retain all keys |
| [coverage.json](coverage.json) | Find fields with the largest research gaps |
| [sources.json](sources.json) | Resolve an evidence source ID to its URL and reuse terms |
| [suggesting-sources.md](suggesting-sources.md) | Copyable instructions for research tools |

Open [Boston Dynamics](records/organizations/companies/boston-dynamics/record.json), [Agricultural Engineers](records/occupations/agricultural-engineers/record.json), or [Programming](records/skills/programming/record.json) to see the organization, occupation and skill shapes. [MassRobotics](records/organizations/nonprofits/massrobotics/record.json) has a separate [nonprofit extension](records/organizations/nonprofits/massrobotics/nonprofit.json). Roles live under the occupation supported by evidence; the link describes the cited classification, not a universal rule.

For each field, **populated** means this snapshot contains source-checked evidence; **unknown** means the snapshot has no verified value; **not_researched** means the field is available for a future pass. Neither empty status means “none.” A careers page is a route to search, not evidence of an opening. No live job listings, résumés, private notes, candidate-only matches, or synthetic data are included. Organizations include a sourced Research Jobs import of academic units, research labs, institutes and healthcare organizations. See the [import audit and field decisions](research-jobs-import.md). An organization record does not establish that the organization is a legal employer.

## Occupation evidence

The [O*NET 31.0 occupation pass](onet-occupation-pass.md) adds task statements and links to per-occupation skill, knowledge, ability, education and experience evidence. Use its [index](evidence/onet-31.0/index.json) for source tables and coverage.

## AI exposure evidence

The [AI exposure pass](ai-exposure-pass.md) links observed Claude task use, Microsoft SOC-group applicability, and the historical GPTs are GPTs capability benchmark. The measures stay separate.

## Work lexicon crosswalk

The [Work Lexicon pass](work-lexicon-pass.md) adds checked links to canonical lexicon IDs and profiles from primary sources. The [crosswalk JSONL](evidence/work-lexicon/crosswalk.jsonl) is separate from unverified candidates.

## Organization identifiers

The [ROR and IPEDS identity pass](organization-identity-pass.md) links exact organizations and reporting campuses without borrowing parent IDs. See the [checked identity crosswalk](evidence/organization-identities/matches.json).

## Startup directory

The [Startup Jobs pass](startup-directory-pass.md) adds reviewed company identities and direct careers navigation. It is not a vacancy feed.

## SEC issuer identities and startup screening

See [verified issuer identities](sec-issuer-identity-pass.md) and the [five-year startup and funding screening policy](startup-screening-policy.md).

## Source attribution

Includes information from the [O*NET® 31.0 Database](https://www.onetcenter.org/db_releases.html) by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Humanitarians AI selected fields, assigned slugs, wrapped source information in JSON, and added some independently sourced records and summaries. USDOL/ETA has not approved, endorsed, or tested these changes. O*NET® is a trademark of USDOL/ETA. See [O*NET database license and exceptions](https://www.onetcenter.org/license_db.html). This snapshot uses 31.0, not the latest release. Other sources are cited per field; short factual summaries are not copies of whole pages or media.

Run the consistency check from the repository root: `python3 scripts/check_public_dataset.py` (requires the repository's Python requirements).
