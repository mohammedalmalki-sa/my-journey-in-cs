-- name: active_equipment
SELECT equipment_id, name, category, status, purchase_date
FROM equipment
WHERE status = 'Active'
ORDER BY purchase_date DESC, equipment_id;

-- name: request_counts
-- Count each device, including devices with no requests.
SELECT e.equipment_id, e.name, COUNT(r.request_id) AS total_requests
FROM equipment AS e
LEFT JOIN maintenance_request AS r ON r.equipment_id = e.equipment_id
GROUP BY e.equipment_id, e.name
ORDER BY e.equipment_id;

-- name: requests_with_equipment
SELECT r.request_id, e.name AS equipment_name, r.issue_description, r.priority, r.status
FROM maintenance_request AS r
JOIN equipment AS e ON e.equipment_id = r.equipment_id
ORDER BY r.request_id;

-- name: technicians_by_department
SELECT technician_id, name, specialty
FROM technician
WHERE technician_id IN (
    SELECT technician_id FROM maintenance_record
    WHERE request_id IN (
        SELECT request_id FROM maintenance_request
        WHERE equipment_id IN (
            SELECT equipment_id FROM equipment WHERE department = :department
        )
    )
)
ORDER BY technician_id;
