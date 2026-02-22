import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'registrations.db')


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT NOT NULL,
            affiliation TEXT NOT NULL,
            student_status TEXT NOT NULL,
            day1 INTEGER DEFAULT 0,
            day2 INTEGER DEFAULT 0,
            day3 INTEGER DEFAULT 0,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS conf_registrations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            phone TEXT DEFAULT '',
            affiliation TEXT NOT NULL,
            attend_type TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    conn.commit()
    conn.close()


def insert_registration(data):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        '''INSERT INTO registrations (name, email, phone, affiliation, student_status, day1, day2, day3)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
        (data['name'], data['email'], data['phone'], data['affiliation'],
         data['student_status'], data['day1'], data['day2'], data['day3'])
    )
    conn.commit()
    conn.close()


def get_all_registrations():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM registrations ORDER BY created_at DESC')
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows


def get_day2_count():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) as count FROM registrations WHERE day2 = 1')
    result = cursor.fetchone()
    conn.close()
    return result['count']


def insert_conf_registration(data):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        '''INSERT INTO conf_registrations (name, email, phone, affiliation, attend_type)
           VALUES (?, ?, ?, ?, ?)''',
        (data['name'], data['email'], data['phone'], data['affiliation'], data['attend_type'])
    )
    conn.commit()
    conn.close()


def get_all_conf_registrations():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM conf_registrations ORDER BY created_at DESC')
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows
