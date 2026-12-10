CREATE TABLE IF NOT EXISTS service_requests (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    service_name VARCHAR(100) NOT NULL,
    quantity INT DEFAULT 1,
    unit_price DECIMAL(12, 2) NOT NULL,
    status ENUM('PENDING', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED') DEFAULT 'PENDING',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS residence_declarations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id INT NOT NULL,
    guest_name VARCHAR(100) NOT NULL,
    cccd VARCHAR(20) NOT NULL,
    declaration_type ENUM('TAM_TRU', 'TAM_VANG') DEFAULT 'TAM_TRU',
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    status ENUM('DECLARED', 'CANCELLED') DEFAULT 'DECLARED',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS staff_tasks (
    id INT AUTO_INCREMENT PRIMARY KEY,
    staff_id INT NOT NULL,
    room_id INT NOT NULL,
    task_type VARCHAR(50) NOT NULL,
    description TEXT,
    status ENUM('TODO', 'DOING', 'DONE') DEFAULT 'TODO',
    assigned_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS room_inspections (
    id INT AUTO_INCREMENT PRIMARY KEY,
    room_id INT NOT NULL,
    booking_id INT NULL,
    inspector_id INT NOT NULL,
    condition_status ENUM('CLEAN', 'NEEDS_CLEANING', 'DAMAGED') DEFAULT 'CLEAN',
    note TEXT,
    inspected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS incidents (
    id INT AUTO_INCREMENT PRIMARY KEY,
    room_id INT NOT NULL,
    booking_id INT NULL,
    description TEXT NOT NULL,
    compensation_fee DECIMAL(12, 2) DEFAULT 0,
    status ENUM('OPEN', 'RESOLVED') DEFAULT 'OPEN',
    reported_by INT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS promotions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    code VARCHAR(30) UNIQUE NOT NULL,
    discount_percent INT NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    quantity INT DEFAULT 100
);