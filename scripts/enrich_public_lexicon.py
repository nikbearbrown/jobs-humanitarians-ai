#!/usr/bin/env python3
"""Apply the checked Work Lexicon identity crosswalk to the public Jobs MCP dataset."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[1] / "dataset"
PASS = ROOT / "evidence/work-lexicon"
SOURCE_REPO = "https://github.com/nikbearbrown/irreducibly-human-work-lexicon"
SID = "ihwl-identity"
DIR = {"skill":"skills","knowledge":"knowledge","ability":"abilities","technology":"technologies",
       "certification":"certifications"}
EXPECTED_PIN = "5a2b44df6f3af543a7c924d27aefd58047a5009f"
def read(p):
    return json.loads(p.read_text())
def save(p,r):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(r,ensure_ascii=False,indent=2)+"\n")
def norm(n):
    return re.sub(r"[^a-z0-9]+","",unicodedata.normalize("NFKC",n).casefold())
def assign(r, path, value, src, locator):
    node = r
    for step in path.split("."):
        node = node[step]
    if node.get("evidence"):
        return
    node.update(value=value, evidence=[dict(source_id=src,locator=locator)], review_status="source_checked")
    r["value_status"][path]="populated"
def item(e):
    return dict(scheme="work_lexicon",identifier=e["id"],jurisdiction=None,review_status="source_checked",
                evidence=[dict(source_id=SID,locator=f'entries/{e["key"]}.json: canonical concept ID and preferred name')])
def retained_identity(r,e):
    found=[x for x in r["external_ids"] if x["scheme"]=="work_lexicon"]
    assert not found or found==[item(e)]
    if not found:
        r["external_ids"].append(item(e))
    r["value_status"]["external_ids"]="populated"

def main():
    lex=Path(sys.argv[1]).resolve()
    pin=subprocess.check_output(["git","-C",str(lex),"rev-parse","HEAD"],text=True).strip()
    assert pin==EXPECTED_PIN and not subprocess.check_output(["git","-C",str(lex),"status","--porcelain","--","entries"],text=True)
    entries={}
    canonical=set()
    for p in sorted((lex/"entries").glob("*.json")):
        e=read(p)
        assert p.stem==e["key"] and e["key"] not in entries and e["id"] not in canonical
        entries[p.stem]=e
        canonical.add(e["id"])
    assert len(entries)==3754
    specs=read(PASS/"checked-sources.json")
    index=read(ROOT/"manifest.json")
    records={p:read(ROOT/"records"/p) for p in index["paths"]}
    initial_ids={r.get("entity_id",r.get("organization_id")):p for p,r in records.items() if r["record_type"]!="nonprofit_extension"}
    onet=read(ROOT/"evidence/onet-31.0/index.json")["descriptors"]
    sources=read(ROOT/"sources.json")
    sources[SID]=dict(title="Humanitarians AI Irreducibly Human Work Lexicon: pinned concept identities",
        url=f"{SOURCE_REPO}/tree/{pin}/entries",source_type="project_directory_snapshot",checked_on="2026-12-15",
        reuse="Stable identifiers and labels only; no model-drafted descriptions, relationships, Wikipedia text or badge imagery copied.")
    schema=read(ROOT/"record.schema.json")
    for schema_item in schema["$defs"].values():
        u=schema_item["properties"].get("external_ids")
        if u:
            vals=u["items"]["properties"]["scheme"]["anyOf"][0]["enum"]
            if "work_lexicon" not in vals: vals.append("work_lexicon")

    matched={}
    def assert_unique(e,p,basis):
        assert e["key"] not in matched
        matched[e["key"]]=dict(lexicon_id=e["id"],lexicon_kind=e["kind"],record_path=p,
                                record_type=records[p]["record_type"],basis=basis)
        retained_identity(records[p],e)
    for e in entries.values():
        ids=[i["code"] for i in e.get("identifiers",[]) if i["scheme"]=="onet-element"]
        if not ids:
            continue
        assert len(ids)==1
        w=onet[ids[0]]
        p=w["record_path"]
        r=records[p]
        assert r["facts"]["descriptor"]["value"]["code"]==ids[0]
        assert r["record_type"]==e["kind"] and norm(w["name"])==norm(e["preferred_name"])
        assert_unique(e,p,"exact_onet_element_id_name_and_family")
    assert len(matched)==120

    safe={"skill":{"skill","method"}, "knowledge":{"knowledge"}, "ability":{"ability"},
          "technology":{"programming-language","library","framework","tool","platform"},
          "certification":{"credential"}}
    for spec in specs:
        key,kind,sub,title,url,locator,summary,detail=spec
        e=entries[key]
        assert e["kind"] in safe[kind] and url.startswith("https://")
        p=f"{DIR[kind]}/{key}/record.json"
        assert key not in initial_ids or initial_ids[key]==p
        src="lex-verified-"+key
        sources[src]=dict(title=title,url=url,source_type="primary_source",checked_on="2026-12-15",
                          reuse="Independent short factual summary and link; no third-party source prose copied.")
        if p not in records:
            r=deepcopy(read(ROOT/"templates"/f"{kind}.json"))
            r["entity_id"]=key
            records[p]=r
        else:
            r=records[p]
        assert r["record_type"]==kind
        assign(r,"display_name",e["preferred_name"],src,locator)
        assert norm(r["display_name"]["value"])==norm(e["preferred_name"])
        assign(r,"description",summary,src,locator)
        if kind=="skill":
            assign(r,"facts.how_used",detail,src,locator)
        elif kind=="knowledge":
            assign(r,"facts.scope",detail,src,locator)
        elif kind=="technology":
            assign(r,"facts.technology_kind",sub,src,locator)
            assign(r,"facts.common_use_cases",detail,src,locator)
        elif kind=="certification":
            assign(r,"facts.issuer_name",sub,src,locator)
            assign(r,"facts.official_url",url,src,locator)
        basis="primary_source_applied_method" if e["kind"]=="method" else "primary_source_confirmed_identity"
        assert_unique(e,p,basis)
        # A friendly page generated only from the facts in the published JSON.
        pick = {"skill":"how_used","knowledge":"scope","technology":"common_use_cases","certification":"issuer_name"}
        value = r["facts"][pick[kind]]["value"]
        lines=[f'# {r["display_name"]["value"]}',"",r["description"]["value"],"",
               "## "+{"skill":"How it is used","knowledge":"Scope","technology":"Common uses","certification":"Issuer"}[kind],""]
        lines+=["- "+v for v in value] if isinstance(value,list) else [value]
        lines+=["","[JSON record](record.json)", "",f"[Primary source: {title}]({url})",
                f'[Lexicon identity]({SOURCE_REPO}/blob/{pin}/entries/{key}.json)',""]
        (ROOT/"records"/p).parent.mkdir(parents=True,exist_ok=True)
        (ROOT/"records"/p).with_name("README.md").write_text("\n".join(lines).rstrip()+"\n")

    by_name=defaultdict(list)
    kinds=Counter(e["kind"] for e in entries.values())
    for p,r in records.items():
        if r["record_type"] in DIR:
            by_name[norm(r["display_name"]["value"])].append(r["record_type"])
    withheld=Counter()
    for key,e in entries.items():
        if key in matched:
            continue
        possible=by_name.get(norm(e["preferred_name"]),[])
        withheld["unresolved_name_overlap" if possible else "no_verified_crosswalk_yet"]+=1
    assert sum(withheld.values())+len(matched)==len(entries)
    counts=Counter()
    coverage=defaultdict(Counter)
    for p,r in sorted(records.items()):
        dest=ROOT/"records"/p
        if not dest.exists() or read(dest)!=r:
            save(dest,r)
        t=(r.get("organization_type") or r["record_type"]).replace("_","-")
        counts[t]+=1
        for k,v in r["value_status"].items(): coverage[t,k][v]+=1
    save(ROOT/"record.schema.json",schema)
    save(ROOT/"manifest.json",{**index,"paths":sorted(records),"record_count":len(records),
         "records_by_type":dict(sorted(counts.items())),"source_count":len(sources)})
    save(ROOT/"coverage.json",{t:{f:dict(c) for (s,f),c in sorted(coverage.items()) if s==t} for t in sorted(counts)})
    save(ROOT/"sources.json",dict(sorted(sources.items())))
    with (ROOT/"records.jsonl").open("w") as f:
        for p in sorted(records):
            f.write(json.dumps(records[p],ensure_ascii=False,separators=(",",":"))+"\n")
    with (PASS/"crosswalk.jsonl").open("w") as f:
        for key,m in sorted(matched.items()):
            f.write(json.dumps({"lexicon_key":key,**m},ensure_ascii=False,separators=(",",":"))+"\n")
    report={"lexicon_commit":pin,"canonical_input_count":len(entries),"input_by_kind":dict(sorted(kinds.items())),
            "matched_records":len(matched),"matched_by_type":dict(sorted(Counter(x["record_type"] for x in matched.values()).items())),
            "match_basis":dict(sorted(Counter(x["basis"] for x in matched.values()).items())),
            "unresolved":dict(withheld),"independently_sourced_profiles_in_batch":len(specs),
            "dataset_record_count":len(records)}
    save(PASS/"summary.json",report)
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    main()
