"""Source-assets-first private review must not weaken the production rights gate."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from scripts import project_workflow as wf


class SourceAssetPolicyTests(unittest.TestCase):
    def test_user_authorized_private_source_photo_is_recordable_but_public_rights_block_launch(self):
        state = wf.new_state("Fictional Garden Company", "fictional-garden", "existing",
                             "https://example.com", "landscaping", "presales", "redesign", None)
        state["assets"] = [{
            "id": "source-photo", "reference": "https://example.com/project.jpg",
            "kind": "photo", "rights": "unknown", "used": True,
            "presented_as_actual": True,
            "rights_evidence": "Private owner-authorized review only; public-use rights pending",
        }]
        self.assertEqual(wf.issue_list(state), [])
        with TemporaryDirectory() as workspace:
            self.assertIn("Asset rights not approved: source-photo", wf.launch_issues(state, Path(workspace)))

    def test_illustration_cannot_pose_as_actual_project(self):
        state = wf.new_state("Fictional Garden Company", "fictional-garden", "existing",
                             "https://example.com", "landscaping", "presales", "redesign", None)
        state["assets"] = [{"id":"fake","reference":"illustration.svg","kind":"illustration",
                           "rights":"illustration","rights_evidence":"original diagram",
                           "used":True,"presented_as_actual":True}]
        self.assertIn("asset fake: synthetic imagery cannot represent actual company work", wf.issue_list(state))

    def test_source_asset_rule_is_routed_at_entry_and_build(self):
        root = Path(__file__).resolve().parents[1]
        for relative in ("AGENTS.md", "standards/agency-standards.md",
                         ".agents/skills/redesign-website/SKILL.md",
                         ".agents/skills/reverse-engineer-business-website/SKILL.md"):
            content = (root / relative).read_text().lower()
            self.assertIn("original", content, relative)
            self.assertIn("placeholder", content, relative)
            self.assertIn("private", content, relative)
            self.assertIn("public", content, relative)


if __name__ == "__main__":
    unittest.main()
