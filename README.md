# IAM analyst projects

A two step portfolio project that shows progression from identity hygiene to access governance.

| Level | Project | What it shows |
|---|---|---|
| Entry | [`entry-level-iam-lifecycle-audit`](entry-level-iam-lifecycle-audit/) | Joiner, mover and leaver checks between an HR feed and Active Directory |
| Intermediate | [`intermediate-access-review`](intermediate-access-review/) | Segregation of duties, privilege limits, and a manager access review campaign |

Both projects use only the Python standard library, run on sample data, and include tests.

```bash
python3 -m unittest discover -s entry-level-iam-lifecycle-audit/tests -v
python3 -m unittest discover -s intermediate-access-review/tests -v
```

All sample data is fictional.
