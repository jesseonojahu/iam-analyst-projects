#!/usr/bin/env python3
"""Access review automation: segregation of duties (SoD) and privilege checks.

Reads an entitlements export and a policy file, then produces:
  - violations.csv: SoD conflicts and excessive privileged access per user
  - campaign.csv:   one row per entitlement for each manager to certify

Entitlements are written as "Application:Role", for example
"SAP:Create Vendor". Standard library only.

Usage:
  python3 access_review.py --entitlements data/entitlements.csv \
      --policy policy.json --out-dir output
"""
import argparse
import csv
import json
import os
import sys
from collections import defaultdict


def load_entitlements(path):
    """Return {user_id: {"name", "manager", "entitlements": set}}."""
    users = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            row = {k.strip(): (v or "").strip() for k, v in row.items()}
            user = users.setdefault(row["user_id"], {
                "name": row["name"],
                "manager": row["manager"],
                "entitlements": set(),
            })
            user["entitlements"].add(f"{row['application']}:{row['role']}")
    return users


def load_policy(path):
    with open(path, encoding="utf-8") as fh:
        policy = json.load(fh)
    policy.setdefault("sod_conflicts", [])
    policy.setdefault("privileged_roles", [])
    policy.setdefault("max_privileged_roles_per_user", 1)
    return policy


def find_sod_violations(users, conflicts):
    """A user violates a rule when they hold every entitlement in its conflict set."""
    findings = []
    for user_id, u in sorted(users.items()):
        for rule in conflicts:
            held = [e for e in rule["entitlements"] if e in u["entitlements"]]
            if len(held) == len(rule["entitlements"]):
                findings.append({
                    "user_id": user_id,
                    "name": u["name"],
                    "manager": u["manager"],
                    "rule_id": rule["id"],
                    "severity": rule.get("severity", "high"),
                    "detail": f"{rule['description']} (holds: {'; '.join(sorted(held))})",
                })
    return findings


def find_privilege_violations(users, privileged_roles, max_allowed):
    findings = []
    privileged = set(privileged_roles)
    for user_id, u in sorted(users.items()):
        held = sorted(e for e in u["entitlements"] if e in privileged)
        if len(held) > max_allowed:
            findings.append({
                "user_id": user_id,
                "name": u["name"],
                "manager": u["manager"],
                "rule_id": "PRIV-001",
                "severity": "high",
                "detail": f"Holds {len(held)} privileged roles, limit is {max_allowed} ({'; '.join(held)})",
            })
    return findings


def build_campaign(users, violations, privileged_roles):
    """One row per (manager, user, entitlement). Flags entries tied to a violation."""
    flagged = defaultdict(set)
    for v in violations:
        flagged[v["user_id"]].add(v["rule_id"])
    privileged = set(privileged_roles)
    rows = []
    for user_id, u in sorted(users.items()):
        for ent in sorted(u["entitlements"]):
            rows.append({
                "reviewer": u["manager"],
                "user_id": user_id,
                "name": u["name"],
                "entitlement": ent,
                "privileged": "yes" if ent in privileged else "no",
                "flagged_by": ";".join(sorted(flagged[user_id])),
                "decision": "",
            })
    rows.sort(key=lambda r: (r["reviewer"], r["user_id"], r["entitlement"]))
    return rows


def write_csv(rows, path, fields):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def run(entitlements_path, policy_path, out_dir):
    users = load_entitlements(entitlements_path)
    policy = load_policy(policy_path)
    violations = (
        find_sod_violations(users, policy["sod_conflicts"])
        + find_privilege_violations(users, policy["privileged_roles"], policy["max_privileged_roles_per_user"])
    )
    campaign = build_campaign(users, violations, policy["privileged_roles"])

    os.makedirs(out_dir, exist_ok=True)
    write_csv(violations, os.path.join(out_dir, "violations.csv"),
              ["user_id", "name", "manager", "rule_id", "severity", "detail"])
    write_csv(campaign, os.path.join(out_dir, "campaign.csv"),
              ["reviewer", "user_id", "name", "entitlement", "privileged", "flagged_by", "decision"])
    return violations, campaign


def main(argv=None):
    parser = argparse.ArgumentParser(description="SoD and privilege access review")
    parser.add_argument("--entitlements", required=True)
    parser.add_argument("--policy", required=True)
    parser.add_argument("--out-dir", default="output")
    args = parser.parse_args(argv)

    violations, campaign = run(args.entitlements, args.policy, args.out_dir)
    reviewers = len({r["reviewer"] for r in campaign})
    print(f"Violations: {len(violations)}")
    print(f"Campaign: {len(campaign)} entitlement(s) across {reviewers} reviewer(s)")
    print(f"Written to {args.out_dir}/")
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main())
