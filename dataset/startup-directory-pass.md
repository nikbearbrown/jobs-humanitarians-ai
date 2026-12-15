# Startup directory pass

Reviewed all 158 candidates in the [pinned Startup Jobs directory](https://github.com/nikbearbrown/startup-jobs/blob/10277b848a951c7cf48cac1508a5b7435bfffdab/data/companies.json). Published **145 company identities** and **81 careers routes**. No individual job listings or current vacancies were verified or imported.

- A company needed a previously reviewed directory entry and a reachable official website that corroborated its name. Existing records were checked for matching names, site hosts, and IDs. Six identities could not be reconfirmed, six were held under source restrictions, and one had not been reviewed.
- A route needed exact navigation from the same company's official site to a reachable destination. Links on a known ATS host were classified separately from company pages. A route is not evidence that an employer is hiring, nor does it establish a legal employer, hiring geography, or sponsorship.
- The pinned registry checks ran again before release. [Commonwealth Fusion Systems](records/organizations/companies/commonwealth-fusion-systems/record.json) and [Form Energy](records/organizations/companies/form-energy/record.json) added exact name-and-site ROR matches; no IPEDS identifiers were attributed to companies. No other organization records were changed.
- No external directory profile prose, job text, staff contacts, assumed headquarters, inferred founding dates, or eligibility fields were imported.

The [summary](evidence/startup-directory/summary.json), [per-row decisions](evidence/startup-directory/decisions.json), and [site-check receipts](evidence/startup-directory/site-checks.json) show what was reviewed and withheld. Those files document decisions rather than serve candidate claims. The dataset now has 2,205 records including 1,029 organizations. The live MCP server was not changed.

To reproduce the snapshot, use the pinned Startup Jobs checkout with `python3 scripts/import_public_startups.py <checkout>` and rerun the pinned ROR/IPEDS matcher. The URL checker is separate because public pages change over time.
