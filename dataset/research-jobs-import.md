# Research Jobs organization import

Source: [Research Jobs at 858f252](https://github.com/nikbearbrown/research-jobs/tree/858f252a7d7d34b2d424a781d81a124617bf26cf). The [machine-readable import audit](research-jobs-import.json) records the census and decisions for all 665 discovery targets, plus the reconciliation of 7,003 directory rows. The source repository's lab headline is not the number of distinct importable organizations.

## What went in

- 405 organization records from checked, completed discovery targets.
- 453 named labs with a distinct team page recorded in the source and no collision under the import rules.
- 19 institutions confirmed through official sites, including universities and healthcare organizations.
- 99 recruiting routes added, including the independently checked MIT CSAIL instructions. The other 98 are carried forward from the directory as routes, not independently verified live, and do not imply a current opening or establish the employer.

The source pin is the authority for imported identity candidates that met the checks. It is not a new crawl of every site. Only name, organization type, supported host and website/recruiting links are carried over. We did not reproduce personal contact fields, names from the PI column, notes, unpublished sourcing, salaries, headcounts, legal-employer guesses or sponsorship estimates. Official lab names may include eponyms.

Partial or unverified targets, directory pages, ambiguous cases, unnamed faculty rows, and core facilities were not promoted into organizations. A distinct name and team page are necessary for this lab import, not a guarantee that the site is live or the lab hires directly. The audit distinguishes included and deferred rows, without reproducing the person-level data.

## Format decisions

- **Academic unit** distinguishes a department, school, college, faculty or division from the university. **Healthcare organization** distinguishes a hospital, health system or specialty provider from a hosted research institute. Both have full templates. Labs and research institutes retain their existing types.
- A supported host ID is an organizational relationship, not a legal-employer or sponsorship claim. Joint institutes and cross-appointed groups should eventually use a typed, sourced list of affiliations (host, partner, or legal employer), scoped and dated. Do not set one host for a joint entity merely because it appears in a listing.
- Keep roster-based lab size separate from employee headcount. A future membership observation should include count, date, roster link, roles counted, and exclusions. Leave employee_count unknown when only a roster is available.
- Consider a separate core-facility subtype only for confirmed operating units. Keep fellowships, programs, databases, search tools, and job boards separately typed rather than treating their URLs as organizations. Add explicit route types for lab join instructions, funded fellowships and student application pages before carrying those over in bulk.
