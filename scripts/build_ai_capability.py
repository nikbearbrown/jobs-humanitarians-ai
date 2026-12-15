#!/usr/bin/env python3
"""Retain the six published benchmark scores without recomputing or blending them."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / "dataset"
OUT = ROOT / "evidence" / "ai-exposure"
REV = "0471612fef3cc22b74fb884d27bff9dbd3770582"
UPSTREAM = f"https://github.com/openai/GPTs-are-GPTs/blob/{REV}/"
PIN = "40c74f53de40aec91c0017d80690cbba915f83a8bb414bcf2f884692f1749acb"
LICENSE = "d831db55645e47ca8e491c5a0e37f1ee744d7b10bf5aa8d50146c795ac0176c0"
SCENARIOS = ("direct_e1", "direct_plus_half_tools_e2", "direct_plus_full_tools_e2")

def build(source, notice):
    assert hashlib.sha256(source.read_bytes()).hexdigest() == PIN
    assert hashlib.sha256(notice.read_bytes()).hexdigest() == LICENSE
    index = json.loads((OUT/"occupation-index.json").read_text())
    scores={}
    with source.open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            code=row["O*NET-SOC Code"]
            assert re.fullmatch(r"\d{2}-\d{4}\.\d{2}", code) and code not in scores and code in index
            title=row["Title"].strip()
            assert title
            raters={}
            for rater,prefix in (("gpt4","dv_rating"),("human","human_rating")):
                vals=[float(row[prefix+"_"+k]) for k in ("alpha","beta","gamma")]
                a,b,g=vals
                assert 0 <= a <= b <= g <= 1 and abs(b-(a+g)/2)<1e-6
                raters[rater]=dict(zip(SCENARIOS,vals))
            scores[code]=dict(onet_soc_code=code,source_title=title,benchmark_onet_release="27.2",scores_by_rater=raters)
    assert len(scores)==923 and len(index)==1016
    assert set(scores)=={c for c,v in index.items() if v["onet_task_count"] is not None}
    example=scores["15-1252.00"]["scores_by_rater"]
    assert round(example["human"]["direct_e1"]*100,2)==5.26
    assert round(example["gpt4"]["direct_e1"]*100,2)==78.95
    c={k for k in scores if index[k]["claude_tasks_matched"]>0}
    m={k for k in scores if index[k]["context_soc_2018_code"] is not None}
    summary=dict(source_revision=REV,source_csv=UPSTREAM+"data/occ_level.csv",source_csv_sha256=PIN,
                 source_license_url=UPSTREAM+"LICENSE",source_license_sha256=LICENSE,original_license="MIT",
                 paper="https://doi.org/10.1126/science.adj0998",benchmark_onet_release="27.2",
                 jobs_onet_release="31.0",match_basis="exact_full_onet_soc_code_occupation_only",
                 jobs_occupation_count=len(index),exact_matches=len(scores),no_source_benchmark=len(index)-len(scores),
                 overlap_with_claude=len(c),overlap_with_microsoft_soc_context=len(m),overlap_with_both=len(c&m),
                 meaning="Historical hypothetical capability estimates, not observed use, time saved, or job-loss probability.",
                 scores_definitions=dict(zip(SCENARIOS,("E1","E1 + 0.5 * E2","E1 + E2"))))
    return {"gpts-are-gpts-occupation-capability.jsonl":"".join(json.dumps(scores[k],ensure_ascii=False,separators=(",",":"),allow_nan=False)+"\n" for k in sorted(scores)),
            "gpts-are-gpts-summary.json": json.dumps(summary,ensure_ascii=False,indent=2)+"\n",
            "gpts-are-gpts-license.txt":notice.read_bytes().decode("utf-8")}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--check", action="store_true")
    p.add_argument("source",type=Path)
    p.add_argument("notice",type=Path)
    a=p.parse_args()
    result=build(a.source,a.notice)
    for k,v in result.items():
        if a.check:
            assert (OUT/k).read_bytes()==v.encode("utf-8"), k
        else:
            (OUT/k).write_bytes(v.encode("utf-8"))
    print(result["gpts-are-gpts-summary.json"])

if __name__=="__main__":
    main()
