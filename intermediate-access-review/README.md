# Intermediate: access review automation

Builds on the entry level lifecycle audit. Instead of asking whether an account should exist, this project asks whether the access a person holds is appropriate. It does two things that access governance teams run every quarter:

1. **Segregation of duties (SoD):** flags people who hold two entitlements that should never sit with one person, such as creating a vendor and approving its payment.
2. **Privilege limits:** flags people who hold more privileged roles than policy allows.

It then builds an access review campaign: one row per entitlement, grouped by the manager who must certify it, with flagged items marked so reviewers see the risky ones first.

## Files

- `policy.json`: privileged roles, the per-user privilege limit, and SoD rules. Policy is data, so the rules can change without changing code.
- `data/entitlements.csv`: `user_id,name,manager,application,role` (fictional sample data)
- `access_review.py`: the review engine
- `tests/test_access_review.py`: unit and end-to-end tests

## Run it

```bash
python3 access_review.py --entitlements data/entitlements.csv \
    --policy policy.json --out-dir output
```

Outputs:

- `output/violations.csv`: user, rule ID, severity, and the reason
- `output/campaign.csv`: reviewer, user, entitlement, privileged flag, flagged-by, and an empty `decision` column for the reviewer to complete

The script exits with code 1 when any violation is found.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Design notes

- **Policy as data.** SoD rules and privileged roles live in `policy.json`, so a control owner can review and change them without touching code.
- **Set based SoD check.** A conflict fires only when the user holds every entitlement in the rule, which avoids false positives from partial matches.
- **Review first, remediate second.** The campaign file is designed for a manager to certify, which is how real access reviews work. Revocation is a separate step that should follow the review decision.

## Possible next steps

- Connect to Microsoft Graph or an SCIM export instead of CSV
- Add a time limit on privileged role assignments and flag expired ones
- Track review decisions over time to show a completion rate for audit evidence
