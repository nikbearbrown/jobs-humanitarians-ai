#!/usr/bin/env python3
"""Apply reviewed exact SEC issuer joins. The source archive stays outside Git."""
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit
import json
import re
from match_public_org_ids import ROOT, dump, read

EVIDENCE = ROOT / "evidence/sec-issuer-identities"

def apply():
    summary = read(EVIDENCE / "summary.json")
    dated = summary["checked_on"]
    matches = read(EVIDENCE / "matches.json")
    assert summary["published_matches"] == len(matches)
    assert len({m["organization_id"] for m in matches}) == len(matches)
    assert len({m["cik"] for m in matches}) == len(matches)
    manifest = read(ROOT / "manifest.json")
    records = {p: read(ROOT / "records" / p) for p in manifest["paths"]}
    sources = read(ROOT / "sources.json")
    ids = {v["identifier"]:r.get("organization_id") for r in records.values()
           for v in r.get("external_ids", []) if v["scheme"] == "sec_cik"}

    for row in matches:
        oid, cik, accession, q = (row[k] for k in ("organization_id", "cik", "accession", "quarter"))
        assert re.fullmatch(r"[0-9]{10}", cik)
        assert re.fullmatch(r"[0-9]{10}-[0-9]{2}-[0-9]{6}", accession)
        assert re.fullmatch(r"[0-9]{4}Q[1-4]_d", q)
        assert re.fullmatch(r"[0-9a-f]{64}", row["quarter_sha256"])
        assert row["quarter_url"] == "https://www.sec.gov/files/structureddata/data/form-d-data-sets/" + q.lower() + ".zip"
        assert row["edgar_url"] == "https://data.sec.gov/submissions/CIK" + cik + ".json"
        assert ids.get(cik, oid) == oid
        path = f"organizations/companies/{oid}/record.json"
        rec = records[path]
        host = lambda url: urlsplit(url).hostname.removeprefix("www.")
        assert host(row["official_url"]) == host(rec["website_url"]["value"])
        assert rec["legal_name"]["value"] in (None, row["legal_name"])
        issue_sid = "sec-form-d-" + q.lower().replace("_", "-")
        edgar_sid = "sec-edgar-issuer-" + cik
        official_sid = "sec-company-identity-" + oid
        sources[issue_sid] = dict(title=f"SEC {q} Form D data set", url=row["quarter_url"], source_type="government_dataset",
                                  checked_on=dated, reuse="Named primary-issuer legal name and CIK only. No contacts or funding data.")
        sources[edgar_sid] = dict(title=f"SEC EDGAR submissions, issuer CIK {cik}", url=row["edgar_url"], source_type="government_dataset",
                                  checked_on=dated, reuse="Issuer name and CIK only.")
        sources[official_sid] = dict(title=f"{rec['display_name']['value']} official company identity", url=row["official_url"],
                                    source_type="official_organization_page", checked_on=dated,
                                    reuse="Company-stated legal name only; no source prose reused.")
        evidence = [dict(source_id=issue_sid, locator=f"ISSUERS.tsv, accession {accession}; IS_PRIMARYISSUER_FLAG YES, ENTITYNAME and CIK"),
                    dict(source_id=edgar_sid, locator="Current issuer name and CIK in EDGAR submissions metadata"),
                    dict(source_id=official_sid, locator="Matching full legal name on the company's own website")]
        rec["legal_name"] = dict(value=row["legal_name"], evidence=evidence, review_status="source_checked",
                                 as_of=dated, verification=dict(as_of=dated, authority="SEC EDGAR and official company website",
                                 method="Primary issuer row joined on full accession; current legal name and issuer CIK corroborated."))
        ext = [e for e in rec["external_ids"] if e["scheme"] == "sec_cik"]
        assert not ext or len(ext) == 1 and ext[0]["identifier"] == cik
        if not ext:
            rec["external_ids"].append(dict(scheme="sec_cik", identifier=cik, jurisdiction="US",
                                            evidence=evidence, review_status="source_checked"))
        rec["value_status"].update(legal_name="populated", external_ids="populated")
        dump(ROOT / "records" / path, rec)

    coverage = defaultdict(Counter)
    for r in records.values():
        t = (r.get("organization_type") or r["record_type"]).replace("_", "-")
        for field,status in r["value_status"].items():
            coverage[t,field][status] += 1
    dump(ROOT / "coverage.json", {t:{f:dict(c) for (k,f),c in sorted(coverage.items()) if k==t} for t in sorted(manifest["records_by_type"])})
    dump(ROOT / "sources.json", dict(sorted(sources.items())))
    dump(ROOT / "manifest.json", {**manifest,"source_count":len(sources)})
    (ROOT / "records.jsonl").write_text("".join(json.dumps(records[p],ensure_ascii=False,separators=(",",":"))+"\n" for p in sorted(records)))
    print(f"{len(matches)} existing company records enriched.")

if __name__ == "__main__":
    apply()
