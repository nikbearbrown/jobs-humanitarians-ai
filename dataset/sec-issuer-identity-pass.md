# SEC issuer identity pass

Scanned **568,707 local Form D filing records** (2014 Q1 to 2025 Q3) against **146 company records already in the dataset**. Name screening yielded **126 filings across 44 companies**. All 126 leads matched primary issuer rows in the SEC's [Form D Data Sets](https://www.sec.gov/data-research/sec-markets-data/form-d-data-sets).

**24 existing companies** received legal names and SEC issuer CIKs. Each published match required one unambiguous CIK in the SEC primary-issuer rows, the same name and CIK in current EDGAR submissions metadata, and the full legal name displayed on the company's own website. The other 20 remain unfilled because that last link was not confirmed. A company with no name match does not necessarily lack a filing.

The join uses the **full accession number** for the filing and reads the actual **CIK column** from the primary issuer row. The number at the start of the accession can identify a different submitter. See the [SEC's EDGAR data guide](https://www.sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data).

[Published matches](evidence/sec-issuer-identities/matches.json) include the original accession, archive hash, official company page and EDGAR record. See the [counts](evidence/sec-issuer-identities/summary.json). Only legal names and CIKs were imported, not raw filing rows, personal contacts, funding amounts, or hiring predictions. No organizations or recruiting links were added. The live MCP server was not changed.

Reapply the checked claims with `python3 scripts/import_sec_identities.py`.
