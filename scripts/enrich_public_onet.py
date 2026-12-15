#!/usr/bin/env python3
"""Reproduce this public pass from the pinned O*NET 31.0 text ZIP. No network access."""
import argparse
from collections import Counter, defaultdict
import csv
from datetime import date
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1] / "dataset"
ARCHIVE_SHA = "6883548adf5fde64cf6f801b35d15519c9225f2732c3cab0e281c652d16b23a9"
VERSION = "31.0"
SID = "onet-31"
DOMAINS = {"essential_skills":"Essential Skills", "transferable_skills":"Transferable Skills",
           "knowledge":"Knowledge", "abilities":"Abilities"}
CODE = "O*NET-SOC Code"
EXPECTED = {"essential_skills": 18200, "transferable_skills":45500, "knowledge":60060, "abilities":94640}

def read(path):
    return json.loads(path.read_text())

def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")

def num(value, convert=float):
    return None if value in (None, "", "n/a") else convert(value)

def flag(value):
    if value in (None, "", "n/a"):
        return None
    assert value in ("Y", "N"), value
    return value == "Y"

def table(zip_, name):
    names = [n for n in zip_.namelist() if n.endswith("/"+name+".txt")]
    assert len(names) == 1, name
    with io.TextIOWrapper(zip_.open(names[0]), encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f, delimiter="\t")

def evidence(locator):
    return [{"source_id":SID,"locator":locator}]

def set_fact(occ, key, value, locator):
    field = occ["facts"][key]
    status = occ["value_status"]
    entry = "facts." + key
    if status[entry] == "populated" and field["evidence"] != evidence(locator):
        return False  # Keep independent checked facts.
    field.update(value=value, evidence=evidence(locator), review_status="source_checked")
    status[entry] = "populated"
    return True

def clean_rating(row):
    suppress = flag(row["Recommend Suppress"])
    irrelevant = flag(row.get("Not Relevant"))
    v = num(row["Data Value"])
    status = ("suppressed" if suppress else "not_relevant" if irrelevant else
              "unavailable" if v is None else "reported")
    show = status == "reported"
    return {"element_id": row["Element ID"], "scale_id": row["Scale ID"], "value_status": status,
            "value": v if show else None, "sample_n": num(row["N"], int),
            "standard_error": num(row["Standard Error"]) if show else None,
            "lower_ci": num(row["Lower CI Bound"]) if show else None,
            "upper_ci": num(row["Upper CI Bound"]) if show else None,
            "recommend_suppress": suppress, "not_relevant": irrelevant,
            "source_date": row["Date"] or None, "domain_source": row["Domain Source"] or None}

def strict_majority(rows, scale, label, code):
    rows = [r for r in rows if r["scale_id"] == scale]
    if not rows or any(r["value_status"] != "reported" for r in rows):
        return None
    if len({(r["sample_n"], r["source_date"], r["domain_source"]) for r in rows}) != 1:
        return None
    if not rows[0]["sample_n"] or abs(sum(r["value"] for r in rows)-100) > 0.2:
        return None
    high = [r for r in rows if r["value"] > 50]
    if len(high) != 1:
        return None
    top = high[0]
    return (f'O*NET survey: {top["value"]:g}% selected “{top["category_label"]}” '
            f'(n={top["sample_n"]}, {top["source_date"]}). This is a survey response, not a universal requirement.')

def write_evidence(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    # Each section gets its own line; rows are compact and fully keyed.
    compact = lambda x: json.dumps(x, ensure_ascii=False, separators=(",",":"))
    path.write_text("{\n" + ",\n".join("  "+compact(k)+": "+compact(v) for k,v in obj.items()) + "\n}\n")

def main():
    cli = argparse.ArgumentParser()
    cli.add_argument("archive", type=Path)
    args = cli.parse_args()
    digest = hashlib.sha256(args.archive.read_bytes()).hexdigest()
    assert digest == ARCHIVE_SHA, f"Unexpected archive checksum: {digest}"
    manifest = read(ROOT/"manifest.json")
    records = {p: read(ROOT/"records"/p) for p in manifest["paths"]}
    descriptors = {}
    source_summary = Counter()
    counts = Counter()
    covered = Counter()
    with zipfile.ZipFile(args.archive) as z:
        ref = {r["Element ID"]:r for r in table(z,"Content Model Reference")}
        onet_codes = {r[CODE] for r in table(z,"Occupation Data")}
        occ = {}
        for p, rec in list(records.items()):
            if rec["record_type"] == "occupation":
                f = rec["facts"]["classification"]["value"]
                if f["taxonomy"] == "O*NET-SOC" and f["release"] == VERSION:
                    code = f["code"]
                    assert code in onet_codes and code not in occ
                    occ[code] = (p,rec)
            elif rec["record_type"] in ("skill","knowledge","ability"):
                code = rec["facts"]["descriptor"]["value"]["code"]
                assert code not in descriptors
                actual = ref[code]["Element Name"]
                if rec["display_name"]["value"].casefold() != actual.casefold():
                    assert rec["entity_id"] == "written-comprehension" and code == "1.A.1.a.1"
                    rec["entity_id"] = "oral-comprehension"
                    for k, v in (("display_name",actual),("description",ref[code]["Description"]),
                                 ("facts.descriptor",rec["facts"]["descriptor"]["value"])):
                        node = rec
                        for step in k.split("."):
                            node = node[step]
                        node.update(value=v, evidence=evidence(f"Content Model Reference.txt: {code}"),
                                    review_status="source_checked")
                    dest = "abilities/oral-comprehension/record.json"
                    assert dest not in records
                    del records[p]
                    old = ROOT/"records"/p
                    old.unlink()
                    records[dest] = rec
                    p = dest
                descriptors[code] = {"name":actual,"record_id":rec["entity_id"],
                                     "type":rec["record_type"],
                                     "record_path":p}
        assert set(occ) == onet_codes and len(occ) == 1016
        assert len(descriptors) == 120
        by = defaultdict(lambda: {"tasks":[], "ratings":{d:[] for d in DOMAINS},
                                  "education":[], "training_and_experience":[], "job_zone":None})
        for domain,tab in DOMAINS.items():
            seen=set()
            for row in table(z,tab):
                c = row[CODE]
                r=clean_rating(row)
                key=(c,r["element_id"],r["scale_id"])
                assert key not in seen and c in occ
                seen.add(key)
                assert r["element_id"] in descriptors and row["Element Name"] == descriptors[r["element_id"]]["name"]
                assert descriptors[r["element_id"]]["type"] == {"essential_skills":"skill","transferable_skills":"skill",
                    "knowledge":"knowledge","abilities":"ability"}[domain]
                by[c]["ratings"][domain].append(r)
                counts[domain]+=1
                source_summary[r["value_status"]]+=1
            assert counts[domain] == EXPECTED[domain]
        for row in table(z,"Task Statements"):
            c = row[CODE]
            assert c in occ and row["Task"].strip()
            by[c]["tasks"].append({"task_id":int(row["Task ID"]),"statement": row["Task"],
                                   "task_type":row["Task Type"],"respondents":num(row["Incumbents Responding"],int),
                                   "source_date":row["Date"] or None,"domain_source":row["Domain Source"] or None})
            counts["tasks"]+=1
        assert counts["tasks"] == 18838
        for label, name, defs in (("education","Education","Education Categories"),
                                  ("training_and_experience","Training and Experience","Training and Experience Categories")):
            cats={(r["Element ID"],r["Scale ID"],r["Category"]):r["Category Description"] for r in table(z,defs)}
            for row in table(z,name):
                assert row[CODE] in occ
                r=clean_rating(row)
                r["category"]=num(row["Category"],int)
                r["category_label"]=cats.get((row["Element ID"],row["Scale ID"],row["Category"]))
                assert r["category"] is None or r["category_label"] is not None
                by[row[CODE]][label].append(r)
                counts[label]+=1
        zones={int(r["Job Zone"]):r for r in table(z,"Job Zone Reference")}
        for row in table(z,"Job Zones"):
            c=row[CODE]
            k=int(row["Job Zone"])
            assert c in occ and by[c]["job_zone"] is None
            by[c]["job_zone"]={"zone":k,"name":zones[k]["Name"],"svp_range":zones[k]["SVP Range"],
                              "source_date":row["Date"],"domain_source":row["Domain Source"]}
            counts["job_zones"]+=1
        used_scales={r["scale_id"] for sub in by.values() for group in [*sub["ratings"].values(),sub["education"],sub["training_and_experience"]] for r in group}
        scales={r["Scale ID"]:{"name":r["Scale Name"],"minimum":num(r["Minimum"]), "maximum":num(r["Maximum"])}
                for r in table(z,"Scales Reference") if r["Scale ID"] in used_scales}
        assert set(scales)==used_scales
    outfile=ROOT/"evidence/onet-31.0"
    outfile.mkdir(parents=True, exist_ok=True)
    index={}
    assert len(by)==923
    for code,(path,record) in sorted(occ.items()):
        if code not in by:
            continue  # Do not inherit a parent occupation's numbers.
        sub = by[code]
        ep = f"evidence/onet-31.0/occupations/{code}.json"
        index[code]={"path":ep,"record_path":path}
        write_evidence(ROOT/ep,{"O*NET-SOC_code":code,"release":VERSION,"source_id":SID,**sub})
        for name in ("tasks","education","training_and_experience","job_zone"):
            covered[name]+=bool(sub[name])
        if sub["tasks"]:
            set_fact(record,"tasks",list(dict.fromkeys(t["statement"] for t in sub["tasks"])),
                     f"Task Statements.txt: O*NET-SOC {code}")
        if any(sub["ratings"].values()):
            covered["ratings"]+=1
            set_fact(record,"ratings_ref",{"source_id":SID,"taxonomy":"O*NET-SOC","release":VERSION,
                     "occupation_code":code,"locator":ep},f"Essential Skills, Transferable Skills, Knowledge and Abilities: {code}")
        for group,scale,field,tab in (("education","RL","typical_entry_education","Education"),
                                     ("training_and_experience","RW","typical_experience","Training and Experience")):
            result=strict_majority(sub[group],scale,field,code)
            if result:
                if set_fact(record,field,result,f"{tab}.txt: {code}; {scale} distribution (strict majority)"):
                    covered[field]+=1
            elif record["value_status"]["facts."+field] != "populated" and any(x["scale_id"]==scale for x in sub[group]):
                record["value_status"]["facts."+field]="unknown"
    dump(outfile/"index.json", {"source_id":SID,"release":VERSION,"archive_sha256":digest,"occupation_profiles":len(occ),
        "occupations_with_sidecar":len(index),"occupations_without_sidecar":len(occ)-len(index),
        "rows_by_table":dict(counts),"ratings_value_status":dict(source_summary),
        "occupations_with":dict(covered),"scales":scales,"descriptors":descriptors,"occupations":index})
    all_used=set()
    def gather(n):
        if isinstance(n,dict):
            for e in n.get("evidence",[]): all_used.add(e["source_id"])
            for x in n.values(): gather(x)
        elif isinstance(n,list):
            for x in n: gather(x)
    types=Counter()
    coverage=defaultdict(Counter)
    for p,r in sorted(records.items()):
        dest=ROOT/"records"/p
        if not dest.exists() or read(dest)!=r: dump(dest,r)
        t=(r.get("organization_type") or r["record_type"]).replace("_","-")
        types[t]+=1
        gather(r)
        for f,s in r["value_status"].items(): coverage[t,f][s]+=1
    srcs=read(ROOT/"sources.json")
    dump(ROOT/"sources.json",{k:srcs[k] for k in sorted(all_used)})
    dump(ROOT/"manifest.json",{**manifest,"paths":sorted(records),"source_count":len(all_used)})
    dump(ROOT/"coverage.json",{t:{f:dict(c) for (s,f),c in sorted(coverage.items()) if s==t} for t in sorted(types)})
    with (ROOT/"records.jsonl").open("w") as f:
        for p in sorted(records):
            f.write(json.dumps(records[p],ensure_ascii=False,separators=(",",":"))+"\n")
    print(json.dumps({"counts":counts,"coverage":covered,"rating_status":source_summary},indent=2))

if __name__=="__main__":
    main()
