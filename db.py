import psycopg2
from psycopg2.extras import RealDictCursor
import hashlib
from datetime import datetime

DB_PARAMS = {
    "host": "localhost",
    "database": "billing_db",
    "user": "postgres",
    "password": "Spoorthi@2005"
}

def get_connection():
    return psycopg2.connect(**DB_PARAMS)

def create_tables():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
    CREATE TABLE IF NOT EXISTS users (
        user_id SERIAL PRIMARY KEY,
        email VARCHAR(150) UNIQUE,
        user_name VARCHAR(150),
        hashed_password VARCHAR(128),
        created_at TIMESTAMP DEFAULT now()
    );
    ''')
    cur.execute('''
    CREATE TABLE IF NOT EXISTS bills (
        bill_id SERIAL PRIMARY KEY,
        user_id INTEGER REFERENCES users(user_id),
        bill_name VARCHAR(100),
        amount NUMERIC,
        due_date DATE,
        status VARCHAR(20) DEFAULT 'pending',
        photo BYTEA,
        created_at TIMESTAMP DEFAULT now()
    );
    ''')
    conn.commit()
    cur.close()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(user_name, email, password):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('SELECT user_id FROM users WHERE email=%s', (email,))
    if cur.fetchone():
        cur.close()
        conn.close()
        return None
    hashed_pw = hash_password(password)
    cur.execute("INSERT INTO users (user_name, email, hashed_password) VALUES (%s, %s, %s) RETURNING user_id",
                (user_name, email, hashed_pw))
    user_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return user_id

def authenticate_user(email, password):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('SELECT * FROM users WHERE email=%s', (email,))
    user = cur.fetchone()
    cur.close()
    conn.close()
    if user and user['hashed_password'] == hash_password(password):
        return user
    return None

def save_bill(user_id, bill_name, amount, due_date, status, bill_photo):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO bills (user_id, bill_name, amount, due_date, status, photo)
        VALUES (%s, %s, %s, %s, %s, %s)
        RETURNING bill_id
    ''', (user_id, bill_name, amount, due_date, status, psycopg2.Binary(bill_photo)))
    bill_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return bill_id

def get_pending_bills(user_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('SELECT bill_id, bill_name, amount, due_date, status FROM bills WHERE user_id=%s AND status=%s ORDER BY due_date',
                (user_id, 'pending'))
    bills = cur.fetchall()
    cur.close()
    conn.close()
    return bills

def mark_bill_paid(user_id, bill_name):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('UPDATE bills SET status=%s WHERE user_id=%s AND bill_name ILIKE %s',
                ('paid', user_id, f"%{bill_name}%"))
    conn.commit()
    cur.close()
    conn.close()

def mark_bill_paid_by_id(user_id, bill_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute('UPDATE bills SET status=%s WHERE user_id=%s AND bill_id=%s',
                ('paid', user_id, bill_id))
    conn.commit()
    cur.close()
    conn.close()

def get_all_bills(user_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('''
        SELECT bill_id, bill_name, amount, due_date, status
        FROM bills
        WHERE user_id=%s
        ORDER BY created_at DESC
    ''', (user_id,))
    bills = cur.fetchall()
    cur.close()
    conn.close()
    return bills

def get_paid_bills(user_id):
    conn = get_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute('''
        SELECT bill_id, bill_name, amount, due_date, status
        FROM bills
        WHERE user_id=%s AND status=%s
        ORDER BY created_at DESC
    ''', (user_id, 'paid'))
    bills = cur.fetchall()
    cur.close()
    conn.close()
    return bills
