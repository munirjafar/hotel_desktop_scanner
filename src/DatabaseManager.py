"""
DATABASE MANAGER
================
Handles all database operations for the hotel system
"""

import sqlite3
import hashlib
import logging
from datetime import datetime

logger = logging.getLogger("DatabaseManager")


class DatabaseManager:
    def __init__(self, db_path="storage/database/hotel.db"):
        self.db_path = db_path
        self._init_db()

    def _get_connection(self):
        """Returns a database connection that allows dictionary-style row access."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    # ============================================================
    # DATABASE INITIALIZATION
    # ============================================================

    def _init_db(self):
        conn = self._get_connection()
        cursor = conn.cursor()

        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                role TEXT NOT NULL,
                staff_id TEXT UNIQUE,
                created_at TEXT NOT NULL
            )
        ''')

        # Default users provisioning
        default_users = [
            ("admin", "admin123", "System Administrator", "admin", "STAFF001"),
            ("ict", "ict123", "ICT Manager", "ict", "STAFF002"),
            ("manager", "manager123", "Hotel Manager", "manager", "STAFF003"),
            ("receptionist", "reception123", "Front Desk Receptionist", "receptionist", "STAFF004")
        ]
        for username, password, full_name, role, staff_id in default_users:
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            if not cursor.fetchone():
                hashed = hashlib.sha256(password.encode()).hexdigest()
                now = datetime.now().isoformat()
                cursor.execute('''
                    INSERT INTO users (username, password_hash, full_name, role, staff_id, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                ''', (username, hashed, full_name, role, staff_id, now))

        # Cards table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                card_number TEXT UNIQUE NOT NULL,
                card_uid TEXT UNIQUE NOT NULL,
                encrypted_data TEXT NOT NULL,
                card_data_hex TEXT,
                card_type TEXT DEFAULT 'guest',
                hotel_id INTEGER NOT NULL,
                room_number TEXT NOT NULL,
                checkin TEXT NOT NULL,
                checkout TEXT NOT NULL,
                guest_name TEXT,
                guest_phone TEXT,
                guest_email TEXT,
                guest_address TEXT,
                guest_gender TEXT,
                booking_type TEXT,
                duration INTEGER,
                price REAL DEFAULT 0,
                discount REAL DEFAULT 0,
                vat REAL DEFAULT 0,
                total REAL DEFAULT 0,
                status TEXT DEFAULT 'Active',
                checked_out_at TEXT,
                lost_at TEXT,
                issued_by TEXT,
                issued_at TEXT NOT NULL
            )
        ''')

        # Card logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS card_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                status TEXT,
                card_no TEXT,
                guest_name TEXT,
                checkin_datetime TEXT,
                checkout_datetime TEXT,
                card_data TEXT,
                lock_number TEXT,
                amount_paid REAL,
                transaction_type TEXT,
                registered_by TEXT,
                logged_at TEXT
            )
        ''')

        # Guest data table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS guest_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fullname TEXT,
                mobile TEXT,
                email TEXT,
                address TEXT,
                gender TEXT,
                check_in TEXT,
                checkout TEXT,
                status TEXT,
                check_by TEXT,
                booking_type TEXT,
                created_at TEXT
            )
        ''')

        # Buildings table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS buildings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                building_number TEXT UNIQUE NOT NULL,
                building_name TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        ''')

        # Rooms table (FIXED: Resolved syntax constraints and structural layouts)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS rooms (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                building_id INTEGER,
                room_number TEXT UNIQUE NOT NULL,
                floor INTEGER NOT NULL,
                room_type TEXT,
                price REAL DEFAULT 0,
                discount REAL DEFAULT 0,
                description TEXT,
                amenities TEXT,
                image_url TEXT,
                status TEXT DEFAULT 'Vacancy',
                max_cards INTEGER DEFAULT 1,
                lock_no TEXT DEFAULT '00000000',
                hour_rate_startup REAL DEFAULT 0,
                hour_rate_price REAL DEFAULT 0,
                created_at TEXT NOT NULL,
                FOREIGN KEY (building_id) REFERENCES buildings (id)
            )
        ''')

        # Hotel settings
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS hotel_settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                setting_key TEXT UNIQUE NOT NULL,
                setting_value TEXT,
                updated_at TEXT NOT NULL
            )
        ''')

        # System cards table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                card_number TEXT UNIQUE NOT NULL,
                card_uid TEXT UNIQUE NOT NULL,
                card_data_hex TEXT NOT NULL,
                status TEXT DEFAULT 'Active',
                issued_by TEXT NOT NULL,
                issued_at TEXT NOT NULL
            )
        ''')

        # Default settings initialization
        cursor.execute("SELECT * FROM hotel_settings WHERE setting_key = 'hotel_id'")
        if not cursor.fetchone():
            now = datetime.now().isoformat()
            cursor.execute('INSERT INTO hotel_settings (setting_key, setting_value, updated_at) VALUES (?, ?, ?)',
                           ("hotel_id", "1001", now))

        cursor.execute("SELECT * FROM hotel_settings WHERE setting_key = 'vat_rate'")
        if not cursor.fetchone():
            now = datetime.now().isoformat()
            cursor.execute('INSERT INTO hotel_settings (setting_key, setting_value, updated_at) VALUES (?, ?, ?)',
                           ("vat_rate", "7.5", now))

        conn.commit()
        conn.close()

    # ============================================================
    # CARD LOGS
    # ============================================================

    def save_to_card_logs(self, status, card_no, guest_name, checkin_datetime,
                          checkout_datetime, card_data, lock_number, amount_paid,
                          transaction_type, registered_by):
        conn = self._get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        try:
            cursor.execute('''
                INSERT INTO card_logs (status, card_no, guest_name, checkin_datetime, checkout_datetime,
                                       card_data, lock_number, amount_paid, transaction_type, registered_by, logged_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (status, card_no, guest_name, checkin_datetime, checkout_datetime,
                  card_data, lock_number, float(amount_paid or 0.0), transaction_type, registered_by, now))
            conn.commit()
            return True
        except sqlite3.Error as e:
            logger.error(f"card_logs Insertion Failure: {e}")
            return False
        finally:
            conn.close()

    def get_card_logs(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM card_logs ORDER BY logged_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_card_logs_by_date(self, date_str):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM card_logs WHERE date(logged_at) = ? ORDER BY logged_at DESC", (date_str,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_card_logs_by_user(self, staff_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM card_logs WHERE registered_by = ? ORDER BY logged_at DESC", (staff_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # ============================================================
    # GUEST DATA
    # ============================================================

    def save_to_guest_data(self, fullname, mobile, email, address, gender,
                           check_in, checkout, status, check_by, booking_type):
        conn = self._get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        try:
            cursor.execute('''
                INSERT INTO guest_data (fullname, mobile, email, address, gender, check_in, checkout,
                                        status, check_by, booking_type, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (fullname, mobile, email, address, gender, check_in, checkout, status, check_by, booking_type, now))
            conn.commit()
            return True
        except sqlite3.Error as e:
            logger.error(f"guest_data Insertion Failure: {e}")
            return False
        finally:
            conn.close()

    def get_all_guests(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM guest_data ORDER BY created_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # ============================================================
    # SYSTEM CARDS
    # ============================================================

    def save_system_card_log(self, card_number, card_uid, card_data_hex, issued_by):
        conn = self._get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        try:
            cursor.execute('''
                INSERT INTO system_cards (card_number, card_uid, card_data_hex, issued_by, issued_at)
                VALUES (?, ?, ?, ?, ?)
            ''', (card_number, card_uid, card_data_hex, issued_by, now))
            conn.commit()
            return True
        except sqlite3.Error as e:
            logger.error(f"system_cards logging fault: {e}")
            return False
        finally:
            conn.close()

    def get_all_system_cards(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM system_cards ORDER BY issued_at DESC")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    # ============================================================
    # HOTEL SETTINGS
    # ============================================================

    def get_hotel_id(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT setting_value FROM hotel_settings WHERE setting_key = 'hotel_id'")
        row = cursor.fetchone()
        conn.close()
        return int(row['setting_value']) if row else 1001

    def get_vat_rate(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT setting_value FROM hotel_settings WHERE setting_key = 'vat_rate'")
        row = cursor.fetchone()
        conn.close()
        return float(row['setting_value']) if row else 7.5

    def update_setting(self, key, value):
        conn = self._get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO hotel_settings (setting_key, setting_value, updated_at)
                VALUES (?, ?, ?)
            ''', (key, str(value), now))
            conn.commit()
            return True
        except sqlite3.Error as e:
            logger.error(f"Setting update failed: {e}")
            return False
        finally:
            conn.close()

    # ============================================================
    # USERS
    # ============================================================

    def authenticate_user(self, username, password):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        conn.close()
        if row:
            stored_hash = row['password_hash']
            input_hash = hashlib.sha256(password.encode()).hexdigest()
            if stored_hash == input_hash:
                return {
                    "id": row['id'],
                    "username": row['username'],
                    "full_name": row['full_name'],
                    "role": row['role'],
                    "staff_id": row['staff_id']
                }
        return None

    def get_all_users(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, full_name, role, staff_id FROM users")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def create_user(self, username, password, full_name, role, staff_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        hashed = hashlib.sha256(password.encode()).hexdigest()
        now = datetime.now().isoformat()
        try:
            cursor.execute('''
                INSERT INTO users (username, password_hash, full_name, role, staff_id, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (username, hashed, full_name, role, staff_id, now))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def delete_user(self, user_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.commit()
            return True
        except sqlite3.Error:
            return False
        finally:
            conn.close()

    def update_user_role(self, user_id, new_role):
        conn = self._get_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("UPDATE users SET role = ? WHERE id = ?", (new_role, user_id))
            conn.commit()
            return True
        except sqlite3.Error:
            return False
        finally:
            conn.close()

    # ============================================================
    # CARDS
    # ============================================================

    def save_card(self, card_number, card_uid, encrypted_data, card_data_hex, card_type, hotel_id,
                  room_number, checkin, checkout, guest_name="", guest_phone="", guest_email="",
                  guest_address="", guest_gender="", booking_type="nightly", duration=1,
                  price=0, discount=0, vat=0, total=0, issued_by="", status="Active"):
        conn = self._get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        try:
            cursor.execute('''
                INSERT INTO cards (
                    card_number, card_uid, encrypted_data, card_data_hex, card_type, hotel_id, room_number,
                    checkin, checkout, guest_name, guest_phone, guest_email, guest_address, guest_gender,
                    booking_type, duration, price, discount, vat, total, issued_by, status, issued_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (card_number, card_uid, encrypted_data, card_data_hex, card_type, hotel_id, str(room_number),
                  checkin, checkout, guest_name, guest_phone, guest_email, guest_address, guest_gender,
                  booking_type, duration, price, discount, vat, total, issued_by, status, now))
            conn.commit()
            return True
        except sqlite3.IntegrityError as e:
            logger.error(f"Database error saving card: {e}")
            return False
        finally:
            conn.close()

    def get_all_cards(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM cards ORDER BY issued_at DESC')
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_card_by_number(self, card_number):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM cards WHERE card_number = ?', (card_number,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def get_card_by_uid(self, card_uid):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM cards WHERE card_uid = ?', (card_uid,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    def update_card_status(self, card_number, status):
        conn = self._get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        if status == 'checked_out':
            cursor.execute('UPDATE cards SET status = ?, checked_out_at = ? WHERE card_number = ?',
                           (status, now, card_number))
        elif status == 'lost':
            cursor.execute('UPDATE cards SET status = ?, lost_at = ? WHERE card_number = ?',
                           (status, now, card_number))
        else:
            cursor.execute('UPDATE cards SET status = ? WHERE card_number = ?', (status, card_number))
        conn.commit()
        conn.close()

    # ============================================================
    # BUILDINGS
    # ============================================================

    def create_building(self, building_number, building_name):
        conn = self._get_connection()
        cursor = conn.cursor()
        now = datetime.now().isoformat()
        try:
            cursor.execute("INSERT INTO buildings (building_number, building_name, created_at) VALUES (?, ?, ?)",
                           (str(building_number), building_name, now))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    def get_all_buildings(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, building_number, building_name FROM buildings ORDER BY building_number")
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    def get_building_by_id(self, building_id):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, building_number, building_name FROM buildings WHERE id = ?", (building_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    # ============================================================
    # ROOMS
    # ============================================================

    def create_room_extended(self, building_id, room_number, floor, room_type, price, discount,
                             description, amenities, image_url, max_cards, lock_no, hour_startup, hour_price):
        conn = self._get_connection()
        cursor = conn.cursor()
        created_at = datetime.now().isoformat()
        try:
            cursor.execute('''
                INSERT INTO rooms (building_id, room_number, floor, room_type, price, discount,
                                   description, amenities, image_url, status, max_cards, lock_no,
                                   hour_rate_startup, hour_rate_price, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'Vacancy', ?, ?, ?, ?, ?)
            ''', (building_id, str(room_number), int(floor), room_type, float(price), float(discount),
                  description, amenities, image_url, int(max_cards), str(lock_no), float(hour_startup),
                  float(hour_price), created_at))
            conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False
        finally:
            conn.close()

    @property
    def get_all_rooms(self):
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT r.*, b.building_name 
            FROM rooms r
            LEFT JOIN buildings b ON r.building_id = b.id
            ORDER BY r.room_number
        """)
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]

    @property
    def get_dashboard_stats(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM rooms")
        total_rooms = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM rooms WHERE status = 'Available'")
        available = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM rooms WHERE status = 'Occupied'")
        occupied = cursor.fetchone()[0]
        today = datetime.now().date().isoformat()
        cursor.execute("SELECT COUNT(*) FROM cards WHERE date(issued_at) = ?", (today,))
        today_cards = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM cards WHERE status = 'Active'")
        active_cards = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM cards WHERE status = 'checked_out'")
        checked_out = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM users")
        total_users = cursor.fetchone()[0]

        conn.close()
        return {
            "total_rooms": total_rooms,
            "available": available,
            "occupied": occupied,
            "today_cards": today_cards,
            "active_cards": active_cards,
            "checked_out": checked_out,
            "total_users": total_users
        }
