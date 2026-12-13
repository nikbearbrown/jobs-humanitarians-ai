import json
import unittest
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def read(p):
    return json.loads(p.read_text(encoding="utf-8"))

class BulkReferenceTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = read(ROOT / "manifests/reference-expansion-2026-12-12.json")

    def test_all_occupation_evidence_joins_and_counts(self):
        m = self.m
        seen = Counter()
        for code, slug in m["occupation_ids"].items():
            directory = ROOT / "occupations" / slug
            doc = read(directory / "onet-evidence.json")
            self.assertEqual(doc["occupation_code"], code)
            self.assertEqual(doc["source_id"], "onet-31")
            self.assertEqual(read(directory/"record.json")["facts"]["classification"]["value"]["code"],code)
            for k in ("alternate_titles","reported_titles","ratings","related_occupations","software_examples"):
                for table, *row in doc[k]:
                    self.assertEqual(len(row), len(m["onet_layouts"][table]))
                    seen[table] += 1
                    if k == "ratings":
                        self.assertIn(row[0], m["descriptor_ids"])
                        self.assertIn(row[2], m["onet_scales"])
                    if k == "related_occupations":
                        self.assertIn(row[0], m["occupation_ids"])
        self.assertEqual(len(m["occupation_ids"]),m["counts"]["occupation_source_rows"])
        self.assertEqual(len(m["descriptor_ids"]),m["counts"]["descriptor_source_codes"])
        for table, n in seen.items():
            self.assertEqual(n, m["counts"]["rows_" + table.lower().replace(" ","_")])

    def test_candidate_roles_have_no_assigned_parent(self):
        paths=list(ROOT.glob("occupations/unresolved/roles/*/candidate-matches.json"))
        self.assertEqual(len(paths),self.m["counts"]["new_role_candidates"])
        for path in paths:
            d=read(path)
            self.assertIsNone(d["occupation_parent"])
            self.assertEqual(read(path.with_name("record.json"))["relations"],[])
            for c in d["occupation_candidates"]:
                self.assertEqual(self.m["occupation_ids"][c["code"]],c["occupation_id"])

    def test_sec_identity_index_not_a_count_of_employers(self):
        snapshot=read(ROOT/"sources/sec-edgar-identity-index.json")
        self.assertEqual(snapshot["fields"],["cik","name","ticker","exchange"])
        self.assertEqual(len(snapshot["data"]),self.m["counts"]["sec_snapshot_associations"])
        self.assertEqual(len({x[0] for x in snapshot["data"]}),self.m["counts"]["sec_snapshot_registrants"])
        paths=list(ROOT.glob("organizations/companies/*/sec-identity.json"))
        self.assertEqual(len(paths),self.m["counts"]["new_sec_company_leads"])
        for p in paths:
            self.assertEqual(p.parent.name,"sec-"+str(int(read(p)["cik"])))
