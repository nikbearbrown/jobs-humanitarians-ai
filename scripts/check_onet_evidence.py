#!/usr/bin/env python3
"""Validate the O*NET 31.0 occupation sidecars and the canonical record links."""
from collections import Counter
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1] / "dataset"
def read(path):
    return json.loads(path.read_text())

base = root / "evidence" / "onet-31.0"
idx = read(base / "index.json")
assert idx["release"] == "31.0" and idx["source_id"] in read(root / "sources.json")
paths = list((base / "occupations").glob("*.json"))
assert len(paths) == len(idx["occupations"]) == idx["occupations_with_sidecar"]
assert idx["occupations_without_sidecar"] == 93
assert idx["occupation_profiles"] == len(list((root/"records"/"occupations").glob("*/record.json")))
descriptors = idx["descriptors"]
for code, d in descriptors.items():
    rec = read(root/"records"/d["record_path"])
    assert rec["entity_id"] == d["record_id"]
    assert rec["facts"]["descriptor"]["value"]["code"] == code
    assert rec["display_name"]["value"].casefold() == d["name"].casefold()
assert descriptors["1.A.1.a.1"]["record_id"] == "oral-comprehension"
assert descriptors["1.A.1.a.2"]["record_id"] == "ability-written-comprehension"
counts = Counter()
status = Counter()
covered = Counter()
keys={"element_id","scale_id","value_status","value","sample_n","standard_error","lower_ci","upper_ci",
      "recommend_suppress","not_relevant","source_date","domain_source"}
domains={"essential_skills","transferable_skills","knowledge","abilities"}
for code,item in idx["occupations"].items():
    p = root/item["path"]
    assert p.parent == base/"occupations" and p.stem == code
    o=read(p)
    assert o["O*NET-SOC_code"] == code and o["release"] == idx["release"] and o["source_id"] == idx["source_id"]
    can=read(root/"records"/item["record_path"])
    assert can["facts"]["classification"]["value"] == {"taxonomy":"O*NET-SOC","code":code,"release":idx["release"]}
    counts["tasks"]+=len(o["tasks"])
    assert len({t["task_id"] for t in o["tasks"]})==len(o["tasks"])
    assert can["facts"]["tasks"]["value"] == list(dict.fromkeys(t["statement"] for t in o["tasks"]))
    counts["job_zones"]+=bool(o["job_zone"])
    ratings=o["ratings"]
    assert ratings.keys() == domains
    if any(ratings.values()):
        covered["ratings"]+=1
        rr=can["facts"]["ratings_ref"]["value"]
        assert rr["occupation_code"] == code and rr["release"] == o["release"] and rr["locator"] == item["path"]
    for d,rows in {**ratings,"education":o["education"],"training_and_experience":o["training_and_experience"]}.items():
        counts[d]+=len(rows)
        assert len({(r["element_id"],r["scale_id"],r.get("category")) for r in rows})==len(rows)
        for r in rows:
            assert set(r) == (keys if d in domains else keys|{"category","category_label"})
            assert r["scale_id"] in idx["scales"]
            if d in domains:
                assert r["element_id"] in descriptors
                status[r["value_status"]]+=1
            suppressed=r["recommend_suppress"]
            irrelevant=r["not_relevant"]
            if suppressed or irrelevant or r["value_status"] == "unavailable":
                assert r["value"] is None and r["standard_error"] is None and r["lower_ci"] is None and r["upper_ci"] is None
            else:
                assert r["value_status"] == "reported" and isinstance(r["value"],(int,float))
            if suppressed:
                assert r["value_status"]=="suppressed"
            elif irrelevant:
                assert r["value_status"]=="not_relevant"
assert counts == idx["rows_by_table"]
assert status == idx["ratings_value_status"] and status.total()==218400
assert covered["ratings"]==910
print(f'{len(paths)} linked occupation evidence files; {counts["tasks"]} tasks; {status.total()} rating rows validated.')
