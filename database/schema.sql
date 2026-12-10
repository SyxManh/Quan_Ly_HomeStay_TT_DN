CREATE DATABASE IF NOT EXISTS homestay_db
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE homestay_db;

CREATE TABLE IF NOT EXISTS users (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(150) NOT NULL,
  email VARCHAR(190) NOT NULL UNIQUE,
  phone VARCHAR(20) NOT NULL UNIQUE,
  cccd CHAR(12) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role VARCHAR(30) NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'ACTIVE',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NULL
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS homestays (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  host_id BIGINT NOT NULL,
  title VARCHAR(200) NOT NULL,
  description TEXT,
  address VARCHAR(255) NOT NULL,
  district VARCHAR(100) NOT NULL,
  price_per_night DECIMAL(14,2) NOT NULL,
  max_guests INT NOT NULL,
  deposit_percent DECIMAL(5,2) NOT NULL DEFAULT 30.00,
  amenities TEXT,
  nearby_landmarks TEXT,
  status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
  reject_reason TEXT,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NULL,
  CONSTRAINT fk_homestay_host FOREIGN KEY (host_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS user_homestays (
  user_id BIGINT NOT NULL,
  homestay_id BIGINT NOT NULL,
  assigned_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id, homestay_id),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (homestay_id) REFERENCES homestays(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS services (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  homestay_id BIGINT NOT NULL,
  service_name VARCHAR(150) NOT NULL,
  description TEXT,
  price DECIMAL(14,2) NOT NULL,
  unit VARCHAR(40) NOT NULL DEFAULT 'lượt',
  is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (homestay_id) REFERENCES homestays(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- ORDER: thông tin chung của một đơn đặt phòng.
CREATE TABLE IF NOT EXISTS bookings (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  customer_id BIGINT NOT NULL,
  homestay_id BIGINT NOT NULL,
  check_in DATE NOT NULL,
  check_out DATE NOT NULL,
  guest_count INT NOT NULL,
  subtotal DECIMAL(14,2) NOT NULL DEFAULT 0,
  discount_amount DECIMAL(14,2) NOT NULL DEFAULT 0,
  total_amount DECIMAL(14,2) NOT NULL,
  deposit_percent DECIMAL(5,2) NOT NULL DEFAULT 30.00,
  deposit_amount DECIMAL(14,2) NOT NULL,
  remaining_amount DECIMAL(14,2) NOT NULL,
  booking_status VARCHAR(30) NOT NULL DEFAULT 'WAITING_DEPOSIT',
  payment_status VARCHAR(20) NOT NULL DEFAULT 'UNPAID',
  promo_code VARCHAR(40) NULL,
  cancel_reason TEXT,
  refund_amount DECIMAL(14,2) NOT NULL DEFAULT 0,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NULL,
  INDEX idx_booking_dates (homestay_id, check_in, check_out, booking_status),
  FOREIGN KEY (customer_id) REFERENCES users(id),
  FOREIGN KEY (homestay_id) REFERENCES homestays(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS booking_guests (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  booking_id BIGINT NOT NULL,
  full_name VARCHAR(150) NOT NULL,
  cccd CHAR(12) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  UNIQUE KEY uq_booking_guest_cccd (booking_id, cccd),
  FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE
) ENGINE=InnoDB;

-- Dịch vụ được chọn ngay khi đặt phòng (lưu snapshot giá tại thời điểm đặt).
CREATE TABLE IF NOT EXISTS booking_services (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  booking_id BIGINT NOT NULL,
  service_id BIGINT NULL,
  service_name VARCHAR(150) NOT NULL,
  quantity INT NOT NULL DEFAULT 1,
  unit_price DECIMAL(14,2) NOT NULL,
  total_price DECIMAL(14,2) NOT NULL,
  FOREIGN KEY (booking_id) REFERENCES bookings(id) ON DELETE CASCADE,
  FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE SET NULL
) ENGINE=InnoDB;

-- Yêu cầu dịch vụ phát sinh trong thời gian lưu trú.
CREATE TABLE IF NOT EXISTS service_requests (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  booking_id BIGINT NOT NULL,
  service_id BIGINT NOT NULL,
  quantity INT NOT NULL DEFAULT 1,
  unit_price DECIMAL(14,2) NOT NULL,
  total_price DECIMAL(14,2) NOT NULL,
  status VARCHAR(25) NOT NULL DEFAULT 'REQUESTED',
  note TEXT,
  requested_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  completed_at DATETIME NULL,
  FOREIGN KEY (booking_id) REFERENCES bookings(id),
  FOREIGN KEY (service_id) REFERENCES services(id)
) ENGINE=InnoDB;

-- Hai bảng nghiệp vụ riêng cho quy trình nhận và trả phòng.
CREATE TABLE IF NOT EXISTS check_ins (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  booking_id BIGINT NOT NULL UNIQUE,
  receptionist_id BIGINT NOT NULL,
  cccd_verified BOOLEAN NOT NULL DEFAULT FALSE,
  checked_in_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  note TEXT,
  FOREIGN KEY (booking_id) REFERENCES bookings(id),
  FOREIGN KEY (receptionist_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS check_outs (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  booking_id BIGINT NOT NULL UNIQUE,
  receptionist_id BIGINT NOT NULL,
  room_condition TEXT NOT NULL,
  extra_fee DECIMAL(14,2) NOT NULL DEFAULT 0,
  checked_out_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  note TEXT,
  FOREIGN KEY (booking_id) REFERENCES bookings(id),
  FOREIGN KEY (receptionist_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS payments (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  booking_id BIGINT NOT NULL,
  payment_type VARCHAR(20) NOT NULL,
  method VARCHAR(30) NOT NULL,
  amount DECIMAL(14,2) NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'SUCCESS',
  reconciled BOOLEAN NOT NULL DEFAULT FALSE,
  received_by BIGINT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (booking_id) REFERENCES bookings(id),
  FOREIGN KEY (received_by) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reviews (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  booking_id BIGINT NOT NULL UNIQUE,
  homestay_id BIGINT NOT NULL,
  customer_id BIGINT NOT NULL,
  rating TINYINT NOT NULL,
  comment TEXT,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NULL,
  FOREIGN KEY (booking_id) REFERENCES bookings(id),
  FOREIGN KEY (homestay_id) REFERENCES homestays(id),
  FOREIGN KEY (customer_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS promotions (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  code VARCHAR(40) NOT NULL UNIQUE,
  discount_percent DECIMAL(5,2) NOT NULL,
  max_discount DECIMAL(14,2) NOT NULL,
  expiry_date DATE NOT NULL,
  usage_limit INT NULL,
  used_count INT NOT NULL DEFAULT 0,
  is_active BOOLEAN NOT NULL DEFAULT TRUE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS calendar_closures (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  homestay_id BIGINT NOT NULL,
  start_date DATE NOT NULL,
  end_date DATE NOT NULL,
  reason TEXT,
  FOREIGN KEY (homestay_id) REFERENCES homestays(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS tasks (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  homestay_id BIGINT NOT NULL,
  staff_id BIGINT NOT NULL,
  task_type VARCHAR(30) NOT NULL,
  target VARCHAR(150) NOT NULL,
  note TEXT,
  status VARCHAR(25) NOT NULL DEFAULT 'ASSIGNED',
  done_note TEXT,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NULL,
  FOREIGN KEY (homestay_id) REFERENCES homestays(id),
  FOREIGN KEY (staff_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS room_checks (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  homestay_id BIGINT NOT NULL,
  room VARCHAR(100) NOT NULL,
  clean BOOLEAN NOT NULL,
  equipment_ok BOOLEAN NOT NULL,
  note TEXT,
  result VARCHAR(30) NOT NULL,
  checked_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (homestay_id) REFERENCES homestays(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS incidents (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  homestay_id BIGINT NOT NULL,
  incident_type VARCHAR(30) NOT NULL,
  content TEXT NOT NULL,
  new_room VARCHAR(100) NULL,
  reporter_id BIGINT NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'OPEN',
  resolution TEXT,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (homestay_id) REFERENCES homestays(id),
  FOREIGN KEY (reporter_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS reports (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  homestay_id BIGINT NOT NULL,
  kind VARCHAR(40) NOT NULL,
  content TEXT NOT NULL,
  from_id BIGINT NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (homestay_id) REFERENCES homestays(id),
  FOREIGN KEY (from_id) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS residence_declarations (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  booking_id BIGINT NOT NULL,
  homestay_id BIGINT NOT NULL,
  declaration_type VARCHAR(20) NOT NULL,
  date_from DATE NOT NULL,
  date_to DATE NOT NULL,
  status VARCHAR(20) NOT NULL DEFAULT 'SENT',
  note TEXT,
  supplement TEXT,
  created_by BIGINT NOT NULL,
  received_by BIGINT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  ended_at DATETIME NULL,
  FOREIGN KEY (booking_id) REFERENCES bookings(id),
  FOREIGN KEY (homestay_id) REFERENCES homestays(id),
  FOREIGN KEY (created_by) REFERENCES users(id),
  FOREIGN KEY (received_by) REFERENCES users(id)
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS declaration_people (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  declaration_id BIGINT NOT NULL,
  full_name VARCHAR(150) NOT NULL,
  cccd CHAR(12) NOT NULL,
  FOREIGN KEY (declaration_id) REFERENCES residence_declarations(id) ON DELETE CASCADE
) ENGINE=InnoDB;

CREATE TABLE IF NOT EXISTS app_meta (
  meta_key VARCHAR(60) PRIMARY KEY,
  meta_value BIGINT NOT NULL DEFAULT 0
) ENGINE=InnoDB;

INSERT IGNORE INTO app_meta(meta_key, meta_value) VALUES ('visits', 0);
