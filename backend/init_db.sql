-- =====================================================================
-- FixFlow — информационная система сервисного центра по ремонту техники
-- Сценарий инициализации базы данных SQLite (3НФ)
-- =====================================================================

PRAGMA foreign_keys = ON;
PRAGMA journal_mode = WAL;

-- ---------------------------------------------------------------------
-- 1. Справочник ролей пользователей
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS roles (
    role_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    role_code      TEXT    NOT NULL UNIQUE,
    role_name      TEXT    NOT NULL,
    description    TEXT
);

-- ---------------------------------------------------------------------
-- 2. Учётные записи сотрудников
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS users (
    user_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    login          TEXT    NOT NULL UNIQUE,
    password_hash  TEXT    NOT NULL,
    full_name      TEXT    NOT NULL,
    phone          TEXT,
    email          TEXT    UNIQUE,
    role_id        INTEGER NOT NULL,
    is_active      INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0,1)),
    created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (role_id) REFERENCES roles(role_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);

-- ---------------------------------------------------------------------
-- 3. Клиенты сервисного центра
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS clients (
    client_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name      TEXT    NOT NULL,
    phone          TEXT    NOT NULL,
    email          TEXT,
    address        TEXT,
    notes          TEXT,
    created_at     TEXT    NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_clients_phone ON clients(phone);
CREATE INDEX IF NOT EXISTS idx_clients_full_name ON clients(full_name);

-- ---------------------------------------------------------------------
-- 4. Справочник типов устройств
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS device_types (
    device_type_id INTEGER PRIMARY KEY AUTOINCREMENT,
    type_name      TEXT    NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- 5. Устройства, передаваемые в ремонт
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS devices (
    device_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    client_id      INTEGER NOT NULL,
    device_type_id INTEGER NOT NULL,
    brand          TEXT    NOT NULL,
    model          TEXT    NOT NULL,
    serial_number  TEXT,
    accessories    TEXT,
    created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (client_id)      REFERENCES clients(client_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (device_type_id) REFERENCES device_types(device_type_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_devices_client ON devices(client_id);
CREATE INDEX IF NOT EXISTS idx_devices_serial ON devices(serial_number);

-- ---------------------------------------------------------------------
-- 6. Справочник статусов ремонта
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS repair_statuses (
    status_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    status_code    TEXT    NOT NULL UNIQUE,
    status_name    TEXT    NOT NULL,
    color_hex      TEXT    NOT NULL DEFAULT '#E2E8F0',
    sort_order     INTEGER NOT NULL DEFAULT 0,
    is_final       INTEGER NOT NULL DEFAULT 0 CHECK (is_final IN (0,1))
);

-- ---------------------------------------------------------------------
-- 7. Справочник категорий запчастей
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS part_categories (
    category_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name  TEXT    NOT NULL UNIQUE
);

-- ---------------------------------------------------------------------
-- 8. Справочник поставщиков
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS suppliers (
    supplier_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    name           TEXT    NOT NULL UNIQUE,
    contact_phone  TEXT,
    contact_email  TEXT,
    notes          TEXT
);

-- ---------------------------------------------------------------------
-- 9. Номенклатура складских позиций
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS parts (
    part_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    sku            TEXT    NOT NULL UNIQUE,
    name           TEXT    NOT NULL,
    category_id    INTEGER NOT NULL,
    supplier_id    INTEGER,
    price          REAL    NOT NULL CHECK (price >= 0),
    quantity       INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
    min_quantity   INTEGER NOT NULL DEFAULT 1 CHECK (min_quantity >= 0),
    FOREIGN KEY (category_id) REFERENCES part_categories(category_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (supplier_id) REFERENCES suppliers(supplier_id)
        ON UPDATE CASCADE ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_parts_category ON parts(category_id);

-- ---------------------------------------------------------------------
-- 10. Заявки на ремонт
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS repair_orders (
    order_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    order_number        TEXT    NOT NULL UNIQUE,
    client_id           INTEGER NOT NULL,
    device_id           INTEGER NOT NULL,
    status_id           INTEGER NOT NULL,
    accepted_by_id      INTEGER NOT NULL,
    master_id           INTEGER,
    declared_defect     TEXT    NOT NULL,
    diagnosis           TEXT,
    work_description    TEXT,
    labor_cost          REAL    NOT NULL DEFAULT 0 CHECK (labor_cost >= 0),
    total_cost          REAL    NOT NULL DEFAULT 0 CHECK (total_cost >= 0),
    accepted_at         TEXT    NOT NULL DEFAULT (datetime('now')),
    expected_end_date   TEXT,
    closed_at           TEXT,
    FOREIGN KEY (client_id)      REFERENCES clients(client_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (device_id)      REFERENCES devices(device_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (status_id)      REFERENCES repair_statuses(status_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (accepted_by_id) REFERENCES users(user_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (master_id)      REFERENCES users(user_id)
        ON UPDATE CASCADE ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_orders_status ON repair_orders(status_id);
CREATE INDEX IF NOT EXISTS idx_orders_client ON repair_orders(client_id);
CREATE INDEX IF NOT EXISTS idx_orders_master ON repair_orders(master_id);

-- ---------------------------------------------------------------------
-- 11. Состав заявки (использованные запчасти) — ассоциативная таблица
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_parts (
    order_part_id  INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id       INTEGER NOT NULL,
    part_id        INTEGER NOT NULL,
    quantity       INTEGER NOT NULL CHECK (quantity > 0),
    unit_price     REAL    NOT NULL CHECK (unit_price >= 0),
    FOREIGN KEY (order_id) REFERENCES repair_orders(order_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (part_id)  REFERENCES parts(part_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    UNIQUE(order_id, part_id)
);

-- ---------------------------------------------------------------------
-- 12. История изменения статусов заявок
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS order_status_history (
    history_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id       INTEGER NOT NULL,
    status_id      INTEGER NOT NULL,
    changed_by_id  INTEGER NOT NULL,
    changed_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    comment        TEXT,
    FOREIGN KEY (order_id)      REFERENCES repair_orders(order_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (status_id)     REFERENCES repair_statuses(status_id)
        ON UPDATE CASCADE ON DELETE RESTRICT,
    FOREIGN KEY (changed_by_id) REFERENCES users(user_id)
        ON UPDATE CASCADE ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_history_order ON order_status_history(order_id);

-- ---------------------------------------------------------------------
-- 13. Журнал действий пользователей (аудит)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS action_logs (
    log_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id        INTEGER,
    action         TEXT    NOT NULL,
    entity         TEXT    NOT NULL,
    entity_id      INTEGER,
    details        TEXT,
    ip_address     TEXT,
    created_at     TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users(user_id)
        ON UPDATE CASCADE ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_logs_user ON action_logs(user_id);
CREATE INDEX IF NOT EXISTS idx_logs_entity ON action_logs(entity, entity_id);
