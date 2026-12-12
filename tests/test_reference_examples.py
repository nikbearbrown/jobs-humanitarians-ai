import copy
import sys
import unittest
from pathlib import Path
from jsonschema import ValidationError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build
import build_references as b

class FamilyExamplesTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources, cls.orgs = build.collect()
        cls.refs, cls.index = b.collect_references(cls.sources, cls.orgs)

    def test_one_per_reference_family(self):
        self.assertEqual({y["record_type"] for _,y in self.refs.values()}, set(b.metadata()["families"]))

    def test_one_per_organization_kind(self):
        self.assertEqual({y["organization_type"] for _,y in self.orgs.values()},set(build.KINDS))

    def test_role_code_cannot_be_inserted(self):
        role = copy.deepcopy(self.refs["ux-engineer"][1])
        role["facts"]["classification"] = self.refs["web-and-digital-interface-designers"][1]["facts"]["classification"]
        with self.assertRaises(ValidationError):
            build.validate("reference-record", role)

    def test_typed_credit_unit_required(self):
        course=copy.deepcopy(self.refs["mit-6-1020"][1])
        del course["facts"]["credits"]["value"]["unit"]
        with self.assertRaises(ValidationError):
            build.validate("reference-record", course)

    def test_certificate_is_not_certification(self):
        item=copy.deepcopy(self.refs["northeastern-data-analytics-engineering"][1])
        item["record_type"]="certification"
        with self.assertRaises(ValidationError):
            build.validate("reference-record", item)

    def test_index_and_all_generated_pages_fresh(self):
        self.assertEqual(b.generate(self.sources,self.orgs,check=True)[0],[])

    def test_links_point_to_real_committed_pages(self):
        import re
        lines=b.INDEX.read_text().splitlines()
        rows=[line for line in lines if "[Markdown]" in line]
        self.assertEqual(len(rows),len(self.orgs)+len(self.refs))
        for row in rows:
            for href in re.findall(r"\]\(([^)]+)\)", row):
                self.assertTrue((b.INDEX.parent/href).is_file(),href)

if __name__=="__main__":
    unittest.main()
