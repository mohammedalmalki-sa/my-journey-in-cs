# Review and validation

## Source mapping

The privately supplied 24-page university team report was reviewed without
republishing it. Pages 13–17 show the five SQL table definitions and example
inserts; pages 18–19 show four reports; pages 20–23 show retrieval and status
update procedures and execution examples. The task allocation on page 24
documents the student's contribution to the introduction, entities/attributes,
logical modeling and coding. Original diagrams, classmates' work, contact
information and submission files are intentionally excluded. The fresh ERD
in the README is a simplified representation of the implemented foreign keys.

## Review findings and changes

| Review finding | Portfolio adaptation |
| --- | --- |
| Supplier telephone and asset serial numbers were stored as numbers; leading zeroes and identifier characters can be lost | Store them as text; enforce unique serial numbers |
| Most screenshot fields lacked explicit required-value, status and range checks | Required fields, STRICT tables, positive identifiers, valid domain values, date checks and nonnegative cost |
| The request-count report grouped only request rows | LEFT JOIN with COUNT(request_id), including zero-request assets |
| Original seed and status examples showed different request states; some pending requests had completed work records | New synthetic fixtures follow a defined Pending → In Progress → Completed lifecycle |
| The original status procedure accepted arbitrary text and could update zero rows silently | Validate status, report missing ID and enforce transition rules at the DB layer |
| Status update procedure committed internally | Keep transaction ownership with the caller so related changes can be rolled back |
| Original retrieval procedure was revised to sort by date | Use the revised behavior with a deterministic ID tie-breaker, and distinguish an unknown asset from an existing asset with no records |
| Telephone/contact data and academic identifiers may be personal or third-party information | Use fictional fixtures and reserved example.invalid emails; no original report is published |
| Oracle-specific syntax and some truncated screenshots cannot be verified by running Oracle here | Reimplement behavior in SQLite using integer minor units for precise currency, standard SQL and parameterized Python operations; explicitly label the change in dialect |

## Validation

Run from the project directory:

```sh
python -m unittest discover -s tests -v
```

Local result: 32 tests passed with Python 3.12.16 / SQLite 3.55.0.
The tests cover schema counts, referential integrity, required fields, duplicate
identifiers, date and cost constraints, all four reports, missing IDs, input
parameterization, request lifecycle and record protection, transaction rollback
and CLI initialization/safety. A fresh demonstration DB also passed integrity,
foreign-key and workflow checks, with a valid status update and a rejected
attempt to complete an open record.

The tests validate the implementation in this repository, not the original
Oracle report. Oracle-specific syntax, real-world hospital business rules,
security authorization, production-scale concurrency and every possible input
have not been verified. The code is intended for study.
