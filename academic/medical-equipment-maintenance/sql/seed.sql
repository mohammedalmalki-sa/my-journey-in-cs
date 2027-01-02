-- Demonstration data only. No student, supplier, technician or hospital identifiers
-- from the original report are included. All names/contact details are fictional.
BEGIN;
INSERT INTO supplier VALUES
    (1, 'Demo Supplier A', '0000000001', 'supplier-a@example.invalid', '2027-12-31'),
    (2, 'Demo Supplier B', '0000000002', 'supplier-b@example.invalid', '2027-06-30'),
    (3, 'Demo Supplier C', '0000000003', 'supplier-c@example.invalid', '2028-05-20'),
    (4, 'Demo Supplier D', '0000000004', 'supplier-d@example.invalid', '2028-11-10');

INSERT INTO equipment VALUES
    (101, 'X-Ray Machine', 'Imaging', 'XR-DEMO', 'DEMO-000101', 'Radiology', 'Active', '2023-01-10', '2028-01-10', 1),
    (102, 'Heart Monitor', 'Monitoring', 'HM-DEMO', 'DEMO-000102', 'ICU', 'Under Maintenance', '2023-02-05', '2028-02-05', 2),
    (103, 'Ultrasound Device', 'Imaging', 'US-DEMO', 'DEMO-000103', 'Maternity', 'Active', '2021-09-15', '2027-09-15', 3),
    (104, 'Ventilator', 'Respiratory', 'VT-DEMO', 'DEMO-000104', 'Emergency', 'Out of Service', '2022-05-04', '2027-05-04', 4),
    (105, 'ECG Machine', 'Monitoring', 'ECG-DEMO', 'DEMO-000105', 'Cardiology', 'Active', '2023-06-12', '2028-06-12', 2),
    (106, 'Defibrillator', 'Emergency', 'DF-DEMO', 'DEMO-000106', 'Emergency', 'Under Maintenance', '2022-11-03', '2027-11-03', 1),
    (107, 'Infusion Pump', 'Therapy', 'IP-DEMO', 'DEMO-000107', 'ICU', 'Active', '2023-07-01', '2028-07-01', 3),
    (108, 'MRI Coil', 'Imaging', 'MRI-DEMO', 'DEMO-000108', 'Radiology', 'Active', '2023-02-14', '2028-02-14', 4);

INSERT INTO technician VALUES
    (501, 'Demo Technician A', '0000000011', 'tech-a@example.invalid', 'Electrical'),
    (502, 'Demo Technician B', '0000000012', 'tech-b@example.invalid', 'Mechanical'),
    (503, 'Demo Technician C', '0000000013', 'tech-c@example.invalid', 'Electronics'),
    (504, 'Demo Technician D', '0000000014', 'tech-d@example.invalid', 'Biomedical');

INSERT INTO maintenance_request
    (request_id, equipment_id, request_date, issue_description, priority)
VALUES
    (1001, 101, '2024-03-01', 'Unusual operating noise', 'High'),
    (1002, 102, '2024-03-05', 'Unresponsive display', 'Medium'),
    (1003, 103, '2024-03-10', 'Reduced image quality', 'Low'),
    (1004, 104, '2024-03-12', 'Device fails to start', 'High'),
    (1005, 105, '2024-03-15', 'Battery drains quickly', 'Medium'),
    (1006, 106, '2024-03-18', 'Safety inspection required', 'High');

UPDATE maintenance_request SET status = 'In Progress'
WHERE request_id IN (1001, 1002, 1003, 1005, 1006);

INSERT INTO maintenance_record VALUES
    (2001, 1001, 501, '2024-03-02', '2024-03-03', 'Inspected fan and replaced worn component', 45000),
    (2002, 1002, 502, '2024-03-06', NULL, 'Display module diagnosis underway', 30000),
    (2003, 1003, 503, '2024-03-11', '2024-03-11', 'Completed demo calibration', 15000),
    (2004, 1001, 504, '2024-03-04', '2024-03-04', 'Verified demonstration repair', 6000),
    (2005, 1005, 501, '2024-03-16', '2024-03-16', 'Replaced demo battery', 20000),
    (2006, 1006, 502, '2024-03-19', NULL, 'Inspection in progress', 50000);

UPDATE maintenance_request SET status = 'Completed' WHERE request_id IN (1003, 1005);
COMMIT;
