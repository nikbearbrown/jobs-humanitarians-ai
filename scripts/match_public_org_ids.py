#!/usr/bin/env python3
"""Attach checked ROR v2.15 and IPEDS HD2024 identities; the archives stay outside Git."""
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import unicodedata
from urllib.parse import urlsplit
import zipfile

ROOT=Path(__file__).resolve().parents[1]/"dataset"
OUT=ROOT/"evidence/organization-identities"
PINS={
"ror":("7a7bf58d5ac18436ed98daf5da906913761d54869edf86d405e51966609dd133","v2.15-2026-10-20"),
"ipeds":("d98425c123d7c0e872aec6e83960dfb501884818bf17385c340790f3d1f28345","HD2024")}
ROR_SID="ror-v2-15"
IPEDS_SID="ipeds-hd2024"

def read(p): return json.loads(p.read_text())
def dump(p,d):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+"\n")
def name(s):
    s=unicodedata.normalize("NFKD",s).encode("ascii","ignore").decode().casefold()
    return "".join(c for c in s if c.isalnum())
def site(u):
    if not u: return None
    u=u.strip()
    if not u or u.startswith("-"): return None
    x=urlsplit(u if "://" in u else "https://"+u)
    if x.scheme not in ("https","http") or not x.hostname: return None
    p=re.sub(r"/index\.(html?|php)$","",x.path.rstrip("/"),flags=re.I)
    return x.hostname.casefold().removeprefix("www.").rstrip("."),p
def ror_names(r):
    return {name(x["value"]) for x in r.get("names",[]) if {"ror_display","label","alias"} & set(x["types"])}
def ror_sites(r):
    return {site(l["value"]) for l in r.get("links",[]) if l["type"]=="website"}-{None}
def label(r):
    return next(x["value"] for x in r["names"] if "ror_display" in x["types"])

TYPES={"academic_unit":{"education","facility"},"company":{"company"},
       "government_agency":{"government"},"healthcare_organization":{"healthcare","facility","nonprofit"},
       "lab":{"facility","education"},"nonprofit":{"nonprofit","other","facility"},
       "research_institute":{"facility","nonprofit","healthcare","education","other"},
       "university":{"education"}}

def main():
    rorfile,ipfile=map(Path,sys.argv[1:])
    for k,f in (("ror",rorfile),("ipeds",ipfile)):
        assert hashlib.sha256(f.read_bytes()).hexdigest()==PINS[k][0],f"Unexpected {k} archive"
    rules=read(OUT/"checked-name-variants.json")
    manifest=read(ROOT/"manifest.json")
    records={p:read(ROOT/"records"/p) for p in manifest["paths"]}
    orgs={r["organization_id"]:(p,r) for p,r in records.items() if r["record_type"]=="organization"}
    assert len(orgs)==884
    watches={site(r["website_url"]["value"]) for p,r in orgs.values()}-{None}
    ror_by_site=defaultdict(list)
    with zipfile.ZipFile(rorfile) as z:
        with z.open("v2.15-2026-10-20-ror-data.json") as f:
            raw=json.load(f)
            assert len(raw)==146716
            for row in raw:
                for s in ror_sites(row)&watches:
                    ror_by_site[s].append(row)
            del raw
    with zipfile.ZipFile(ipfile) as z:
        with io.TextIOWrapper(z.open("HD2024.csv"),encoding="utf-8-sig",newline="") as f:
            raw=list(csv.DictReader(f))
    assert len(raw)==6072
    ip_by_site=defaultdict(list)
    for r in raw:
        if (s:=site(r["WEBADDR"])) in watches:
            ip_by_site[s].append(r)
    del raw
    ror_active=lambda q: q["status"]=="active" and any(x["geonames_details"]["country_code"]=="US" for x in q["locations"])
    ip_active=lambda r: r["CYACTIVE"]=="1" and r["ACT"]=="A" and r["DEGGRANT"]=="1" and r["STABBR"]=="MA"
    choices={}
    used=defaultdict(set)
    status={}
    sources=read(ROOT/"sources.json")
    sources[ROR_SID]=dict(title="Research Organization Registry v2.15",url="https://zenodo.org/records/23500708",
        source_type="public_registry_snapshot",checked_on="2026-12-15",reuse="ROR release CC0 1.0. Identity and website comparison only; GeoNames location fields are not republished.")
    sources[IPEDS_SID]=dict(title="NCES IPEDS institutional directory (HD2024)",url="https://nces.ed.gov/ipeds/datacenter/data/HD2024.zip",
        source_type="government_dataset",checked_on="2026-12-15",reuse="Public U.S. government institutional directory. UNITID, reviewed name and website used; no individual contact information.")
    for oid,(p,r) in sorted(orgs.items()):
        t=r["organization_type"]
        n=name(r["display_name"]["value"])
        w=site(r["website_url"]["value"])
        rr=[q for q in ror_by_site[w] if ror_active(q) and TYPES[t]&set(q["types"])]
        rm=[q for q in rr if n in ror_names(q)]
        status[oid]={"ror":"not_established","ipeds":"out_of_scope" if t!="university" else "not_established"}
        existing={scheme:{x["identifier"] for x in r["external_ids"] if x["scheme"]==scheme}
                  for scheme in ("ror","ipeds")}
        def choose(scheme, ident, rec_label, basis, loc, registry_url):
            if existing[scheme] and existing[scheme]!={ident}:
                status[oid][scheme]="conflicting_existing_identifier"
                return
            used[(scheme,ident)].add(oid)
            choices[oid,scheme]={"organization_id":oid,"record_path":p,"scheme":scheme,"identifier":ident,
                "source_name":rec_label,"basis":basis,"locator":loc,"registry_record_url":registry_url}
        if oid in rules["ror"]:
            target=rules["ror"][oid][0]
            row=[q for q in rr if q["id"]==target]
            assert len(row)==1 and not rm,oid
            q=row[0]
            choose("ror",q["id"],label(q),"checked_name_variant_and_exact_site",f'ROR v2.15: {q["id"]}; checked names and exact official website',q["id"])
        elif len(rm)==1:
            q=rm[0]
            choose("ror",q["id"],label(q),"exact_registry_name_and_site",f'ROR v2.15: {q["id"]}; matching name or alias and exact official website',q["id"])
        elif len(rm)>1:
            status[oid]["ror"]="ambiguous"
        if t!="university": continue
        ii=[q for q in ip_by_site[w] if ip_active(q)]
        im=[q for q in ii if n in {name(q["INSTNM"]),*(name(v) for v in q["IALIAS"].split("|"))}]
        q=None
        tag=None
        if oid in rules["ipeds"]:
            target=rules["ipeds"][oid][0]
            pick=[q for q in ii if q["UNITID"]==target]
            assert len(pick)==1 and not im,oid
            q=pick[0]
            tag="checked_campus_name_variant_and_exact_site"
        elif len(im)==1:
            q=im[0]
            tag="exact_institution_name_and_site"
        elif len(im)>1:
            status[oid]["ipeds"]="ambiguous"
        if q is not None:
            choose("ipeds",q["UNITID"],q["INSTNM"],tag,
                   f'HD2024.csv UNITID {q["UNITID"]}: active degree-granting institution and matching website',
                   "https://nces.ed.gov/collegenavigator/?id="+q["UNITID"])

    rows=[]
    for (oid,scheme),x in sorted(choices.items()):
        sid=ROR_SID if scheme=="ror" else IPEDS_SID
        if len(used[(scheme,x["identifier"])])>1:
            status[oid][scheme]="shared_registry_identity_needs_resolution"
            continue
        record=orgs[oid][1]
        ev=[{"source_id":sid,"locator":x["locator"]}]
        if oid in rules[scheme]:
            _,title,u,reason=rules[scheme][oid]
            src="org-id-check-"+oid
            sources[src]=dict(title=title,url=u,source_type="official_organization_page",checked_on="2026-12-15",
                              reuse="Official organization or campus name and website only.")
            ev.append({"source_id":src,"locator":reason})
            x["corroborating_official_url"]=u
        items=record["external_ids"]
        if not any(z["scheme"]==scheme for z in items):
            items.append(dict(scheme=scheme,identifier=x["identifier"],jurisdiction="US" if scheme=="ipeds" else None,
                              evidence=ev,review_status="source_checked"))
        record["value_status"]["external_ids"]="populated"
        status[oid][scheme]="matched"
        rows.append(x)

    schema=read(ROOT/"record.schema.json")
    for x in schema["$defs"].values():
        f=x["properties"].get("external_ids")
        o=x["properties"].get("record_type",{}).get("const")
        if f and o=="organization":
            k=f["items"]["properties"]["scheme"]["anyOf"][0]["enum"]
            if "ror" not in k: k.append("ror")
    save_coverage=defaultdict(Counter)
    types=Counter()
    changed={x["organization_id"] for x in rows}
    for p,r in sorted(records.items()):
        if r["record_type"]=="organization" and r["organization_id"] in changed:
            dump(ROOT/"records"/p,r)
        t=(r.get("organization_type") or r["record_type"]).replace("_","-")
        types[t]+=1
        for f,s in r["value_status"].items(): save_coverage[t,f][s]+=1
    dump(ROOT/"record.schema.json",schema)
    dump(ROOT/"sources.json",dict(sorted(sources.items())))
    dump(ROOT/"coverage.json",{t:{f:dict(c) for (k,f),c in sorted(save_coverage.items()) if k==t} for t in sorted(types)})
    dump(ROOT/"manifest.json",{**manifest,"source_count":len(sources)})
    with (ROOT/"records.jsonl").open("w") as f:
        for p in sorted(records):
            f.write(json.dumps(records[p],ensure_ascii=False,separators=(",",":"))+"\n")

    counts={k:dict(Counter(v[k] for v in status.values())) for k in ("ror","ipeds")}
    by_kind=defaultdict(Counter)
    for oid,s in status.items():
        for scheme,v in s.items():
            if v=="matched": by_kind[orgs[oid][1]["organization_type"]][scheme]+=1
    report={"organizations_reviewed":len(orgs),"organizations_linked":len(changed),
        "published_claims":len(rows),"by_scheme":counts,"matched_by_organization_type":{k:dict(v) for k,v in sorted(by_kind.items())},
        "sources":{k:{"archive_sha256":v[0],"release":v[1]} for k,v in PINS.items()}}
    dump(OUT/"summary.json",report)
    dump(OUT/"coverage.json",status)
    dump(OUT/"matches.json",rows)
    print(json.dumps(report,indent=2))

if __name__=="__main__": main()
