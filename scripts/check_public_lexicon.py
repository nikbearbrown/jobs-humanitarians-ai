#!/usr/bin/env python3
"""Check checked-only Work Lexicon mappings and their references."""
from collections import Counter
import json
from pathlib import Path

root=Path(__file__).resolve().parents[1]/"dataset"
p=root/"evidence/work-lexicon"
def read(f): return json.loads(f.read_text())
summary=read(p/"summary.json")
rows=[json.loads(s) for s in (p/"crosswalk.jsonl").read_text().splitlines()]
assert len(rows)==len({r["lexicon_id"] for r in rows})==len({r["record_path"] for r in rows})==summary["matched_records"]
assert len(rows)+sum(summary["unresolved"].values())==summary["canonical_input_count"]
assert Counter(r["record_type"] for r in rows)==summary["matched_by_type"]
assert Counter(r["basis"] for r in rows)==summary["match_basis"]
onet=read(root/"evidence/onet-31.0/index.json")["descriptors"]
sources=read(root/"sources.json")
for row in rows:
    r=read(root/"records"/row["record_path"])
    assert r["record_type"]==row["record_type"]
    assert [i["identifier"] for i in r["external_ids"] if i["scheme"]=="work_lexicon"]==[row["lexicon_id"]]
    assert r["value_status"]["external_ids"]=="populated"
    assert r["visibility"]=="public"
    if row["basis"]=="exact_onet_element_id_name_and_family":
        identity=onet[r["facts"]["descriptor"]["value"]["code"]]
        assert identity["record_path"]==row["record_path"] and identity["type"]==r["record_type"]
        assert r["record_type"]==row["lexicon_kind"]
    else:
        doc=(root/"records"/row["record_path"]).with_name("README.md")
        assert doc.exists()
        assert f'lex-verified-{row["lexicon_key"]}' in sources
        assert row["basis"] in {"primary_source_confirmed_identity","primary_source_applied_method"}
        if row["basis"]=="primary_source_applied_method":
            assert row["record_type"]=="skill" and row["lexicon_kind"]=="method"
assert next(r["record_type"] for r in rows if r["lexicon_key"]=="postgresql")=="technology"
assert next(r["record_type"] for r in rows if r["lexicon_key"]=="certified-associate-in-project-management")=="certification"
print(f'{len(rows)} Work Lexicon identities validated; {sum(summary["unresolved"].values())} remain unlinked.')
