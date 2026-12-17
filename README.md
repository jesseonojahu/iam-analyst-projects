# IAM analyst projects

A three step portfolio project that shows progression from identity hygiene to access governance to identity automation.

| Level | Project | What it shows |
|---|---|---|
| Entry | [`entry-level-iam-lifecycle-audit`](entry-level-iam-lifecycle-audit/) | Joiner, mover and leaver checks between an HR feed and Active Directory |
| Intermediate | [`intermediate-access-review`](intermediate-access-review/) | Segregation of duties, privilege limits, and a manager access review campaign |
| Advanced | [`advanced-iam-provisioning`](advanced-iam-provisioning/) | Automated joiner, mover and leaver provisioning with dry run, safety rules and an audit trail |

All three use only the Python standard library, run on sample data, and include tests.

```bash
python3 -m unittest discover -s entry-level-iam-lifecycle-audit/tests -v
python3 -m unittest discover -s intermediate-access-review/tests -v
python3 -m unittest discover -s advanced-iam-provisioning/tests -v
```

All sample data is fictional.

## Documentation project

| Project | What it shows |
|---|---|
| [`northwind-entra-hybrid-lab`](northwind-entra-hybrid-lab/) | Write-up of an Entra ID and hybrid Active Directory lab, aligned to SC-300 |
