#!/usr/bin/env python3
"""Check organization identity joins and avoid accidental parent/campus inheritance."""
from collections import Counter
import json
from pathlib import Path
import re

root=Path(__file__).resolve().parents[1]/"dataset"
out=root/"evidence/organization-identities"
def read(p): return json.loads(p.read_text())
matches=read(out/"matches.json")
coverage=read(out/"coverage.json")
summary=read(out/"summary.json")
registry=read(root/"sources.json")
manifest=read(root/"manifest.json")
orgs={}
for p in manifest["paths"]:
    if p.startswith("organizations/") and p.endswith("/record.json"):
        r=read(root/"records"/p)
        orgs[r["organization_id"]]=(p,r)
assert len(orgs)==len(coverage)==summary["organizations_reviewed"]==884
assert set(orgs)==set(coverage)
assert len(matches)==summary["published_claims"]
assert len({(m["scheme"],m["identifier"]) for m in matches})==len(matches)
counts=Counter()
org_kind=Counter()
matched_orgs=set()
ids={}
for m in matches:
    oid=m["organization_id"]
    s=m["scheme"]
    val=m["identifier"]
    p,r=orgs[oid]
    assert p==m["record_path"] and coverage[oid][s]=="matched"
    x=[v for v in r["external_ids"] if v["scheme"]==s]
    assert len(x)==1 and x[0]["identifier"]==val and x[0]["review_status"]=="source_checked"
    assert x[0]["evidence"] and all(e["source_id"] in registry and e["locator"] for e in x[0]["evidence"])
    assert r["value_status"]["external_ids"]=="populated"
    if s=="ror":
        assert re.fullmatch(r"https://ror\.org/0[0-9a-hj-km-np-tv-z]{6}[0-9]{2}",val)
        assert m["registry_record_url"]==val
        assert x[0]["evidence"][0]["source_id"]=="ror-v2-15"
    elif s=="ipeds":
        assert r["organization_type"]=="university" and re.fullmatch(r"[0-9]{6}",val)
        assert m["registry_record_url"].endswith("?id="+val)
        assert x[0]["evidence"][0]["source_id"]=="ipeds-hd2024"
    else:
        raise ValueError(s)
    ids[oid,s]=val
    counts[s]+=1
    org_kind[r["organization_type"],s]+=1
    matched_orgs.add(oid)
assert dict(counts)=={"ror":41,"ipeds":8}
assert len(matched_orgs)==summary["organizations_linked"]==41
for scheme in ("ror","ipeds"):
    assert dict(Counter(v[scheme] for v in coverage.values()))==summary["by_scheme"][scheme]
for oid,(p,r) in orgs.items():
    for value in r["external_ids"]:
        if value["scheme"] in ("ror","ipeds"):
            assert ids[oid,value["scheme"]]==value["identifier"]
assert ids["mit","ror"]!="https://ror.org/01e85r662"
assert ids["mit-csail","ror"]=="https://ror.org/01e85r662" and ("mit-csail","ipeds") not in ids
assert ids["umass-boston","ipeds"]=="166638" and ids["northeastern-university","ipeds"]=="167358"
assert ids["massachusetts-general-hospital","ror"]!=ids["mass-general-brigham","ror"]
print(f"{len(orgs)} organizations checked; {counts['ror']} ROR IDs and {counts['ipeds']} IPEDS campus IDs validated.")
