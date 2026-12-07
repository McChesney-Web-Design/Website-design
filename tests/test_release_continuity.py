import unittest
from scripts.release_continuity import errors


class ReleaseContinuityTests(unittest.TestCase):
    def fixture(self):
        a, b = "a"*40, "b"*40
        target = dict(repository="example/private", branch="review", worker="example", url="https://example.invalid")
        return dict(expected=target.copy(), observed=target.copy(), baseline_sha=a, remote_head_sha=a, candidate_sha=b, tested_sha=b, approval_granted=True, preservation_passed=True, qa_passed=True, ancestry_verified=True, intended_release_sha=b, active_sha=b, active_version="version", build_status="ready", active_traffic_percent=100, live_qa_passed=True, access_passed=True, indexing_passed=True)

    def test_valid(self):
        self.assertEqual(errors(self.fixture(), "pre"), [])
        self.assertEqual(errors(self.fixture(), "post"), [])

    def test_block_pre(self):
        for key, value in [("remote_head_sha","c"*40), ("tested_sha","c"*40), ("approval_granted",False), ("preservation_passed",False), ("ancestry_verified",False), ("qa_passed",False)]:
            with self.subTest(key=key):
                self.assertTrue(errors(dict(self.fixture(), **{key:value}), "pre"))
        data = self.fixture()
        data["observed"]["branch"] = "feature/wrong"
        self.assertTrue(errors(data, "pre"))

    def test_block_post(self):
        for key, value in [("active_sha","c"*40), ("active_version",""), ("active_traffic_percent",50), ("build_status","failed"), ("live_qa_passed",False), ("access_passed",False), ("indexing_passed",False)]:
            with self.subTest(key=key):
                self.assertTrue(errors(dict(self.fixture(), **{key:value}), "post"))

    def test_missing(self):
        self.assertTrue(errors({}, "post"))
        self.assertTrue(errors([], "pre"))
