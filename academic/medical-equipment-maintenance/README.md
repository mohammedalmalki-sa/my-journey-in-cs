# Medical Equipment Maintenance System

A runnable relational database learning project for tracking equipment, maintenance
requests, technicians, suppliers and maintenance records. This portfolio edition
is an **AI-assisted, privacy-safe adaptation** of the Introduction to Databases
team coursework at the University of Jeddah, not the original team submission.
The documented coursework contribution was the introduction, entity/attribute
definitions, logical modeling and SQL coding. This edition is being studied and
independently validated by the student; no production deployment or independent
authorship of the full team submission is claimed.

The original report used Oracle SQL/PLSQL. This adaptation uses SQLite 3.37+ for
reproducible local execution and tests without an Oracle server. The two distinct
procedure behaviors are implemented as parameterized Python database operations.
All fixtures are synthetic; no original PDF, university ID, teammate details,
real contact information, or hospital information is included.

## Model

```mermaid
erDiagram
    SUPPLIER ||--o{ EQUIPMENT : supplies
    EQUIPMENT ||--o{ MAINTENANCE_REQUEST : has
    MAINTENANCE_REQUEST ||--o{ MAINTENANCE_RECORD : contains
    TECHNICIAN ||--o{ MAINTENANCE_RECORD : performs
```

| Entity | Primary key | Purpose |
| --- | --- | --- |
| Supplier | supplier_id | Supplier contact and contract expiry |
| Equipment | equipment_id | Asset model, unique serial, department, availability, dates, supplier |
| Maintenance request | request_id | Asset issue, priority, request date and workflow |
| Technician | technician_id | Fictional technician contact and specialty |
| Maintenance record | record_id | Work execution, dates, technician and precise cost |

## Getting started

Requirements: Python 3.10+ with SQLite 3.37+ (standard library only).
Check the installed version with
`python -c "import sqlite3; print(sqlite3.sqlite_version)"`.
From this directory, run:

```sh
python maintenance.py --db demo.db init
python maintenance.py --db demo.db check
python maintenance.py --db demo.db report active_equipment
python maintenance.py --db demo.db report request_counts
python maintenance.py --db demo.db report requests_with_equipment
python maintenance.py --db demo.db report technicians_by_department --department Radiology
python maintenance.py --db demo.db details 101
python maintenance.py --db demo.db status 1001 Completed
python maintenance.py --db demo.db check
python -m unittest discover -s tests -v
```

The program prints JSON for reports, details, status changes and integrity
checks. Initialization creates a new database only; it refuses to overwrite an
existing file. On subsequent runs, choose another unused filename to reset the
demo or keep the existing DB. The CLI never silently creates a missing DB.

Expected initial demo counts: 4 suppliers, 8 equipment assets, 6 requests,
4 technicians and 6 maintenance records. Equipment 107 and 108 have zero
requests; equipment 101 has two records associated with one request.
Record 2004 precedes record 2001 in the descending-date details report.
Request 1001 can be completed; 1002 cannot be completed until its open record
is closed.

## Request workflow and integrity

```mermaid
stateDiagram-v2
    [*] --> Pending
    Pending --> InProgress
    InProgress --> Completed
    state "In Progress" as InProgress
```

- Requests begin Pending. Starting work moves them to In Progress.
- Records may only be added to an In Progress request.
- Completion requires at least one record and an end date for every record.
- Completed records are protected from update and deletion in this model.
- Input is checked using NOT NULL, UNIQUE, CHECK, foreign keys and triggers.
- Dates use ISO YYYY-MM-DD and calendar validation. Purchase, request,
  start and end date ordering is checked on relevant inserts and updates.
- Phone and serial fields are text; cost_minor stores integer halalas
  (100 halalas = 1 SAR), not floating-point values.
- Reports include zero-request equipment; status and detail inputs use SQL
  parameters. Transaction ownership stays with the caller.
- Every CLI connection enables foreign keys and recursive triggers.
  Enable both PRAGMAs on and before changes from any external SQLite client.
- Asset availability and individual request workflow are separate status fields.
  This educational model does not automatically change asset availability.

## File structure

| File | Description |
| --- | --- |
| sql/schema.sql | Five strict tables, indexes and integrity triggers |
| sql/seed.sql | Fictional demo records and valid workflow transitions |
| sql/queries.sql | Four coursework-related reports with parameterized department |
| maintenance.py | CLI, history retrieval, status update, and integrity checks |
| tests/test_maintenance.py | Automated unit and end-to-end tests |
| REVIEW.md | Source mapping, changes, and validation limits |

## Scope and limitations

This is a local database demonstration, not a hospital application or medical
device monitoring/control system. It provides no authentication, authorization,
access audit trail, backup system, encryption, multi-user operational controls
or healthcare compliance guarantee. Do not enter real patient, facility, or
employee information. The original Oracle SQL and PL/SQL were reviewed from
the report screenshots, but were not executed against Oracle; only the SQLite
adaptation and tests below were run. The added workflow rules are explicit
portfolio design decisions, not claimed requirements of the original course.

Tested with Python 3.12.16 and SQLite 3.55.0: 32 automated tests passed locally,
including workflow, integrity, invalid data, transactions and CLI cases.
This is evidence of tested behavior, not proof that all possible defects are absent.
