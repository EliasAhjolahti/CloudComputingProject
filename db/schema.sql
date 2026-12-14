-- Tietokannan rakenne. Tämä tiedosto voidaan ajaa monta kertaa turvallisesti:
-- taulut luodaan vain, jos niitä ei vielä ole, esimerkkidatan rivit lisätään
-- vain, jos niitä ei vielä ole (INSERT IGNORE), eikä mitään poisteta.
-- Itse tietokantaa (company_brain) ei luoda täällä: deploy/db/setup.sh luo sen.
-- Data ladataan data/-kansiosta skriptillä scripts/load_data.py.

CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(20) PRIMARY KEY,
    organisation_name VARCHAR(150) NOT NULL,
    support_email VARCHAR(150) NOT NULL,
    site VARCHAR(100) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS laptops (
    device_id VARCHAR(20) PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL,
    manufacturer VARCHAR(100) NOT NULL,
    model VARCHAR(100) NOT NULL,
    serial_number VARCHAR(100) NOT NULL,
    operating_system VARCHAR(100) NOT NULL,
    site VARCHAR(100) NOT NULL,
    status VARCHAR(30) NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS agreements (
    agreement_id VARCHAR(30) PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL,
    title VARCHAR(150) NOT NULL,
    support_plan VARCHAR(50) NOT NULL,
    valid_from DATE NOT NULL,
    valid_until DATE NOT NULL,
    loan_laptop BOOLEAN NOT NULL DEFAULT FALSE,
    pdf_path VARCHAR(255) NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id VARCHAR(20) PRIMARY KEY,
    customer_id VARCHAR(20) NOT NULL,
    device_id VARCHAR(20) NULL,
    opened_at DATETIME NOT NULL,
    title VARCHAR(200) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(30) NOT NULL,
    resolution TEXT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE,
    FOREIGN KEY (device_id) REFERENCES laptops(device_id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- guide_id on AUTO_INCREMENT, joten upsert tarvitsee uniikin avaimen: otsikko
CREATE TABLE IF NOT EXISTS guides (
    guide_id INT AUTO_INCREMENT PRIMARY KEY,
    slug VARCHAR(100) NULL UNIQUE,
    title VARCHAR(200) NOT NULL,
    content_md MEDIUMTEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_guides_title (title)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- Asiakkaat
INSERT IGNORE INTO customers (customer_id, organisation_name, support_email, site) VALUES
('CUST-001', 'Birchline Design Studio', 'it@birchline.example', 'Studio Office'),
('CUST-002', 'West Quay Accounting', 'it@westquay.example', 'Central Office'),
('CUST-003', 'Harbour Room Events', 'it@harbourroom.example', 'Event Office');

-- Kannettavat
INSERT IGNORE INTO laptops (device_id, customer_id, manufacturer, model, serial_number, operating_system, site, status) VALUES
('LT-1031', 'CUST-001', 'Dell', 'Latitude 5450', 'EI-SAMPLE-1031', 'Windows 11 Pro', 'Studio Office', 'active'),
('LT-1032', 'CUST-001', 'Lenovo', 'ThinkPad T14', 'EI-SAMPLE-1032', 'Windows 11 Pro', 'Studio Office', 'active'),
('LT-1033', 'CUST-001', 'HP', 'EliteBook 840', 'EI-SAMPLE-1033', 'Windows 11 Pro', 'Studio Office', 'retired'),
('LT-1034', 'CUST-001', 'Lenovo', 'ThinkPad T14', 'EI-SAMPLE-1034', 'Windows 11 Pro', 'Studio Office', 'active'),
('LT-1041', 'CUST-002', 'Dell', 'Latitude 5450', 'EI-SAMPLE-1041', 'Windows 11 Pro', 'Central Office', 'active'),
('LT-1042', 'CUST-002', 'Dell', 'Latitude 5450', 'EI-SAMPLE-1042', 'Windows 11 Pro', 'Central Office', 'in_repair'),
('LT-1043', 'CUST-002', 'Lenovo', 'ThinkPad L14', 'EI-SAMPLE-1043', 'Windows 11 Pro', 'Central Office', 'active'),
('LT-1044', 'CUST-002', 'HP', 'EliteBook 840', 'EI-SAMPLE-1044', 'Windows 11 Pro', 'Central Office', 'active'),
('LT-1051', 'CUST-003', 'Lenovo', 'ThinkPad L14', 'EI-SAMPLE-1051', 'Windows 11 Pro', 'Event Office', 'active'),
('LT-1052', 'CUST-003', 'Dell', 'Latitude 5440', 'EI-SAMPLE-1052', 'Windows 11 Pro', 'Event Office', 'active'),
('LT-1053', 'CUST-003', 'HP', 'EliteBook 840', 'EI-SAMPLE-1053', 'Windows 11 Pro', 'Event Office', 'active'),
('LT-1054', 'CUST-003', 'Lenovo', 'ThinkPad L14', 'EI-SAMPLE-1054', 'Ubuntu 24.04 LTS', 'Event Office', 'active');

-- Tukisopimukset
INSERT IGNORE INTO agreements (agreement_id, customer_id, title, support_plan, valid_from, valid_until, loan_laptop, pdf_path) VALUES
('AGR-001-2026', 'CUST-001', 'Standard IT support', 'Standard', '2026-01-01', '2026-12-31', FALSE, 'agreements/agr-001-2026.pdf'),
('AGR-002-2026A', 'CUST-002', 'Business IT support', 'Business', '2026-01-01', '2026-09-30', TRUE, 'agreements/agr-002-2026a.pdf'),
('AGR-002-2026B', 'CUST-002', 'Premium IT support', 'Premium', '2026-10-01', '2027-09-30', TRUE, 'agreements/agr-002-2026b.pdf'),
('AGR-003-2026', 'CUST-003', 'Business IT support', 'Business', '2026-03-01', '2027-02-28', TRUE, 'agreements/agr-003-2026.pdf');

-- Tukitiketit
INSERT IGNORE INTO tickets (ticket_id, customer_id, device_id, opened_at, title, description, status, resolution) VALUES
('HD-206', 'CUST-001', 'LT-1032', '2026-10-28 09:15:00', 'External screen stays blank', 'Display worked when connected directly to the laptop.', 'resolved', 'Replaced the display cable between the dock and monitor.'),
('HD-210', 'CUST-003', NULL, '2026-11-03 10:10:00', 'Sign-in problem after a phone change', 'Employee could not use their previous authentication method.', 'resolved', 'Transferred the case to the account support team, which restored access after identity verification.'),
('HD-214', 'CUST-002', 'LT-1043', '2026-11-09 13:20:00', 'USB-C dock disconnects', 'Keyboard and monitor disconnected when the dock cable moved.', 'resolved', 'Confirmed the issue with a second dock and replaced the faulty dock.'),
('HD-218', 'CUST-002', 'LT-1042', '2026-11-13 14:05:00', 'Laptop will not start', 'No startup screen and no charging light when docked.', 'resolved', 'Tested with an approved charger directly. The laptop charged and started. A replacement dock cable resolved the original issue.'),
('HD-220', 'CUST-003', 'LT-1051', '2026-11-16 11:45:00', 'Loan laptop setup', 'The assigned laptop was sent for warranty service.', 'resolved', 'A loan was approved during staffed hours and returned on the agreed date.'),
('HD-221', 'CUST-001', NULL, '2026-11-17 08:50:00', 'New starter cannot sign in', 'New employee cannot access the support portal.', 'resolved', 'Account support corrected the account assignment.'),
('HD-223', 'CUST-003', 'LT-1054', '2026-11-18 15:30:00', 'Wi-Fi drops in meeting room', 'Connection is stable at the desk but drops in a meeting room.', 'open', NULL),
('HD-226', 'CUST-001', 'LT-1031', '2026-11-19 10:40:00', 'Laptop charging is intermittent', 'Charger connects intermittently at the laptop port.', 'resolved', 'Confirmed the fault with a second compatible charger and scheduled a hardware inspection.'),
('HD-230', 'CUST-002', 'LT-1042', '2026-11-20 17:30:00', 'Laptop fails on Friday evening', 'Laptop stays off with an approved charger connected directly. Customer needs a loan laptop for Monday morning. No loan unit has been allocated.', 'open', NULL);

-- Tukiohjeet tuodaan Markdown-tiedostoista (data/guides/*.md) skriptillä
-- scripts/import_content.py, joka tuo myös sopimusten tiedot (data/agreements/agreements.csv).
