#!/usr/bin/env python3
"""Build source-specific public AI exposure evidence without changing entity records."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path
import re
import unicodedata

ROOT = Path(__file__).resolve().parents[1] / "dataset"
OUT = ROOT / "evidence" / "ai-exposure"
AEI_REV = "124ebb7ae83d03c1a39e714fb6844d5e880321e2"
MS_REV = "550c00c9d1b054ac78b87da3a26165bace334779"
INPUTS = {
    "usage": ("0c20f184cd4a1e3d8ef3d77f500b32b62431ce61a3c2f133c3af7fa8429f97db", "task_pct_v2.csv"),
    "modes": ("f6570714a9af31ae783fd91bd7ee3b2e9cfabcbf522a30ba1aa9b1f230665e79", "automation_vs_augmentation_by_task.csv"),
    "tasks": ("82e4c418dc08475ef1263ad1e8c66ffa3357291370cd35ee1065ecea590597ec", "onet_task_statements.csv"),
    "microsoft": ("204c7e6a5ec704156212f88a6282dba7508c8b90e5df7c0d590088b2b44aa7d2", "ai_applicability_scores.csv")
}
MODES = ("directive", "feedback_loop", "task_iteration", "validation", "learning", "filtered")
def key(text):
    return " ".join(unicodedata.normalize("NFC", text).casefold().split())
def read(path):
    return json.loads(path.read_text())
def csv_rows(p, digest):
    assert hashlib.sha256(p.read_bytes()).hexdigest() == digest, p.name
    with p.open(encoding="utf-8-sig", newline="") as fp:
        return list(csv.DictReader(fp))
def unique_index(rows, col, norm):
    result = {}
    for row in rows:
        k = norm(row[col])
        assert k and k not in result
        result[k] = row
    return result
def render_json(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
def render_jsonl(rows):
    return "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":"), allow_nan=False)+"\n" for r in rows)
def build(paths):
    source = {}
    for k, (digest, filename) in INPUTS.items():
        endpoint = (f"https://github.com/microsoft/working-with-ai/blob/{MS_REV}/" if k == "microsoft" else
                    f"https://huggingface.co/datasets/Anthropic/EconomicIndex/blob/{AEI_REV}/release_2025_03_27/")
        source[k] = dict(url=endpoint+filename, sha256=digest)
    usage, modes, crosswalk, microsoft = (csv_rows(p, INPUTS[k][0]) for k,p in zip(INPUTS,paths))
    usage = unique_index(usage,"task_name",key)
    modes = unique_index(modes,"task_name",key)
    source_pairs = defaultdict(set)
    for row in crosswalk:
        source_pairs[key(row["Task"])].add((row["O*NET-SOC Code"],int(row["Task ID"])))
    manifest = read(ROOT / "manifest.json")
    records = {}
    for p in manifest["paths"]:
        if not p.startswith("occupations/") or "/roles/" in p:
            continue
        r = read(ROOT / "records" / p)
        assert r["record_type"] == "occupation"
        c = r["facts"]["classification"]["value"]
        assert c["release"] == "31.0" and c["code"] not in records
        records[c["code"]] = p
    details = {}
    for p in (ROOT / "evidence/onet-31.0/occupations").glob("*.json"):
        entry = read(p)
        c=entry["O*NET-SOC_code"]
        assert c in records and entry["release"] == "31.0"
        details[c]=entry["tasks"]
    groups = defaultdict(list)
    for c in records:
        base=c.split(".")[0]
        assert re.fullmatch(r"\d{2}-\d{4}",base)
        groups[base].append(c)
    scores = {}
    for row in microsoft:
        soc = row["SOC Code"]
        v = float(row["ai_applicability_score"])
        assert soc not in scores and 0 <= v <= 1 and re.fullmatch(r"\d{2}-\d{4}",soc)
        if soc in groups:
            scores[soc] = dict(soc_2018_code=soc, source_title=row["title"], ai_applicability_score=v)
    result=[]
    index={}
    statuses=Counter()
    for c,p in sorted(records.items()):
        tasks = details.get(c,[])
        row_count=0
        counts=Counter()
        task_ids=set()
        for task in tasks:
            k=key(task["statement"])
            pair=(c,task["task_id"])
            assert pair[1] not in task_ids
            task_ids.add(pair[1])
            if k not in usage and k not in modes:
                counts["no_published_observation"]+=1
                continue
            if source_pairs.get(k) != {pair}:
                counts["no_unambiguous_release_match"]+=1
                continue
            raw = {name:float(modes[k][name]) for name in MODES} if k in modes else None
            if raw is not None:
                assert all(0 <= v <= 1 for v in raw.values()) and abs(sum(raw.values())-1)<1e-6
            pct = float(usage[k]["pct"]) if k in usage else None
            assert pct is None or 0 <= pct <= 100
            use_mode = raw is not None and raw["filtered"]<1
            if pct is None and not use_mode:
                counts["filtered_without_usage_observation"]+=1
                continue
            counts["matched"]+=1
            row_count+=1
            result.append(dict(onet_soc_code=c, onet_task_id=pair[1],
              claude_usage_percent_in_source_dataset=pct,
              claude_interaction_mode_shares=raw if use_mode else None,
              claude_interaction_status="published" if use_mode else "filtered" if raw is not None else "not_published"))
        statuses.update(counts)
        soc=c.split(".")[0]
        index[c]=dict(record_path=p, onet_task_count=len(tasks) if c in details else None,
                      claude_task_coverage_status="checked" if c in details else "no_onet_task_sidecar",
                      claude_tasks_matched=row_count, claude_task_counts=dict(counts),
                      context_soc_2018_code=soc if soc in scores else None,
                      microsoft_link_scope="detailed_soc_group_context_only" if soc in scores else "no_matched_source_group")
    assert len(result)==sum(x["claude_tasks_matched"] for x in index.values())==statuses["matched"]
    assert sum(statuses.values())==sum(len(x) for x in details.values())
    summary=dict(onet_release="31.0", occupation_records=len(records), occupations_with_task_sidecars=len(details),
      anthropic_source_usage_rows=len(usage), anthropic_source_mode_rows=len(modes),
      anthropic_occupation_task_rows=len(result), anthropic_occupations_with_observations=sum(x["claude_tasks_matched"]>0 for x in index.values()),
      anthropic_rows_with_interaction_modes=sum(x["claude_interaction_status"]=="published" for x in result),
      anthropic_task_coverage=dict(statuses), microsoft_source_soc_groups=len(microsoft),
      microsoft_matched_soc_groups=len(scores), microsoft_occupations_with_group_context=sum(x["context_soc_2018_code"] is not None for x in index.values()),
      datasets=dict(
        anthropic=dict(release="2025-03-27",revision=AEI_REV,license="CC BY 4.0",report="https://www.anthropic.com/research/anthropic-economic-index-insights-from-claude-sonnet-3-7",
                       data_files={k:v for k,v in source.items() if k!="microsoft"}),
        microsoft=dict(release="1.1",revision=MS_REV,license="CC BY 4.0",observation_start="2024-01-01",observation_end="2024-09-30",
                       report="https://arxiv.org/abs/2507.07935v7",data_files={"microsoft":source["microsoft"]})))
    return {"summary.json":render_json(summary),"occupation-index.json":render_json(index),
            "anthropic-task-observations.jsonl":render_jsonl(result),
            "microsoft-soc-applicability.jsonl":render_jsonl(scores[k] for k in sorted(scores))}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    parser.add_argument("inputs",nargs=4,type=Path,metavar="CSV")
    args=parser.parse_args()
    outputs=build(args.inputs)
    if args.check:
        for path,contents in outputs.items():
            assert (OUT/path).read_text()==contents, f"Rebuild mismatch: {path}"
    else:
        OUT.mkdir(parents=True,exist_ok=True)
        for path,contents in outputs.items():
            (OUT/path).write_text(contents)
    print(outputs["summary.json"])
if __name__=="__main__":
    main()
