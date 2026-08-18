import sqlite3
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self, db_path='bot_database.db'):
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_path, check_same_thread=False)

    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()

        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_banned BOOLEAN DEFAULT 0,
                total_conversions INTEGER DEFAULT 0
            )
        ''')

        # Star rate table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            )
        ''')
        cursor.execute('''
            INSERT OR IGNORE INTO settings (key, value) 
            VALUES ('star_rate', '1.30')
        ''')

        conn.commit()
        conn.close()
        logger.info("Database initialized successfully")

    def get_star_rate(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT value FROM settings WHERE key = "star_rate"')
        result = cursor.fetchone()
        conn.close()
        return float(result[0]) if result else 1.30

    def set_star_rate(self, rate):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE settings SET value = ? WHERE key = "star_rate"', (str(rate),))
        conn.commit()
        conn.close()
        logger.info(f"Star rate updated to: {rate}")

    def get_or_create_user(self, user_id, username=None, first_name=None, last_name=None):
        conn = self.get_connection()
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM users WHERE user_id = ?', (user_id,))
        user = cursor.fetchone()

        if user:
            # Update existing user
            cursor.execute('''
                UPDATE users 
                SET username = ?, first_name = ?, last_name = ?, last_active = CURRENT_TIMESTAMP
                WHERE user_id = ?
            ''', (username, first_name, last_name, user_id))
        else:
            # Create new user
            cursor.execute('''
                INSERT INTO users (user_id, username, first_name, last_name, join_date, last_active)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
            ''', (user_id, username, first_name, last_name))

        conn.commit()
        conn.close()

    def update_conversion_count(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            UPDATE users 
            SET total_conversions = total_conversions + 1, last_active = CURRENT_TIMESTAMP
            WHERE user_id = ?
        ''', (user_id,))
        conn.commit()
        conn.close()

    def is_user_banned(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT is_banned FROM users WHERE user_id = ?', (user_id,))
        result = cursor.fetchone()
        conn.close()
        return result[0] == 1 if result else False

    def get_total_users(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM users')
        result = cursor.fetchone()
        conn.close()
        return result[0]

    def get_active_users_today(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')
        cursor.execute('''
            SELECT COUNT(*) FROM users 
            WHERE DATE(last_active) = DATE(?) AND is_banned = 0
        ''', (today,))
        result = cursor.fetchone()
        conn.close()
        return result[0]

    def get_active_users_week(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        week_ago = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
        cursor.execute('''
            SELECT COUNT(*) FROM users 
            WHERE DATE(last_active) >= DATE(?) AND is_banned = 0
        ''', (week_ago,))
        result = cursor.fetchone()
        conn.close()
        return result[0]

    def get_active_users_month(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        month_ago = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        cursor.execute('''
            SELECT COUNT(*) FROM users 
            WHERE DATE(last_active) >= DATE(?) AND is_banned = 0
        ''', (month_ago,))
        result = cursor.fetchone()
        conn.close()
        return result[0]

    def get_banned_users_count(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM users WHERE is_banned = 1')
        result = cursor.fetchone()
        conn.close()
        return result[0]

    def get_total_conversions(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT SUM(total_conversions) FROM users')
        result = cursor.fetchone()
        conn.close()
        return result[0] or 0

    def get_user_info(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT user_id, username, first_name, last_name, join_date, last_active, 
                   total_conversions, is_banned
            FROM users WHERE user_id = ?
        ''', (user_id,))
        result = cursor.fetchone()
        conn.close()
        return result

    def ban_user(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET is_banned = 1 WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()

    def unban_user(self, user_id):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('UPDATE users SET is_banned = 0 WHERE user_id = ?', (user_id,))
        conn.commit()
        conn.close()

    def get_all_users(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute('SELECT user_id FROM users WHERE is_banned = 0')
        users = cursor.fetchall()
        conn.close()
        return [user[0] for user in users]
