"""The shared social feature consumes reviewed facts without a second manual setup."""
import unittest
from scripts.build_client_site import follow_strip, verified_social_fact_ids


class FollowStripTests(unittest.TestCase):
    def test_discovers_only_unique_verified_profile_facts(self):
        facts = {"ig": {"field": "social.instagram", "status": "verified", "value": "https://instagram.com/fixture"},
                 "maybe": {"field": "social.facebook", "status": "reported", "value": "https://facebook.com/fixture"}}
        self.assertEqual(verified_social_fact_ids(None, facts), {"instagram": "ig"})
        facts["other"] = {**facts["ig"], "value": "https://instagram.com/other"}
        self.assertEqual(verified_social_fact_ids(None, facts), {})
        self.assertEqual(verified_social_fact_ids({"instagram": "ig"}, facts), {"instagram": "ig"})

    def test_footer_can_replay_and_empty_group_is_omitted(self):
        links = '<nav data-trigger="scroll"><a href="https://instagram.com/fixture">Instagram</a></nav>'
        footer = follow_strip(links, "footer")
        self.assertEqual(footer.count('data-replay="true"'), 2)
        self.assertIn("Follow us", footer)
        self.assertIn("https://instagram.com/fixture", footer)
        self.assertEqual(follow_strip("", "header"), "")

    def test_header_uses_one_pass_and_google_only_has_plain_action(self):
        out = follow_strip("<nav></nav>", "header", only_google=True)
        self.assertIn("Find us on Google", out)
        self.assertIn('data-trigger="load"', out)
        self.assertNotIn("data-replay", out)
