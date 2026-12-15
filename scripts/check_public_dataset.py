"""Check public schemas, field coverage, evidence and generated JSONL parity."""
from collections import Counter, defaultdict
import json
from pathlib import Path
from urllib.parse import urlparse

from jsonschema import Draft202012Validator, FormatChecker

root = Path(__file__).resolve().parents[1] / "dataset"
def read(path):
    return json.loads(path.read_text())

schema = read(root / "record.schema.json")
Draft202012Validator.check_schema(schema)
validator = Draft202012Validator(schema, format_checker=FormatChecker())
sources = read(root / "sources.json")
manifest = read(root / "manifest.json")
paths = sorted((root / "records").rglob("*.json"))
records = [read(p) for p in paths]
templates = sorted((root / "templates").glob("*.json"))
used = set()
def safety(node):
    if isinstance(node, dict):
        forbidden = {"notes", "gaps", "private_notes", "resume", "cv", "profile_id",
                     "application_status", "email", "phone", "user_id", "agent_token"}
        assert not forbidden.intersection(node)
        if "visibility" in node:
            assert node["visibility"] == "public"
        if "review_status" in node and node["review_status"] is not None:
            assert node["review_status"] in {"source_checked", "reviewed"}
            assert node["evidence"]
        for e in node.get("evidence", []):
            assert e["source_id"] in sources
            assert e["locator"].strip()
            used.add(e["source_id"])
        for v in node.values():
            safety(v)
    elif isinstance(node, list):
        for v in node:
            safety(v)

def type_key(r):
    return r.get("organization_type", r["record_type"]).replace("_", "-")

def value(r, path):
    for k in path.split("."):
        r = r[k]
    return r

ids = [r.get("entity_id", r.get("organization_id")) for r in records
       if r["record_type"] != "nonprofit_extension"]
assert len(ids) == len(set(ids))
ids = set(ids)
organization_ids = {r["organization_id"] for r in records if r["record_type"] == "organization"}
coverage = defaultdict(Counter)
for r in records:
    validator.validate(r)
    safety(r)
    assert (r.get("entity_id") or r.get("organization_id"))
    if r["record_type"] == "nonprofit_extension":
        assert r["organization_id"] in ids
    else:
        assert r["display_name"]["value"] and r["display_name"]["evidence"]
    host = r.get("subtype_details", {}).get("host_organization_id", {}).get("value")
    if host:
        assert host in organization_ids and host != r["organization_id"]
    for rel in r.get("relations", []):
        assert rel["target_id"] in ids
    for field, status in r["value_status"].items():
        x = value(r, field)
        present = bool(x["evidence"]) and x["value"] not in (None, [], {}, "") if isinstance(x, dict) and "value" in x else bool(x)
        assert present == (status == "populated"), (type_key(r), field, status)
        coverage[(type_key(r), field)][status] += 1
    for route in r.get("recruiting_routes", []):
        assert urlparse(route["route_url"]).scheme == "https"
        assert not route["route_type"].startswith("posting")

for p in templates:
    t = read(p)
    validator.validate(t)
    safety(t)
    assert set(t["value_status"].values()) == {"not_researched"}
assert set(p.stem for p in templates) == {type_key(r) for r in records}
assert list(read(root / "records" / manifest["paths"][i]) for i in range(len(records))) == [
    json.loads(line) for line in (root / "records.jsonl").read_text().splitlines()
]
assert sorted(manifest["paths"]) == sorted(str(p.relative_to(root / "records")) for p in paths)
assert len(paths) == manifest["record_count"]
assert Counter(type_key(r) for r in records) == manifest["records_by_type"]
assert len(used) == manifest["source_count"] and used == set(sources)
assert read(root / "coverage.json") == {t:{f:dict(coverage[(t, f)]) for s,f in coverage if s==t}
                                      for t in manifest["records_by_type"]}
assert all(urlparse(s["url"]).scheme == "https" for s in sources.values())
print(f"{len(records)} JSON records, {len(templates)} blank templates and {len(sources)} evidence sources validated; JSONL matches.")
