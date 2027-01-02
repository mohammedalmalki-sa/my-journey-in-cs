"""Runnable, local SQLite adaptation of the database coursework."""
from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

SQL = Path(__file__).resolve().parent / "sql"
STATUSES = ("Pending", "In Progress", "Completed")


def connect(database: str | Path = ":memory:", *, existing: bool = False) -> sqlite3.Connection:
    """Always enable FK enforcement; non-init commands must not create a database."""
    if sqlite3.sqlite_version_info < (3, 37, 0):
        raise RuntimeError("SQLite 3.37+ is required for STRICT tables")
    if existing:
        uri = Path(database).resolve().as_uri() + "?mode=rw"
        conn = sqlite3.connect(uri, uri=True)
    else:
        conn = sqlite3.connect(database)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA recursive_triggers = ON")
    return conn


def initialize(conn: sqlite3.Connection) -> None:
    """Initialize a new database with synthetic data only."""
    conn.executescript((SQL / "schema.sql").read_text(encoding="utf-8"))
    try:
        conn.executescript((SQL / "seed.sql").read_text(encoding="utf-8"))
    except sqlite3.Error:
        conn.rollback()
        raise


def report_queries() -> dict[str, str]:
    """Read the four named, versioned SQL statements from the coursework adaptation."""
    queries: dict[str, str] = {}
    name: str | None = None
    lines: list[str] = []
    for line in (SQL / "queries.sql").read_text(encoding="utf-8").splitlines():
        if line.startswith("-- name: "):
            if name:
                queries[name] = "\n".join(lines).strip()
            name = line.removeprefix("-- name: ").strip()
            lines = []
        elif name:
            lines.append(line)
    if name:
        queries[name] = "\n".join(lines).strip()
    return queries


def run_report(conn: sqlite3.Connection, name: str, department: str = "Radiology") -> list[dict]:
    queries = report_queries()
    if name not in queries:
        raise ValueError(f"Unknown report: {name}")
    params = {"department": department} if name == "technicians_by_department" else {}
    return [dict(row) for row in conn.execute(queries[name], params)]


def get_maintenance_details(conn: sqlite3.Connection, equipment_id: int) -> list[dict]:
    """Equivalent of the original Get_Maintenance_Details PL/SQL procedure."""
    if conn.execute("SELECT 1 FROM equipment WHERE equipment_id = ?", (equipment_id,)).fetchone() is None:
        raise LookupError(f"Equipment {equipment_id} not found")
    rows = conn.execute(
        """SELECT mr.record_id, mr.request_id, mr.technician_id,
                  mr.start_date, mr.end_date, mr.actions_taken, mr.cost_minor
           FROM maintenance_record AS mr
           JOIN maintenance_request AS r ON r.request_id = mr.request_id
           WHERE r.equipment_id = ?
           ORDER BY mr.start_date DESC, mr.record_id DESC""",
        (equipment_id,),
    )
    return [dict(row) for row in rows]


def modify_request_status(conn: sqlite3.Connection, request_id: int, new_status: str) -> str:
    """Equivalent of Modify_Request_Status; DB triggers enforce transitions.

    The caller owns the transaction, allowing multiple operations to be rolled back.
    """
    if new_status not in STATUSES:
        raise ValueError(f"Invalid status: {new_status}")
    result = conn.execute(
        "UPDATE maintenance_request SET status = ? WHERE request_id = ? RETURNING status",
        (new_status, request_id),
    ).fetchall()
    if not result:
        raise LookupError(f"Maintenance request {request_id} not found")
    return str(result[0]["status"])


def check_integrity(conn: sqlite3.Connection) -> None:
    """Verify physical DB integrity and active foreign-key enforcement."""
    if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise RuntimeError("Foreign-key enforcement is disabled")
    if conn.execute("PRAGMA recursive_triggers").fetchone()[0] != 1:
        raise RuntimeError("Recursive trigger enforcement is disabled")
    if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
        raise RuntimeError("SQLite integrity check failed")
    if conn.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise RuntimeError("Foreign-key integrity check failed")
    violations = conn.execute(
        """SELECT r.request_id
           FROM maintenance_request r
           JOIN equipment e ON r.equipment_id = e.equipment_id
           WHERE r.request_date < e.purchase_date
              OR EXISTS (SELECT 1 FROM maintenance_record m
                         WHERE m.request_id = r.request_id AND m.start_date < r.request_date)
              OR (r.status = 'Pending' AND EXISTS (
                    SELECT 1 FROM maintenance_record m WHERE m.request_id = r.request_id))
              OR (r.status = 'Completed' AND (
                    NOT EXISTS (SELECT 1 FROM maintenance_record m WHERE m.request_id = r.request_id)
                    OR EXISTS (SELECT 1 FROM maintenance_record m
                               WHERE m.request_id = r.request_id AND m.end_date IS NULL)))
           LIMIT 1"""
    ).fetchone()
    if violations:
        raise RuntimeError(f"Maintenance workflow integrity failed for request {violations[0]}")


def create_database(path: Path) -> None:
    # Exclusive creation avoids silently overwriting an existing database.
    with path.open("xb"):
        pass
    try:
        with closing(connect(path)) as conn:
            initialize(conn)
            check_integrity(conn)
    except Exception:
        path.unlink(missing_ok=True)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=Path("maintenance.db"))
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("init", help="Create a new DB with synthetic fixtures (never overwrites)")
    reports = sub.add_parser("report")
    reports.add_argument("name", choices=tuple(report_queries()))
    reports.add_argument("--department", default="Radiology")
    details = sub.add_parser("details")
    details.add_argument("equipment_id", type=int)
    status = sub.add_parser("status")
    status.add_argument("request_id", type=int)
    status.add_argument("new_status", choices=STATUSES)
    sub.add_parser("check", help="Run integrity and foreign-key checks")
    args = parser.parse_args(argv)
    try:
        if args.command == "init":
            create_database(args.db)
            print(f"Created {args.db}")
            return 0
        with closing(connect(args.db, existing=True)) as conn:
            with conn:
                if args.command == "report":
                    output = run_report(conn, args.name, args.department)
                elif args.command == "details":
                    output = get_maintenance_details(conn, args.equipment_id)
                elif args.command == "status":
                    output = {"request_id": args.request_id, "status": modify_request_status(conn, args.request_id, args.new_status)}
                else:
                    check_integrity(conn)
                    output = {"integrity": "ok", "foreign_keys": "ok", "workflow": "ok"}
            print(json.dumps(output, indent=2, ensure_ascii=False))
        return 0
    except (OSError, sqlite3.Error, ValueError, LookupError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
