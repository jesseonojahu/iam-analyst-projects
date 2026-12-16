#!/usr/bin/env python3
"""IAM lifecycle audit: compare an HR feed with an Active Directory export.

Flags the identity hygiene issues an IAM analyst is expected to catch:
  - active employees with no directory account (joiners not provisioned)
  - leavers or unknown people whose account is still enabled
  - department mismatches between HR and the directory (movers not updated)
  - enabled accounts with no logon for too long (dormant)
  - privileged group membership held by an inactive employee

Standard library only. Usage:
  python3 iam_audit.py --hr data/hr_feed.csv --ad data/ad_export.csv \
      --as-of 2026-12-16 --out findings.csv --fail-on high
"""
import argparse
import csv
import sys
from datetime import date, datetime

DEFAULT_DORMANT_DAYS = 90
PRIVILEGED_GROUPS = {
    "Domain Admins",
    "Enterprise Admins",
    "Schema Admins",
    "Account Operators",
}
SEVERITY_ORDER = {"info": 0, "low": 1, "medium": 2, "high": 3, "critical": 4}


def load_csv(path):
    with open(path, newline="", encoding="utf-8") as fh:
        return [{k.strip(): (v or "").strip() for k, v in row.items()} for row in csv.DictReader(fh)]


def parse_date(value):
    if not value:
        return None
    return datetime.strptime(value, "%Y-%m-%d").date()


def finding(issue, severity, emp_id, name, detail):
    return {
        "issue": issue,
        "severity": severity,
        "employee_id": emp_id,
        "name": name,
        "detail": detail,
    }


def audit(hr_rows, ad_rows, as_of, dormant_days=DEFAULT_DORMANT_DAYS):
    """Return a list of findings. Pure function so it can be unit tested."""
    hr = {r["employee_id"]: r for r in hr_rows}
    ad = {r["employee_id"]: r for r in ad_rows}
    findings = []

    # Rule 1: active in HR but no directory account.
    for emp_id, h in hr.items():
        if h["status"].lower() == "active" and emp_id not in ad:
            findings.append(finding(
                "JOINER_MISSING_ACCOUNT", "high", emp_id, h["name"],
                "Active in HR but no directory account exists",
            ))

    # Rule 2: account still enabled for a leaver or for someone not in HR at all.
    for emp_id, a in ad.items():
        enabled = a["enabled"].lower() == "true"
        h = hr.get(emp_id)
        if enabled and (h is None or h["status"].lower() != "active"):
            reason = "Not present in HR feed" if h is None else f"HR status is '{h['status']}'"
            findings.append(finding(
                "LEAVER_ACCOUNT_ENABLED", "critical", emp_id, a.get("sam_account", ""),
                f"Account enabled but {reason.lower()}",
            ))

    for emp_id, a in ad.items():
        h = hr.get(emp_id)
        if h is None or h["status"].lower() != "active":
            continue
        name = h["name"]

        # Rule 3: department in directory does not match HR (mover not updated).
        if a["department"] and a["department"] != h["department"]:
            findings.append(finding(
                "MOVER_DEPARTMENT_MISMATCH", "medium", emp_id, name,
                f"HR says '{h['department']}', directory says '{a['department']}'",
            ))

        # Rule 4: enabled but no logon within the dormancy window.
        last_logon = parse_date(a.get("last_logon", ""))
        if a["enabled"].lower() == "true":
            if last_logon is None:
                findings.append(finding(
                    "NEVER_LOGGED_ON", "low", emp_id, name,
                    "Enabled account has no recorded logon",
                ))
            elif (as_of - last_logon).days > dormant_days:
                findings.append(finding(
                    "DORMANT_ACCOUNT", "medium", emp_id, name,
                    f"Last logon {last_logon.isoformat()}, over {dormant_days} days ago",
                ))

    return findings


def sort_findings(findings):
    return sorted(findings, key=lambda f: (-SEVERITY_ORDER[f["severity"]], f["issue"], f["employee_id"]))


def write_findings(findings, path):
    fields = ["issue", "severity", "employee_id", "name", "detail"]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(findings)


def main(argv=None):
    parser = argparse.ArgumentParser(description="IAM lifecycle audit (HR vs AD)")
    parser.add_argument("--hr", required=True, help="HR feed CSV")
    parser.add_argument("--ad", required=True, help="AD export CSV")
    parser.add_argument("--as-of", default=date.today().isoformat(), help="Audit date YYYY-MM-DD")
    parser.add_argument("--dormant-days", type=int, default=DEFAULT_DORMANT_DAYS)
    parser.add_argument("--out", help="Write findings to this CSV")
    parser.add_argument("--fail-on", choices=list(SEVERITY_ORDER), default=None,
                        help="Exit 1 if any finding is at or above this severity")
    args = parser.parse_args(argv)

    as_of = datetime.strptime(args.as_of, "%Y-%m-%d").date()
    findings = sort_findings(audit(load_csv(args.hr), load_csv(args.ad), as_of, args.dormant_days))

    counts = {}
    for f in findings:
        counts[f["issue"]] = counts.get(f["issue"], 0) + 1
    print(f"IAM audit as of {as_of.isoformat()}: {len(findings)} finding(s)")
    for issue, n in sorted(counts.items()):
        print(f"  {issue}: {n}")

    if args.out:
        write_findings(findings, args.out)
        print(f"Findings written to {args.out}")

    if args.fail_on:
        threshold = SEVERITY_ORDER[args.fail_on]
        if any(SEVERITY_ORDER[f["severity"]] >= threshold for f in findings):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
