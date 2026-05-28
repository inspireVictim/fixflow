"""Слой доступа к базе данных SQLite для информационной системы FixFlow."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "fixflow.db"
SCHEMA_PATH = BASE_DIR / "init_db.sql"


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def db_session() -> Iterator[sqlite3.Connection]:
    conn = get_connection()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_schema() -> None:
    sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with db_session() as conn:
        conn.executescript(sql)


def seed_data() -> None:
    """Заполнение справочных таблиц и демонстрационных данных."""
    from passlib.context import CryptContext

    pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")

    with db_session() as conn:
        cur = conn.cursor()

        cur.execute("SELECT COUNT(*) AS c FROM roles")
        if cur.fetchone()["c"] > 0:
            return

        roles = [
            ("admin", "Администратор", "Полный доступ ко всем модулям системы"),
            ("manager", "Приёмщик", "Регистрация заявок, работа с клиентами"),
            ("master", "Мастер", "Выполнение ремонта, изменение статусов"),
            ("warehouse", "Кладовщик", "Управление складом запчастей"),
        ]
        cur.executemany(
            "INSERT INTO roles (role_code, role_name, description) VALUES (?,?,?)",
            roles,
        )

        statuses = [
            ("new", "Новая", "#FED7D7", 1, 0),
            ("diagnostics", "Диагностика", "#FEEBC8", 2, 0),
            ("in_progress", "В работе", "#FEFCBF", 3, 0),
            ("waiting_parts", "Ожидание запчастей", "#E9D8FD", 4, 0),
            ("ready", "Готов к выдаче", "#C6F6D5", 5, 0),
            ("closed", "Выдан клиенту", "#BEE3F8", 6, 1),
            ("rejected", "Отказ", "#E2E8F0", 7, 1),
        ]
        cur.executemany(
            "INSERT INTO repair_statuses (status_code, status_name, color_hex, sort_order, is_final) VALUES (?,?,?,?,?)",
            statuses,
        )

        device_types = [
            ("Ноутбук",),
            ("Настольный ПК",),
            ("Смартфон",),
            ("Планшет",),
            ("Телевизор",),
            ("Бытовая техника",),
            ("Периферия",),
        ]
        cur.executemany("INSERT INTO device_types (type_name) VALUES (?)", device_types)

        users = [
            ("admin", "Администратор Системы", "+996555000001", "admin@fixflow.local", "admin"),
            ("manager", "Иванова Анна Сергеевна", "+996555000002", "manager@fixflow.local", "manager"),
            ("master", "Петров Пётр Петрович", "+996555000003", "master@fixflow.local", "master"),
            ("warehouse", "Кадыров Бакыт Маратович", "+996555000004", "warehouse@fixflow.local", "warehouse"),
        ]
        for login, name, phone, email, role_code in users:
            cur.execute("SELECT role_id FROM roles WHERE role_code = ?", (role_code,))
            role_id = cur.fetchone()["role_id"]
            cur.execute(
                "INSERT INTO users (login, password_hash, full_name, phone, email, role_id) VALUES (?,?,?,?,?,?)",
                (login, pwd_ctx.hash(login + "123"), name, phone, email, role_id),
            )

        categories = [
            ("Аккумуляторы",),
            ("Экраны и матрицы",),
            ("Платы и микросхемы",),
            ("Кабели и шлейфы",),
            ("Расходные материалы",),
            ("Корпуса и крепления",),
        ]
        cur.executemany("INSERT INTO part_categories (category_name) VALUES (?)", categories)

        suppliers = [
            ("ТОО «КомпонентПлюс»", "+996312900111", "sales@compplus.kg", "Основной поставщик мобильных запчастей"),
            ("ОсОО «БишкекСервис»", "+996312900222", "info@bs.kg", "Запчасти для ноутбуков"),
            ("ИП Орлов", "+996700111222", "orlov@mail.ru", "Расходные материалы"),
        ]
        cur.executemany(
            "INSERT INTO suppliers (name, contact_phone, contact_email, notes) VALUES (?,?,?,?)",
            suppliers,
        )

        parts = [
            ("BAT-ASUS-B31N1631", "Аккумулятор Asus B31N1631", 1, 2, 4200.0, 7, 2),
            ("SCR-IP12-OLED",     "Дисплейный модуль iPhone 12 OLED", 2, 1, 9800.0, 4, 1),
            ("THM-MX4-4G",        "Термопаста Arctic MX-4 (4 г)", 5, 3, 350.0, 35, 10),
            ("CBL-HDMI-2M",       "Кабель HDMI 2.0 (2 м)", 4, 3, 480.0, 22, 5),
            ("BRD-MAC-A1502",     "Системная плата MacBook A1502", 3, 2, 28500.0, 1, 1),
            ("CASE-SAM-S22",      "Задняя крышка Samsung Galaxy S22", 6, 1, 1700.0, 6, 2),
            ("FLX-LCD-X512",      "Шлейф матрицы Asus X512", 4, 2, 980.0, 8, 3),
            ("BAT-SAM-EB-BA505",  "АКБ Samsung EB-BA505 (A50)", 1, 1, 1600.0, 12, 3),
        ]
        cur.executemany(
            "INSERT INTO parts (sku, name, category_id, supplier_id, price, quantity, min_quantity) VALUES (?,?,?,?,?,?,?)",
            parts,
        )

        clients = [
            ("Асылбеков Тимур Маратович", "+996555112233", "asylbekov@mail.ru", "г. Бишкек, ул. Чуй, 120"),
            ("Кадырова Айгуль Кубанычбековна", "+996700998877", "kadyrova@gmail.com", "г. Бишкек, мкр. Восток-5, д. 14"),
            ("ОсОО «ТехноОфис»", "+996312444555", "office@technooffice.kg", "г. Бишкек, пр. Манаса, 28"),
            ("Орлов Сергей Викторович", "+996554100200", "orlov.s@mail.ru", "г. Бишкек, ул. Тоголок Молдо, 40"),
        ]
        cur.executemany(
            "INSERT INTO clients (full_name, phone, email, address) VALUES (?,?,?,?)",
            clients,
        )

        devices = [
            (1, 1, "Asus",    "VivoBook X512", "SN-X512-7788", "Зарядное устройство"),
            (1, 3, "iPhone",  "12",            "IMEI-353000001", "Чехол, SIM-карта"),
            (2, 3, "Samsung", "Galaxy A50",    "SN-A50-3456", "Без аксессуаров"),
            (3, 2, "Dell",    "OptiPlex 7050", "SN-OP7050-9912", "Клавиатура, мышь"),
            (4, 5, "LG",      "OLED55C1",      "SN-LG55-1111", "Пульт ДУ"),
        ]
        cur.executemany(
            "INSERT INTO devices (client_id, device_type_id, brand, model, serial_number, accessories) VALUES (?,?,?,?,?,?)",
            devices,
        )

        orders = [
            ("2026-00101", 1, 1, 3, 2, 3, "Не включается, шум кулера", "Неисправен аккумулятор и термопаста высохла", "Замена АКБ, чистка системы охлаждения", 1500.0, 6050.0, "2026-05-22 09:30", "2026-05-29"),
            ("2026-00102", 1, 2, 5, 2, 3, "Разбит экран после падения", "Требуется замена дисплейного модуля", "Замена дисплея в сборе", 2000.0, 11800.0, "2026-05-23 14:10", "2026-05-26"),
            ("2026-00103", 2, 3, 2, 2, 3, "Быстро разряжается", None, None, 0.0, 0.0, "2026-05-26 11:00", "2026-06-01"),
            ("2026-00104", 3, 4, 1, 2, None, "Не загружается операционная система", None, None, 0.0, 0.0, "2026-05-27 10:45", "2026-06-02"),
            ("2026-00105", 4, 5, 4, 2, 3, "Нет изображения, звук есть", "Подозрение на T-CON", None, 0.0, 0.0, "2026-05-27 16:20", "2026-06-05"),
        ]
        cur.executemany(
            "INSERT INTO repair_orders (order_number, client_id, device_id, status_id, accepted_by_id, master_id, declared_defect, diagnosis, work_description, labor_cost, total_cost, accepted_at, expected_end_date) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            orders,
        )

        cur.execute("INSERT INTO order_parts (order_id, part_id, quantity, unit_price) VALUES (1, 1, 1, 4200.0)")
        cur.execute("INSERT INTO order_parts (order_id, part_id, quantity, unit_price) VALUES (1, 3, 1, 350.0)")
        cur.execute("INSERT INTO order_parts (order_id, part_id, quantity, unit_price) VALUES (2, 2, 1, 9800.0)")

        cur.execute(
            "INSERT INTO order_status_history (order_id, status_id, changed_by_id, comment) VALUES (1, 1, 2, 'Заявка принята')"
        )
        cur.execute(
            "INSERT INTO order_status_history (order_id, status_id, changed_by_id, comment) VALUES (1, 2, 3, 'Проведена диагностика')"
        )
        cur.execute(
            "INSERT INTO order_status_history (order_id, status_id, changed_by_id, comment) VALUES (1, 3, 3, 'Идёт замена компонентов')"
        )


if __name__ == "__main__":
    init_schema()
    seed_data()
    print("База данных инициализирована:", DB_PATH)
