import os
import sys
import unittest
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

from iam_audit import audit, load_csv, sort_findings  # noqa: E402

AS_OF = date(2026, 12, 16)
DATA = os.path.join(HERE, "..", "data")


def issues(findings):
    return {(f["issue"], f["employee_id"]) for f in findings}


class AuditRulesTest(unittest.TestCase):
    def test_sample_data_produces_expected_findings(self):
        findings = audit(load_csv(os.path.join(DATA, "hr_feed.csv")),
                         load_csv(os.path.join(DATA, "ad_export.csv")), AS_OF)
        found = issues(findings)
        self.assertIn(("JOINER_MISSING_ACCOUNT", "1007"), found)
        self.assertIn(("LEAVER_ACCOUNT_ENABLED", "1004"), found)
        self.assertIn(("LEAVER_ACCOUNT_ENABLED", "1008"), found)
        self.assertIn(("MOVER_DEPARTMENT_MISMATCH", "1003"), found)
        self.assertIn(("DORMANT_ACCOUNT", "1005"), found)
        self.assertIn(("NEVER_LOGGED_ON", "1006"), found)

    def test_active_user_with_recent_logon_and_matching_dept_is_clean(self):
        hr = [{"employee_id": "1", "name": "A", "department": "Finance", "status": "active"}]
        ad = [{"employee_id": "1", "sam_account": "a", "department": "Finance",
               "enabled": "true", "last_logon": "2026-12-01", "groups": ""}]
        self.assertEqual(audit(hr, ad, AS_OF), [])

    def test_disabled_account_for_leaver_is_not_flagged(self):
        hr = [{"employee_id": "2", "name": "B", "department": "IT", "status": "leaver"}]
        ad = [{"employee_id": "2", "sam_account": "b", "department": "IT",
               "enabled": "false", "last_logon": "2026-01-01", "groups": ""}]
        self.assertEqual(audit(hr, ad, AS_OF), [])

    def test_dormancy_threshold_is_respected(self):
        hr = [{"employee_id": "3", "name": "C", "department": "IT", "status": "active"}]
        ad = [{"employee_id": "3", "sam_account": "c", "department": "IT",
               "enabled": "true", "last_logon": "2026-09-18", "groups": ""}]
        # 89 days before AS_OF: not dormant at a 90 day threshold.
        self.assertEqual(audit(hr, ad, AS_OF, dormant_days=90), [])
        # Same account is dormant when the threshold is tightened to 30 days.
        self.assertIn(("DORMANT_ACCOUNT", "3"), issues(audit(hr, ad, AS_OF, dormant_days=30)))

    def test_sort_puts_critical_first(self):
        findings = [
            {"issue": "NEVER_LOGGED_ON", "severity": "low", "employee_id": "1", "name": "", "detail": ""},
            {"issue": "LEAVER_ACCOUNT_ENABLED", "severity": "critical", "employee_id": "2", "name": "", "detail": ""},
        ]
        self.assertEqual(sort_findings(findings)[0]["severity"], "critical")


if __name__ == "__main__":
    unittest.main()
