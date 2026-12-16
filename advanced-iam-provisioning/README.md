# Advanced: joiner, mover and leaver provisioning

The most advanced project in this series. The first two projects check identity data and certify access. This one changes it: it takes HR events and makes the matching directory changes, safely and with a full audit trail. This is the job of an identity provisioning engineer or IAM analyst who owns the automation.

## What it does

HR sends one event per change, as JSON lines:

| Event | Directory change |
|---|---|
| `joiner` | Creates an enabled account and gives it the baseline groups for the department |
| `mover` | Updates the department, removes the old department's baseline groups, adds the new ones |
| `leaver` | Disables the account and removes its groups, and records any privileged groups removed |

## Safety rules

- **Dry run by default.** Nothing changes unless `--apply` is given, and `--apply` must name a separate output file, so the input is never overwritten.
- **Disable, never delete.** Leavers keep their account record for audit and mailbox handover.
- **Custom groups are kept.** A mover only loses groups that belong to the old department's baseline. Project groups stay.
- **Rejected, not guessed.** Events with no matching account, a duplicate joiner, or an unknown type are reported with a reason.
- **Idempotent.** Replaying the same events makes no further changes.
- **Audit trail.** Every applied change is appended to a JSON lines audit log with a timestamp, the line number of the event, and the action.

## Files

- `data/hr_events.jsonl`: sample HR events, including one of each kind of rejection
- `data/directory.json`: sample directory state (stands in for Active Directory or Entra ID)
- `data/roles.json`: baseline groups per department (the role catalogue)
- `provisioner.py`: the provisioning engine
- `tests/test_provisioner.py`: unit and end-to-end tests

## Run it

Dry run, which prints the plan and changes nothing:

```bash
python3 provisioner.py --events data/hr_events.jsonl \
    --directory data/directory.json --roles data/roles.json
```

Apply, writing the updated directory and the audit log:

```bash
python3 provisioner.py --events data/hr_events.jsonl \
    --directory data/directory.json --roles data/roles.json \
    --audit audit.jsonl --apply --out-directory directory.updated.json
```

The script exits with code 1 when any event is rejected, so a pipeline can flag it.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

## Design notes

- **Plan, then apply.** `plan_event` is a pure function that decides what should change. `apply_action` is the only code that writes. This makes the dry run exact, because it uses the same planning code as the real run.
- **Baselines are data.** Joiner and mover rules come from `roles.json`, so access policy can change without editing code.
- **Privileged removals are visible.** When a leaver held Domain Admins or similar, the audit record says so, so a reviewer can confirm it was intended.

## Next steps for production

- Replace the JSON directory with Microsoft Graph or Active Directory calls, keeping the same plan and apply split
- Run from a scheduler that reads the HR feed and holds the audit log in tamper-evident storage
- Add a manager notification for each change
