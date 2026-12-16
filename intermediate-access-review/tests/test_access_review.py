import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import access_review as ar  # noqa: E402

DATA = os.path.join(HERE, "..", "data")
POLICY = os.path.join(HERE, "..", "policy.json")


def user(name, manager, *entitlements):
    return {"name": name, "manager": manager, "entitlements": set(entitlements)}


class AccessReviewTest(unittest.TestCase):
    def setUp(self):
        self.policy = ar.load_policy(POLICY)

    def test_sod_conflict_detected_when_both_entitlements_held(self):
        users = {"1": user("A", "M", "SAP:Create Vendor", "SAP:Approve Payment")}
        found = ar.find_sod_violations(users, self.policy["sod_conflicts"])
        self.assertEqual([f["rule_id"] for f in found], ["SOD-001"])

    def test_sod_not_flagged_when_only_one_side_held(self):
        users = {"1": user("A", "M", "SAP:Create Vendor")}
        self.assertEqual(ar.find_sod_violations(users, self.policy["sod_conflicts"]), [])

    def test_privilege_limit_enforced(self):
        users = {"1": user("A", "M", "AzureAD:Global Administrator", "SAP:Basis Administrator")}
        found = ar.find_privilege_violations(users, self.policy["privileged_roles"], 1)
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["rule_id"], "PRIV-001")

    def test_single_privileged_role_within_limit(self):
        users = {"1": user("A", "M", "AzureAD:Global Administrator")}
        self.assertEqual(ar.find_privilege_violations(users, self.policy["privileged_roles"], 1), [])

    def test_campaign_groups_by_reviewer_and_flags_violations(self):
        users = {
            "1": user("A", "Boss", "SAP:Create Vendor", "SAP:Approve Payment"),
            "2": user("B", "Boss", "Salesforce:Standard User"),
            "3": user("C", "Other", "Salesforce:Standard User"),
        }
        violations = ar.find_sod_violations(users, self.policy["sod_conflicts"])
        campaign = ar.build_campaign(users, violations, self.policy["privileged_roles"])
        self.assertEqual(len(campaign), 4)
        reviewers = [r["reviewer"] for r in campaign]
        self.assertEqual(reviewers, sorted(reviewers))
        flagged = [r for r in campaign if r["flagged_by"]]
        self.assertTrue(all(r["user_id"] == "1" for r in flagged))
        self.assertTrue(all(r["flagged_by"] == "SOD-001" for r in flagged))

    def test_end_to_end_sample_run_writes_outputs(self):
        with tempfile.TemporaryDirectory() as out:
            violations, campaign = ar.run(os.path.join(DATA, "entitlements.csv"), POLICY, out)
            self.assertTrue(os.path.exists(os.path.join(out, "violations.csv")))
            self.assertTrue(os.path.exists(os.path.join(out, "campaign.csv")))
            rule_ids = {v["rule_id"] for v in violations}
            self.assertIn("SOD-001", rule_ids)   # Amara
            self.assertIn("SOD-002", rule_ids)   # Ben
            self.assertIn("SOD-003", rule_ids)   # David
            self.assertIn("PRIV-001", rule_ids)  # Ben: Security Admin + Global Admin
            self.assertEqual(len(campaign), 13)


if __name__ == "__main__":
    unittest.main()
