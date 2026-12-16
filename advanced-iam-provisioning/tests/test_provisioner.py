import copy
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))

import provisioner as p  # noqa: E402

DATA = os.path.join(HERE, "..", "data")
NOW = datetime(2026, 12, 16, tzinfo=timezone.utc)

ROLES = {"baseline": {
    "Finance": ["SG-Finance-Users", "SAP-Finance-Read"],
    "Sales": ["SG-Sales-Users", "Salesforce-Users"],
    "Operations": ["SG-Ops-Users"],
    "IT Support": ["SG-IT-Support", "Helpdesk-Tools"],
}}


def directory():
    return {
        "1": {"name": "A", "department": "Sales", "enabled": True,
              "groups": ["Project-Alpha", "SG-Sales-Users", "Salesforce-Users"]},
        "2": {"name": "B", "department": "IT Support", "enabled": True,
              "groups": ["Domain Admins", "Helpdesk-Tools", "SG-IT-Support"]},
    }


def event(**kw):
    kw.setdefault("_line", 1)
    return kw


class PlanTest(unittest.TestCase):
    def test_joiner_gets_baseline_groups(self):
        actions, reason = p.plan_event(event(type="joiner", employee_id="9", name="C",
                                             department="Finance"), directory(), ROLES)
        self.assertIsNone(reason)
        self.assertEqual(actions[0]["action"], "create_account")
        self.assertEqual(actions[0]["groups"], ["SAP-Finance-Read", "SG-Finance-Users"])

    def test_joiner_rejected_when_account_exists(self):
        _, reason = p.plan_event(event(type="joiner", employee_id="1", name="A",
                                       department="Finance"), directory(), ROLES)
        self.assertEqual(reason, "account already exists")

    def test_mover_swaps_baseline_and_keeps_custom_groups(self):
        actions, _ = p.plan_event(event(type="mover", employee_id="1", department="Operations"),
                                  directory(), ROLES)
        by_name = {a["action"]: a for a in actions}
        self.assertEqual(by_name["remove_groups"]["groups"], ["SG-Sales-Users", "Salesforce-Users"])
        self.assertEqual(by_name["add_groups"]["groups"], ["SG-Ops-Users"])
        d = directory()
        for a in actions:
            p.apply_action(d, a)
        self.assertIn("Project-Alpha", d["1"]["groups"])
        self.assertNotIn("Salesforce-Users", d["1"]["groups"])
        self.assertEqual(d["1"]["department"], "Operations")

    def test_mover_with_same_department_is_a_no_op(self):
        actions, reason = p.plan_event(event(type="mover", employee_id="1", department="Sales"),
                                       directory(), ROLES)
        self.assertEqual((actions, reason), ([], None))

    def test_leaver_disables_and_strips_groups_and_flags_privileged(self):
        actions, _ = p.plan_event(event(type="leaver", employee_id="2"), directory(), ROLES)
        self.assertEqual(actions[0]["action"], "disable_account")
        self.assertEqual(actions[0]["privileged_groups_removed"], ["Domain Admins"])
        d = directory()
        for a in actions:
            p.apply_action(d, a)
        self.assertFalse(d["2"]["enabled"])
        self.assertEqual(d["2"]["groups"], [])
        self.assertIn("2", d)  # never deleted

    def test_leaver_with_no_account_is_rejected(self):
        _, reason = p.plan_event(event(type="leaver", employee_id="99"), directory(), ROLES)
        self.assertEqual(reason, "no directory account for employee")

    def test_unknown_type_rejected(self):
        _, reason = p.plan_event(event(type="transfer", employee_id="1"), directory(), ROLES)
        self.assertEqual(reason, "unknown event type 'transfer'")


class RunTest(unittest.TestCase):
    def test_dry_run_changes_nothing_and_writes_no_audit(self):
        d = directory()
        before = copy.deepcopy(d)
        with tempfile.TemporaryDirectory() as tmp:
            audit = os.path.join(tmp, "audit.jsonl")
            results, _ = p.run([event(type="leaver", employee_id="2")], d, ROLES,
                               apply=False, audit_path=audit, now=NOW)
            self.assertFalse(os.path.exists(audit))
        self.assertEqual(d, before)
        self.assertEqual(results[0]["result"], "planned")

    def test_apply_writes_audit_lines(self):
        with tempfile.TemporaryDirectory() as tmp:
            audit = os.path.join(tmp, "audit.jsonl")
            p.run([event(type="leaver", employee_id="2")], directory(), ROLES,
                  apply=True, audit_path=audit, now=NOW)
            with open(audit, encoding="utf-8") as fh:
                lines = [json.loads(x) for x in fh if x.strip()]
            self.assertEqual(lines[0]["action"]["action"], "disable_account")
            self.assertEqual(lines[0]["mode"], "apply")

    def test_replaying_leaver_makes_no_further_changes(self):
        d = directory()
        events = [event(type="leaver", employee_id="2")]
        p.run(events, d, ROLES, apply=True, now=NOW)
        results, _ = p.run(events, d, ROLES, apply=True, now=NOW)
        self.assertEqual(results, [])

    def test_sample_run_has_expected_outcomes(self):
        events = p.load_events(os.path.join(DATA, "hr_events.jsonl"))
        d = p.load_json(os.path.join(DATA, "directory.json"))
        roles = p.load_json(os.path.join(DATA, "roles.json"))
        results, d = p.run(events, d, roles, apply=True, now=NOW)
        rejected = [r["reason"] for r in results if r["result"] == "rejected"]
        self.assertEqual(sorted(rejected), sorted([
            "no directory account for employee",
            "account already exists",
            "unknown event type 'transfer'",
        ]))
        self.assertIn("1006", d)
        self.assertFalse(d["1004"]["enabled"])
        self.assertEqual(d["1003"]["department"], "Operations")


if __name__ == "__main__":
    unittest.main()
