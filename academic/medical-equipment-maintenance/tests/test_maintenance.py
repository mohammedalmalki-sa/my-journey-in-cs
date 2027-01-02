import sqlite3
import tempfile
import unittest
from contextlib import closing, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from maintenance import (
    check_integrity,
    connect,
    create_database,
    get_maintenance_details,
    initialize,
    main,
    modify_request_status,
    run_report,
)


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.conn = connect()
        initialize(self.conn)

    def tearDown(self):
        self.conn.close()

    def assert_rejected(self, sql, values=()):
        with self.assertRaises(sqlite3.IntegrityError):
            with self.conn:
                self.conn.execute(sql, values)

    def test_seed_and_integrity(self):
        counts = {}
        for name in ("supplier", "equipment", "maintenance_request", "technician", "maintenance_record"):
            counts[name] = self.conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        self.assertEqual(counts, {"supplier": 4, "equipment": 8, "maintenance_request": 6, "technician": 4, "maintenance_record": 6})
        check_integrity(self.conn)

    def test_active_equipment_sorted(self):
        self.assertEqual([x["equipment_id"] for x in run_report(self.conn, "active_equipment")], [107, 105, 108, 101, 103])

    def test_request_count_includes_zero(self):
        self.assertEqual([(x["equipment_id"], x["total_requests"]) for x in run_report(self.conn, "request_counts")], [(101, 1), (102, 1), (103, 1), (104, 1), (105, 1), (106, 1), (107, 0), (108, 0)])

    def test_request_counts_multiple(self):
        self.conn.execute("INSERT INTO maintenance_request (request_id,equipment_id,request_date,issue_description,priority) VALUES (1007,101,'2024-04-01','Other issue','Low')")
        self.assertEqual(run_report(self.conn, "request_counts")[0]["total_requests"], 2)

    def test_join(self):
        result = run_report(self.conn, "requests_with_equipment")
        self.assertEqual(len(result), 6)
        self.assertEqual((result[0]["request_id"], result[0]["equipment_name"]), (1001, "X-Ray Machine"))

    def test_nested_subqueries(self):
        self.assertEqual([x["technician_id"] for x in run_report(self.conn, "technicians_by_department")], [501, 504])
        self.assertEqual(run_report(self.conn, "technicians_by_department", "No such department"), [])

    def test_unknown_report_and_parameterized_department(self):
        with self.assertRaises(ValueError):
            run_report(self.conn, "missing")
        self.assertEqual(run_report(self.conn, "technicians_by_department", "Radiology' OR 1=1 --"), [])

    def test_details_order_and_empty(self):
        self.assertEqual([x["record_id"] for x in get_maintenance_details(self.conn, 101)], [2004, 2001])
        self.assertEqual(get_maintenance_details(self.conn, 108), [])

    def test_unknown_equipment_and_request(self):
        with self.assertRaises(LookupError):
            get_maintenance_details(self.conn, 999)
        with self.assertRaises(LookupError):
            modify_request_status(self.conn, 9999, "Completed")

    def test_phone_and_serial_preserve_leading_zero(self):
        phone = self.conn.execute("SELECT contact_number FROM supplier WHERE supplier_id=1").fetchone()[0]
        self.assertEqual(phone, "0000000001")
        self.assertEqual(self.conn.execute("SELECT serial_number FROM equipment WHERE equipment_id=101").fetchone()[0], "DEMO-000101")

    def test_invalid_supplier_fk(self):
        self.assert_rejected("UPDATE equipment SET supplier_id=999 WHERE equipment_id=101")

    def test_invalid_request_fk(self):
        self.assert_rejected("INSERT INTO maintenance_request VALUES (1007,999,'2024-04-01','Issue','Low','Pending')")

    def test_invalid_record_fk(self):
        self.assert_rejected("INSERT INTO maintenance_record VALUES (2010,1001,999,'2024-03-05',NULL,'Work',0)")

    def test_duplicate_serial(self):
        self.assert_rejected("UPDATE equipment SET serial_number='DEMO-000101' WHERE equipment_id=102")

    def test_required_fields(self):
        self.assert_rejected("UPDATE supplier SET name=NULL WHERE supplier_id=1")
        self.assert_rejected("UPDATE maintenance_request SET issue_description='  ' WHERE request_id=1001")

    def test_allowed_status_priority(self):
        self.assert_rejected("UPDATE equipment SET status='UNKNOWN' WHERE equipment_id=101")
        self.assert_rejected("UPDATE maintenance_request SET priority='Urgent' WHERE request_id=1001")
        with self.assertRaises(ValueError):
            modify_request_status(self.conn, 1001, "UNKNOWN")

    def test_invalid_date_and_warranty(self):
        self.assert_rejected("UPDATE supplier SET contract_expiry='2024-02-30' WHERE supplier_id=1")
        self.assert_rejected("UPDATE equipment SET warranty_expiry='2020-01-01' WHERE equipment_id=101")
        self.assert_rejected("UPDATE equipment SET purchase_date='2024-04-01' WHERE equipment_id=101")

    def test_request_before_purchase(self):
        self.assert_rejected("INSERT INTO maintenance_request VALUES (1007,101,'2020-01-01','Issue','Low','Pending')")

    def test_request_after_record_and_equipment_reassignment(self):
        self.assert_rejected("UPDATE maintenance_request SET request_date='2024-04-01' WHERE request_id=1001")
        self.assert_rejected("UPDATE maintenance_request SET equipment_id=102 WHERE request_id=1001")

    def test_record_dates_and_negative_cost(self):
        self.assert_rejected("INSERT INTO maintenance_record VALUES (2010,1001,501,'2024-01-01',NULL,'Work',0)")
        self.assert_rejected("INSERT INTO maintenance_record VALUES (2010,1001,501,'2024-03-05','2024-03-04','Work',0)")
        self.assert_rejected("INSERT INTO maintenance_record VALUES (2010,1001,501,'2024-03-05',NULL,'Work',-1)")
        self.assert_rejected("INSERT INTO maintenance_record VALUES (2010,1001,501,'2024-03-05',NULL,'Work',10.5)")

    def test_new_request_must_start_pending(self):
        self.assert_rejected("INSERT INTO maintenance_request VALUES (1007,101,'2024-04-01','Issue','Low','Completed')")

    def test_invalid_transition_and_open_records(self):
        self.assert_rejected("UPDATE maintenance_request SET status='Completed' WHERE request_id=1004")
        self.assert_rejected("UPDATE maintenance_request SET status='Completed' WHERE request_id=1002")
        self.assert_rejected("UPDATE maintenance_request SET status='Pending' WHERE request_id=1003")

    def test_cannot_complete_without_record(self):
        with self.conn:
            modify_request_status(self.conn, 1004, "In Progress")
        self.assert_rejected("UPDATE maintenance_request SET status='Completed' WHERE request_id=1004")

    def test_valid_lifecycle_and_idempotency(self):
        with self.conn:
            self.assertEqual(modify_request_status(self.conn, 1004, "In Progress"), "In Progress")
            self.conn.execute("INSERT INTO maintenance_record VALUES (2010,1004,504,'2024-03-13','2024-03-14','Fixed demo component',60000)")
            self.assertEqual(modify_request_status(self.conn, 1004, "Completed"), "Completed")
            self.assertEqual(modify_request_status(self.conn, 1004, "Completed"), "Completed")
        check_integrity(self.conn)

    def test_cannot_record_work_on_pending_or_completed(self):
        self.assert_rejected("INSERT INTO maintenance_record VALUES (2010,1004,504,'2024-03-13',NULL,'Work',0)")
        self.assert_rejected("INSERT INTO maintenance_record VALUES (2010,1003,504,'2024-03-13',NULL,'Work',0)")

    def test_protect_completed_record(self):
        self.assert_rejected("DELETE FROM maintenance_record WHERE record_id=2003")
        self.assert_rejected("UPDATE maintenance_record SET cost_minor=1 WHERE record_id=2003")
        self.assert_rejected("INSERT OR REPLACE INTO maintenance_record VALUES (2003,1001,504,'2024-03-13',NULL,'Work',0)")

    def test_record_reassignment_and_parent_deletion(self):
        self.assert_rejected("UPDATE maintenance_record SET request_id=1002 WHERE record_id=2001")
        self.assert_rejected("DELETE FROM maintenance_request WHERE request_id=1001")
        self.assert_rejected("DELETE FROM equipment WHERE equipment_id=101")
        self.assert_rejected("DELETE FROM supplier WHERE supplier_id=1")

    def test_caller_controls_commit_and_rollback(self):
        with self.assertRaises(RuntimeError):
            with self.conn:
                modify_request_status(self.conn, 1001, "Completed")
                raise RuntimeError("rollback")
        self.assertEqual(self.conn.execute("SELECT status FROM maintenance_request WHERE request_id=1001").fetchone()[0], "In Progress")

    def test_integrity_check_detects_disabled_constraints(self):
        self.conn.execute("PRAGMA foreign_keys=OFF")
        with self.assertRaises(RuntimeError):
            check_integrity(self.conn)


class CLITests(unittest.TestCase):
    def test_init_refuses_existing_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "demo.db"
            create_database(path)
            original = path.read_bytes()
            with self.assertRaises(FileExistsError):
                create_database(path)
            self.assertEqual(path.read_bytes(), original)
            with closing(connect(path, existing=True)) as conn:
                check_integrity(conn)

    def test_cli_end_to_end(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "demo.db"
            options = ["--db", str(path)]
            with redirect_stdout(StringIO()) as out, redirect_stderr(StringIO()) as err:
                self.assertEqual(main(options + ["init"]), 0)
                self.assertEqual(main(options + ["report", "request_counts"]), 0)
                self.assertEqual(main(options + ["details", "101"]), 0)
                self.assertEqual(main(options + ["status", "1001", "Completed"]), 0)
                self.assertEqual(main(options + ["check"]), 0)
                self.assertEqual(main(options + ["status", "1002", "Completed"]), 1)
            self.assertIn('"status": "Completed"', out.getvalue())
            self.assertIn("open maintenance records", err.getvalue())

    def test_cli_does_not_create_missing_database(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.db"
            with redirect_stderr(StringIO()):
                self.assertEqual(main(["--db", str(path), "check"]), 1)
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
