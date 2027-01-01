# Defensive Lab Runbook

## 1. Monitoring environment

**Status: planned, not deployed.** Use a disposable, isolated lab network with snapshots. Suggested roles: Windows endpoint, Linux endpoint, and monitoring host. Choose a supported version of Wazuh or Elastic; follow the vendor's current installation documentation. Avoid port forwarding or production connections.

Document VM versions, limited access, log sources and timestamps. Start with authorized events such as a benign file edit, a local login/logout or a service restart. Validate source identification, UTC timestamp, event parsing and delivery. Capture a screenshot and export only synthetic/sanitized records. Compare anticipated events to observed events.

## 2. Network traffic

Run the offline synthetic CSV exercise first. Next, capture traffic only on a test interface you control, using Wireshark. Identify a DNS query/reply and a local test connection; explain what the packet headers demonstrate and whether encryption limits payload visibility. Record relevant frame numbers. Do not capture third-party traffic. Convert reviewed packet metadata to the documented CSV columns; do not interpret protocol counts as maliciousness.

## 3. Windows and Linux hardening review

**Checklist only; no settings are changed by this repository.** Record current configuration, risk, proposed control, authorization, backup/snapshot, verification and rollback before applying changes.

| System | Review | Evidence |
| --- | --- | --- |
| Linux | update status, account privileges, SSH configuration, listening services, firewall policy, log persistence | Read-only local inventory, approved change and retest |
| Windows | update status, Defender status, firewall profiles, local administrators, audit policy, event forwarding | Read-only local inventory, approved change and retest |
| Both | time sync, unnecessary services, secret handling and backup | baseline comparison and rationale |

Examples of read-only inspection in owned VMs: Linux `id`, `ss -lnt`, `systemctl --failed`; Windows PowerShell `Get-NetFirewallProfile` and `Get-MpComputerStatus`. Some commands require appropriate privileges. Inspect only what is permitted. Do not publish usernames, internal addresses, machine names, or credentials.

## 4. Detection and response

Label each fixture as expected positive or negative, record detection rule ID, timestamp and actual result, and explain false positives. Review the associated evidence before assigning severity. Document a simulated containment decision instead of automatically modifying a host.

## 5. Completion gate

A lab milestone is independently demonstrated when the learner can reproduce the setup, explain the logic, rerun tests, modify a small component without copying a solution, and articulate the limitations. Record the date and actual results in a report; leave unperformed steps explicitly pending.
