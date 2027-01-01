# Cyber Defense Engineering Lab

An offline, authorized learning workspace connecting defensive data collection, network analysis, detection, investigation and remediation. The starter tooling, templates and synthetic examples are AI-assisted. This is **not a deployed SOC, internship, or completed student certification**.

## Architecture

```mermaid
flowchart TD
    A[Owned Windows or Linux lab] --> B[Planned log collection / SIEM]
    C[Authorized PCAP or synthetic network CSV] --> E[Offline analysis]
    D[Endpoint integrity JSONL] --> F[Rust detection engine]
    B -. Planned integration .-> F
    F --> E
    E --> G[Java case management and written investigation]
    G --> H[Hardening and validation plan]
```

## Run the offline exercises

Requirements: Python 3.10+; no third-party dependencies or network access.

```sh
cd labs/cyber-defense
python3 -m unittest discover -s tests -v
python3 analyze_lab.py alerts fixtures/alerts.jsonl
python3 analyze_lab.py network fixtures/network.csv
```

The supplied fixtures are synthetic and use documentation-reserved IP addresses. They contain four alert rows (three medium, one high) and six synthetic network rows (1,654 bytes). They are not evidence of an attack or captured packets.

Outputs include input SHA-256, counts by rule/severity or protocol/destination and a scope note. The alert summarizer accepts actual exported lab JSONL from the companion detection engine if it contains the required ID, rule and severity fields. Each alert must have a distinct ID. Network CSV input requires frame, src, dst, protocol and bytes columns.

## Learning milestones

| Area | Status | Deliverable after independent practice |
| --- | --- | --- |
| Monitoring lab | Planned | Isolated Windows/Linux VMs, authorized log collection and documented verification |
| Network traffic | Starter fixture and offline analysis | Owned or explicitly authorized PCAP, packet interpretation and limitations |
| Detection | Existing Rust prototype | Labeled positive/negative fixtures, tuning results and rule reasoning |
| Incident investigation | Template ready; Java prototype available | Lab case, evidence hashes, UTC timeline, decision and remediation |
| Hardening | Checklist ready | Before/after settings, validation and rollback notes |
| Automation | Python starter and tests | Independently extended script with test coverage and reproducible outputs |
| Secure programming | Academic Rust + MIPS foundation | Independently explained and tested input validation/error handling |

See [lab runbook](runbook.md) and [investigation template](investigation-template.md).

## Integrated exercise

1. Build and run the [C file integrity monitor](https://github.com/mohammedalmalki-sa/endpoint-integrity-agent) against a disposable local directory.
2. Make an intentional, benign file change and save JSONL output. The monitor returning code 1 means a change, not a failure.
3. Use the [Rust detection engine](https://github.com/mohammedalmalki-sa/detection-engine) to ingest the file, export alerts as JSONL, and summarize those with the offline Python tool.
4. Review each alert and record an evidence reference in [Defense Desk](https://github.com/mohammedalmalki-sa/security-incident-management).
5. Write what was observed, what remains uncertain, and what a safe response would be. Do not treat a rule match as proof of compromise.
6. Record actual commands and outputs. Keep lab data outside the repository unless it is synthetic or sanitized and authorized for publication.

## Limits

No real endpoint, production traffic, customer data, or web scanning is included. The offline helper is not a SIEM or forensic acquisition tool. A SHA-256 digest records bytes, not identity or chain of custody. The starter work does not establish the student's independent proficiency; complete and explain the exercises before claiming them as skills.
