import hashlib
import sqlite3
from datetime import datetime, timedelta

from app.config import DB_PATH, PASSWORD_SALT


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def hash_password(password: str) -> str:
    return hashlib.sha256(f"{PASSWORD_SALT}:{password}".encode()).hexdigest()


def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('user', 'business', 'moderator')),
            token TEXT
        );

        CREATE TABLE IF NOT EXISTS venues (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            district TEXT NOT NULL,
            address TEXT NOT NULL,
            work_hours TEXT NOT NULL,
            FOREIGN KEY(owner_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS lots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venue_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            ingredients TEXT NOT NULL,
            allergens TEXT NOT NULL,
            portions_total INTEGER NOT NULL,
            portions_left INTEGER NOT NULL,
            price INTEGER NOT NULL,
            pickup_window TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            FOREIGN KEY(venue_id) REFERENCES venues(id)
        );

        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lot_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            code TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'created',
            created_at TEXT NOT NULL,
            FOREIGN KEY(lot_id) REFERENCES lots(id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lot_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            created_at TEXT NOT NULL,
            FOREIGN KEY(lot_id) REFERENCES lots(id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        );
        """
    )

    cur.execute("SELECT COUNT(*) as c FROM users")
    if cur.fetchone()["c"] == 0:
        users_seed = [
            ("Алексей (Студент МАИ)", "student@mai.ru", hash_password("123456"), "user", "demo_user_token"),
            ("Пекарня «Хлеб и Тепло»", "bakery@eda.ru", hash_password("123456"), "business", "demo_biz_token"),
            ("Кафе «Университетское»", "cafe@eda.ru", hash_password("123456"), "business", "demo_biz2_token"),
            ("Модератор Платформы", "mod@eda.ru", hash_password("123456"), "moderator", "demo_mod_token"),
        ]
        cur.executemany(
            "INSERT INTO users (name, email, password_hash, role, token) VALUES (?, ?, ?, ?, ?)",
            users_seed,
        )

        cur.execute("SELECT id FROM users WHERE email='bakery@eda.ru'")
        biz1_id = cur.fetchone()["id"]
        cur.execute("SELECT id FROM users WHERE email='cafe@eda.ru'")
        biz2_id = cur.fetchone()["id"]

        cur.execute(
            "INSERT INTO venues (owner_id, name, district, address, work_hours) VALUES (?, ?, ?, ?, ?)",
            (biz1_id, "Пекарня «Хлеб и Тепло»", "САО (Сокол / Аэропорт)", "Ленинградский пр-т, д. 74", "08:00 – 22:00"),
        )
        v1_id = cur.lastrowid

        cur.execute(
            "INSERT INTO venues (owner_id, name, district, address, work_hours) VALUES (?, ?, ?, ?, ?)",
            (biz2_id, "Кафе «Университетское»", "САО (Войковская)", "ул. Космонавта Волкова, д. 10", "09:00 – 21:00"),
        )
        v2_id = cur.lastrowid

        tomorrow = (datetime.now() + timedelta(days=1)).strftime("%d.%m.%Y 18:00")
        today_end = datetime.now().strftime("%d.%m.%Y 23:00")

        lots_seed = [
            (
                v1_id,
                "Набор вечерней выпечки (3 шт.)",
                "Свежие круассаны и слойки с яблоком, оставшиеся после дневной смены.",
                "Мука пшеничная в/с, масло сливочное, яблоки, сахар, дрожжи",
                "Глютен, молочный белок",
                5,
                4,
                0,
                "20:30 – 21:45",
                tomorrow,
                "active",
            ),
            (
                v1_id,
                "Хлеб ремесленный ржано-пшеничный",
                "Буханка свежего хлеба на закваске со скидкой 70%.",
                "Мука ржаная, мука пшеничная, вода, закваска, соль",
                "Глютен",
                4,
                4,
                45,
                "20:00 – 21:50",
                tomorrow,
                "active",
            ),
            (
                v2_id,
                "Комплексный обед (суп + горячее)",
                "Борщ домашний и гречка с куриной котлетой в герметичных контейнерах.",
                "Куриное филе, крупа гречневая, свекла, капуста, картофель, специи",
                "Нет основных аллергенов",
                6,
                5,
                110,
                "19:30 – 20:50",
                today_end,
                "active",
            ),
        ]
        cur.executemany(
            """
            INSERT INTO lots (venue_id, title, description, ingredients, allergens,
            portions_total, portions_left, price, pickup_window, expires_at, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            lots_seed,
        )

    conn.commit()
    conn.close()