import copy
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build

MASS = build.ROOT / "organizations/nonprofits/massrobotics"
COMPANY = build.ROOT / "organizations/companies/boston-dynamics"

class ProfileTest(unittest.TestCase):
    def setUp(self):
        self.sources = build.read(build.ROOT / "sources/registry.json")
        self.base = build.read(MASS / "record.json")
        self.ext = build.read(MASS / "nonprofit.json")

    def test_combines_fields_once(self):
        original = copy.deepcopy(self.base)
        merged = build.compose(self.base, self.ext, self.sources)
        self.assertEqual(original, self.base)
        self.assertNotIn("mission", self.base)
        self.assertNotIn("website_url", self.ext)
        self.assertEqual(merged["website_url"], self.base["website_url"])
        self.assertEqual(merged["nonprofit"]["mission"], self.ext["mission"])
        page = build.render(merged, self.sources)
        for h in ("## Organization", "## Nonprofit profile", "### Programs"):
            self.assertEqual(page.count(h), 1)
        self.assertIn("resident companies", page)

    def test_company_uses_no_extension(self):
        made = build.compose(build.read(COMPANY / "record.json"), None, self.sources)
        self.assertNotIn("Nonprofit profile", build.render(made, self.sources))

    def test_missing_nonprofit_extension_rejected(self):
        with self.assertRaisesRegex(ValueError, "requires"):
            build.compose(self.base, None, self.sources)

    def test_wrong_identity_rejected(self):
        with self.assertRaisesRegex(ValueError, "does not belong"):
            build.compose(self.base, dict(self.ext, organization_id="other"), self.sources)

    def test_override_rejected(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            build.compose(self.base, dict(self.ext, description=self.base["description"]), self.sources)

    def test_bad_source_rejected(self):
        self.ext["mission"]["evidence"][0]["source_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "Unknown source"):
            build.compose(self.base, self.ext, self.sources)

    def test_generated_pages_are_fresh(self):
        sources, records = build.collect()
        for folder, data in records.values():
            self.assertEqual((folder / "README.md").read_text(), build.render(data, sources))

    def test_stale_generated_page_fails_cli_check(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            (p / "README.md").write_text("stale")
            with patch("build_references.generate", return_value=([],0)), patch.object(build, "collect", return_value=(self.sources, {"one": (p, {})})), \
                 patch.object(build, "render", return_value="expected"), patch.object(build, "ROOT", p), \
                 patch.object(sys, "argv", ["build.py", "--check"]):
                self.assertEqual(build.main(), 1)

if __name__ == "__main__":
    unittest.main()
