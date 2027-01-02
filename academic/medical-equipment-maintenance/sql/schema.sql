-- SQLite 3.37+: reproducible portfolio adaptation of the Oracle coursework.
PRAGMA foreign_keys = ON;
PRAGMA recursive_triggers = ON;

CREATE TABLE supplier (
    supplier_id INTEGER PRIMARY KEY CHECK (supplier_id > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 100),
    contact_number TEXT NOT NULL CHECK (length(trim(contact_number)) BETWEEN 1 AND 30),
    email TEXT NOT NULL CHECK (length(trim(email)) BETWEEN 3 AND 254),
    contract_expiry TEXT NOT NULL CHECK (date(contract_expiry, '+0 days') IS contract_expiry)
) STRICT;

CREATE TABLE equipment (
    equipment_id INTEGER PRIMARY KEY CHECK (equipment_id > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 100),
    category TEXT NOT NULL CHECK (length(trim(category)) > 0),
    model TEXT NOT NULL CHECK (length(trim(model)) > 0),
    serial_number TEXT NOT NULL UNIQUE CHECK (length(trim(serial_number)) > 0),
    department TEXT NOT NULL CHECK (length(trim(department)) > 0),
    status TEXT NOT NULL CHECK (status IN ('Active', 'Under Maintenance', 'Out of Service')),
    purchase_date TEXT NOT NULL CHECK (date(purchase_date, '+0 days') IS purchase_date),
    warranty_expiry TEXT NOT NULL CHECK (
        date(warranty_expiry, '+0 days') IS warranty_expiry AND warranty_expiry >= purchase_date
    ),
    supplier_id INTEGER NOT NULL REFERENCES supplier(supplier_id) ON DELETE RESTRICT
) STRICT;

CREATE TABLE maintenance_request (
    request_id INTEGER PRIMARY KEY CHECK (request_id > 0),
    equipment_id INTEGER NOT NULL REFERENCES equipment(equipment_id) ON DELETE RESTRICT,
    request_date TEXT NOT NULL CHECK (date(request_date, '+0 days') IS request_date),
    issue_description TEXT NOT NULL CHECK (length(trim(issue_description)) BETWEEN 1 AND 500),
    priority TEXT NOT NULL CHECK (priority IN ('Low', 'Medium', 'High')),
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN ('Pending', 'In Progress', 'Completed'))
) STRICT;

CREATE TABLE technician (
    technician_id INTEGER PRIMARY KEY CHECK (technician_id > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) BETWEEN 1 AND 100),
    phone TEXT NOT NULL CHECK (length(trim(phone)) BETWEEN 1 AND 30),
    email TEXT NOT NULL CHECK (length(trim(email)) BETWEEN 3 AND 254),
    specialty TEXT NOT NULL CHECK (length(trim(specialty)) > 0)
) STRICT;

CREATE TABLE maintenance_record (
    record_id INTEGER PRIMARY KEY CHECK (record_id > 0),
    request_id INTEGER NOT NULL REFERENCES maintenance_request(request_id) ON DELETE RESTRICT,
    technician_id INTEGER NOT NULL REFERENCES technician(technician_id) ON DELETE RESTRICT,
    start_date TEXT NOT NULL CHECK (date(start_date, '+0 days') IS start_date),
    end_date TEXT CHECK (
        end_date IS NULL OR (date(end_date, '+0 days') IS end_date AND end_date >= start_date)
    ),
    actions_taken TEXT NOT NULL CHECK (length(trim(actions_taken)) BETWEEN 1 AND 1000),
    -- Store halalas (1 SAR = 100 halalas) to avoid binary floating-point money errors.
    cost_minor INTEGER NOT NULL CHECK (cost_minor BETWEEN 0 AND 9999999999)
) STRICT;

CREATE INDEX equipment_supplier_idx ON equipment(supplier_id);
CREATE INDEX equipment_status_purchase_idx ON equipment(status, purchase_date DESC);
CREATE INDEX equipment_department_idx ON equipment(department);
CREATE INDEX request_equipment_idx ON maintenance_request(equipment_id);
CREATE INDEX record_request_start_idx ON maintenance_record(request_id, start_date DESC);
CREATE INDEX record_technician_idx ON maintenance_record(technician_id);

-- New requests must begin Pending; their date cannot precede equipment purchase.
CREATE TRIGGER request_insert_guard
BEFORE INSERT ON maintenance_request
BEGIN
    SELECT CASE
        WHEN NEW.status <> 'Pending' THEN RAISE(ABORT, 'New requests must start Pending')
        WHEN NEW.request_date < (SELECT purchase_date FROM equipment WHERE equipment_id = NEW.equipment_id)
            THEN RAISE(ABORT, 'Request date precedes equipment purchase')
    END;
END;

-- Workflow: Pending -> In Progress -> Completed (same-status updates are permitted).
-- A completed request must contain at least one record, and every record must be closed.
CREATE TRIGGER request_status_guard
BEFORE UPDATE OF status ON maintenance_request
WHEN NEW.status <> OLD.status
BEGIN
    SELECT CASE
        WHEN NOT (
            (OLD.status = 'Pending' AND NEW.status = 'In Progress') OR
            (OLD.status = 'In Progress' AND NEW.status = 'Completed')
        ) THEN RAISE(ABORT, 'Invalid request status transition')
        WHEN NEW.status = 'Completed' AND NOT EXISTS (
            SELECT 1 FROM maintenance_record WHERE request_id = NEW.request_id
        ) THEN RAISE(ABORT, 'Cannot complete request without a maintenance record')
        WHEN NEW.status = 'Completed' AND EXISTS (
            SELECT 1 FROM maintenance_record WHERE request_id = NEW.request_id AND end_date IS NULL
        ) THEN RAISE(ABORT, 'Cannot complete request with open maintenance records')
    END;
END;

CREATE TRIGGER request_timeline_guard
BEFORE UPDATE OF equipment_id, request_date ON maintenance_request
BEGIN
    SELECT CASE
        WHEN NEW.request_date < (SELECT purchase_date FROM equipment WHERE equipment_id = NEW.equipment_id)
            THEN RAISE(ABORT, 'Request date precedes equipment purchase')
        WHEN EXISTS (SELECT 1 FROM maintenance_record
                     WHERE request_id = OLD.request_id AND start_date < NEW.request_date)
            THEN RAISE(ABORT, 'Request date follows an existing maintenance record')
        WHEN NEW.equipment_id <> OLD.equipment_id
             AND EXISTS (SELECT 1 FROM maintenance_record WHERE request_id = OLD.request_id)
            THEN RAISE(ABORT, 'Cannot reassign equipment after maintenance begins')
    END;
END;

CREATE TRIGGER equipment_timeline_guard
BEFORE UPDATE OF purchase_date ON equipment
WHEN EXISTS (SELECT 1 FROM maintenance_request
             WHERE equipment_id = OLD.equipment_id AND request_date < NEW.purchase_date)
BEGIN
    SELECT RAISE(ABORT, 'Purchase date follows an existing maintenance request');
END;

CREATE TRIGGER record_insert_guard
BEFORE INSERT ON maintenance_record
BEGIN
    SELECT CASE
        WHEN EXISTS (SELECT 1 FROM maintenance_record WHERE record_id = NEW.record_id)
            THEN RAISE(ABORT, 'Maintenance record identifier already exists')
        WHEN (SELECT status FROM maintenance_request WHERE request_id = NEW.request_id) <> 'In Progress'
            THEN RAISE(ABORT, 'Maintenance records require an In Progress request')
        WHEN NEW.start_date < (SELECT request_date FROM maintenance_request WHERE request_id = NEW.request_id)
            THEN RAISE(ABORT, 'Maintenance starts before request date')
    END;
END;

CREATE TRIGGER record_update_guard
BEFORE UPDATE ON maintenance_record
BEGIN
    SELECT CASE
        WHEN NEW.request_id <> OLD.request_id
            THEN RAISE(ABORT, 'Cannot move a maintenance record to another request')
        WHEN (SELECT status FROM maintenance_request WHERE request_id = OLD.request_id) <> 'In Progress'
            THEN RAISE(ABORT, 'Only records of an In Progress request can be edited')
        WHEN NEW.start_date < (SELECT request_date FROM maintenance_request WHERE request_id = NEW.request_id)
            THEN RAISE(ABORT, 'Maintenance starts before request date')
    END;
END;

CREATE TRIGGER record_delete_guard
BEFORE DELETE ON maintenance_record
WHEN (SELECT status FROM maintenance_request WHERE request_id = OLD.request_id) = 'Completed'
BEGIN
    SELECT RAISE(ABORT, 'Completed maintenance records cannot be deleted');
END;
