# Jobs MCP reference expansion · 2026-12-12

**Internal data release.** Read the [paired profile index](examples.md) for Markdown and JSON, or the [machine manifest](../manifests/reference-expansion-2026-12-12.json) for exact counts, source hashes, code lookups, and table definitions. The live MCP server is not changed by this import.

| Layer | Added | How to use it |
|---|---:|---|
| Occupations | 1,015 | Brings the catalog to 1,016 O*NET-SOC occupation definitions. Not every occupation has every rating. |
| Skills, knowledge, abilities | 117 | 34 skills, 32 knowledge areas, and 51 abilities. The source release has 120 descriptors; three already had pages. |
| Course-track role candidates | 113 | One page per unresolved title. UX Engineer already had a sourced example; the import leaves that page untouched. |
| Company research leads | 139 | 94 names from the MassRobotics resident directory and 45 selected SEC registrants. These are seeds for deeper profiles, not verified hiring organizations. |

## Reading the evidence

- An occupation page links a companion `onet-evidence.json`. Each array row starts with the source table name; the remaining columns follow `onet_layouts` in the manifest. The occupation code is stored once on the companion file.
- Alternate and reported job titles are source observations, not unique roles, placement decisions or employer vacancies. Course-track candidates link to occupations as suggestions. They have no independent SOC code or assigned occupational parent.
- Ratings are occupation-level and kept in the original source units. `IM` is importance and `LV` is level; consult the manifest for their separate ranges. `n/a` and suppressed or not-relevant flags are preserved. Never read missing or suppressed values as zero, and do not report these values as percentages. Software examples are not measured individual proficiency.
- The [SEC index](../sources/sec-edgar-identity-index.json) preserves 10,338 security/exchange associations across 7,953 CIKs. It includes funds, nonoperating entities, and multiple securities per filer. Only the selected research leads have company pages. CIK does not establish a legal employer, job site, headcount, sponsorship, or open jobs. Directory membership likewise does not establish current hiring, location, or company size.
- This batch adds no posting-based hiring counts. Such a count needs dated observations from exact listing URLs and a deduplication rule.

## Source and replay

This data includes the [O*NET 31.0 Database](https://www.onetcenter.org/database.html) by the [U.S. Department of Labor, Employment and Training Administration](https://www.dol.gov/agencies/eta), used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O*NET® is a trademark of USDOL/ETA. Humanitarians AI grouped rows, added links and profile wrappers, and joined identifiers; USDOL/ETA has not endorsed these changes. Occupational and descriptor text is reproduced from the cited release except where existing profiles already paraphrased it.

[SEC EDGAR data documentation](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data) · [MassRobotics resident startup directory](https://www.massrobotics.org/startups/massrobotics-resident-startups/)

Rebuild human pages from committed JSON: `python3 scripts/build.py`. Validate without modifying pages: `python3 scripts/build.py --check`; run `python3 -m unittest discover -s tests -q`. The importer takes the official O*NET ZIP, as-retrieved SEC JSON, the extracted public directory name/link pairs, and the existing local course-track crosswalk. Check source hashes against the manifest before replaying a release. Only the needed mapping fields are carried into the role records.
