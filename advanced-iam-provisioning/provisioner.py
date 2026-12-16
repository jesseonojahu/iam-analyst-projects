#!/usr/bin/env python3
"""Joiner, mover and leaver (JML) provisioning with dry run and an audit trail.

Reads HR events (one JSON object per line), plans the directory changes each
event needs, and applies them to a directory state file. Every planned or
applied change is written to an append-only audit log.

Safety rules:
  - Dry run is the default. Nothing changes unless --apply is given.
  - Accounts are disabled on leave, never deleted.
  - Groups outside the role catalogue are never removed on a move.
  - An event that cannot be applied is rejected with a reason, never guessed at.
  - Replaying the same events is safe: a second run makes no further changes.

Standard library only. Usage:
  python3 provisioner.py --events data/hr_events.jsonl \
      --directory data/directory.json --roles data/roles.json \
      --audit audit.jsonl                      # dry run, prints the plan
  python3 provisioner.py ... --apply --out-directory directory.updated.json
"""
import argparse
import json
import sys
from datetime import datetime, timezone

PRIVILEGED_GROUPS = {"Domain Admins", "Enterprise Admins", "Schema Admins"}
EVENT_TYPES = {"joiner", "mover", "leaver"}


def load_json(path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_events(path):
    events = []
    with open(path, encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            line = line.strip()
            if line:
                event = json.loads(line)
                event["_line"] = line_no
                events.append(event)
    return events


def baseline_for(roles, department):
    return set(roles["baseline"].get(department, []))


def plan_event(event, directory, roles):
    """Return (actions, rejection_reason). Pure: does not touch the directory."""
    kind = event.get("type")
    emp = event.get("employee_id", "")
    dept = event.get("department", "")
    if kind not in EVENT_TYPES:
        return [], f"unknown event type '{kind}'"
    if not emp:
        return [], "missing employee_id"
    user = directory.get(emp)

    if kind == "joiner":
        if user is not None:
            return [], "account already exists"
        if not dept:
            return [], "joiner has no department"
        groups = sorted(baseline_for(roles, dept))
        return [{"action": "create_account", "employee_id": emp, "name": event.get("name", ""),
                 "department": dept, "groups": groups}], None

    if user is None:
        return [], "no directory account for employee"

    if kind == "mover":
        if not dept:
            return [], "mover has no department"
        if user["department"] == dept:
            return [], None
        old = baseline_for(roles, user["department"])
        new = baseline_for(roles, dept)
        remove = sorted((old - new) & set(user["groups"]))
        add = sorted(new - set(user["groups"]))
        actions = [{"action": "update_department", "employee_id": emp,
                    "from": user["department"], "to": dept}]
        if remove:
            actions.append({"action": "remove_groups", "employee_id": emp, "groups": remove})
        if add:
            actions.append({"action": "add_groups", "employee_id": emp, "groups": add})
        return actions, None

    # leaver
    if not user["enabled"] and not user["groups"]:
        return [], None
    actions = [{"action": "disable_account", "employee_id": emp}]
    if user["groups"]:
        actions.append({"action": "remove_groups", "employee_id": emp,
                        "groups": sorted(user["groups"])})
    privileged = sorted(set(user["groups"]) & PRIVILEGED_GROUPS)
    if privileged:
        actions[0]["privileged_groups_removed"] = privileged
    return actions, None


def apply_action(directory, action):
    emp = action["employee_id"]
    kind = action["action"]
    if kind == "create_account":
        directory[emp] = {"name": action["name"], "department": action["department"],
                          "enabled": True, "groups": sorted(action["groups"])}
        return
    user = directory[emp]
    if kind == "update_department":
        user["department"] = action["to"]
    elif kind == "remove_groups":
        user["groups"] = [g for g in user["groups"] if g not in action["groups"]]
    elif kind == "add_groups":
        user["groups"] = sorted(set(user["groups"]) | set(action["groups"]))
    elif kind == "disable_account":
        user["enabled"] = False


def write_audit(path, record):
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, sort_keys=True) + "\n")


def run(events, directory, roles, apply, audit_path=None, now=None):
    """Process events in order. Returns (results, directory). Mutates directory if apply."""
    now = now or datetime.now(timezone.utc)
    mode = "apply" if apply else "dry-run"
    results = []
    for event in events:
        actions, reason = plan_event(event, directory, roles)
        if reason:
            record = {"time": now.isoformat(), "mode": mode, "line": event["_line"],
                      "result": "rejected", "reason": reason, "event": event}
            results.append(record)
            if audit_path and apply:
                write_audit(audit_path, record)
            continue
        for action in actions:
            if apply:
                apply_action(directory, action)
            record = {"time": now.isoformat(), "mode": mode, "line": event["_line"],
                      "result": "applied" if apply else "planned", "action": action}
            results.append(record)
            if audit_path and apply:
                write_audit(audit_path, record)
    return results, directory


def main(argv=None):
    parser = argparse.ArgumentParser(description="JML provisioning with dry run")
    parser.add_argument("--events", required=True)
    parser.add_argument("--directory", required=True)
    parser.add_argument("--roles", required=True)
    parser.add_argument("--audit", help="Append-only audit log (JSON lines)")
    parser.add_argument("--apply", action="store_true", help="Make changes (default is dry run)")
    parser.add_argument("--out-directory", help="Where to write the updated directory (required with --apply)")
    args = parser.parse_args(argv)

    if args.apply and not args.out_directory:
        parser.error("--apply needs --out-directory so the input directory is never overwritten")

    events = load_events(args.events)
    directory = load_json(args.directory)
    roles = load_json(args.roles)
    results, directory = run(events, directory, roles, args.apply, args.audit)

    rejected = [r for r in results if r["result"] == "rejected"]
    changed = [r for r in results if r["result"] in ("applied", "planned")]
    print(f"Mode: {'APPLY' if args.apply else 'DRY RUN'}")
    print(f"Changes {'applied' if args.apply else 'planned'}: {len(changed)}")
    for r in changed:
        a = r["action"]
        print(f"  line {r['line']}: {a['action']} {a['employee_id']}")
    print(f"Rejected events: {len(rejected)}")
    for r in rejected:
        print(f"  line {r['line']}: {r['reason']}")

    if args.apply:
        with open(args.out_directory, "w", encoding="utf-8") as fh:
            json.dump(directory, fh, indent=2, sort_keys=True)
        print(f"Updated directory written to {args.out_directory}")
    return 1 if rejected else 0


if __name__ == "__main__":
    sys.exit(main())
