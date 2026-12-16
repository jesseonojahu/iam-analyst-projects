# Entry level: IAM lifecycle audit

A small Python tool that compares an HR feed with an Active Directory export and reports identity hygiene issues. This is the first step on the path to the intermediate access review project in `../intermediate-access-review`.

## What it checks

| Issue | Severity | Meaning |
|---|---|---|
| `LEAVER_ACCOUNT_ENABLED` | critical | Account is enabled but the person is a leaver or is not in HR at all |
| `JOINER_MISSING_ACCOUNT` | high | Active in HR but no directory account exists |
| `MOVER_DEPARTMENT_MISMATCH` | medium | Department in AD does not match HR, so a move was not reflected |
| `DORMANT_ACCOUNT` | medium | Enabled account with no logon inside the dormancy window (default 90 days) |
| `NEVER_LOGGED_ON` | low | Enabled account with no recorded logon |

Privileged group membership (Domain Admins and similar) is included in the export so the report can be extended to flag privileged accounts that belong to leavers or dormant users.

## Input files

- `data/hr_feed.csv`: `employee_id,name,department,status` (status is `active` or `leaver`)
- `data/ad_export.csv`: `employee_id,sam_account,department,enabled,last_logon,groups`

The sample data is fictional and was written to trigger every rule.

## Run it

```bash
python3 iam_audit.py --hr data/hr_feed.csv --ad data/ad_export.csv \
    --as-of 2026-12-16 --out findings.csv --fail-on high
```

`--fail-on high` returns exit code 1 when any high or critical finding exists, so the script can run in a scheduled job or CI pipeline.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

No third-party packages are needed.

## Why it matters

Most access risk in an organisation comes from lifecycle failures: leavers keeping access, movers keeping old access, and joiners never getting it. This tool shows the core comparison that identity governance platforms automate.
