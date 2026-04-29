import sqlite3
import os

DB_NAME = "shield.db"

def get_connection():
    return sqlite3.connect(DB_NAME)

def setup_database():
    first_time = not os.path.exists(DB_NAME)
    conn = get_connection()
    cur = conn.cursor()

    if first_time:
        # --- UPGRADED USERS TABLE ---
        cur.execute("""
            CREATE TABLE users(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password TEXT,
                role TEXT,
                staff_id TEXT,
                dob TEXT,
                doj TEXT,
                phone TEXT,
                position TEXT,
                photo_path TEXT
            )
        """)

        # --- EXISTING INVENTORY TABLE ---
        cur.execute("""
            CREATE TABLE inventory(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT,
                quantity INTEGER,
                price REAL
            )
        """)

        # --- ⭐ UPGRADED SALES TABLE ⭐ ---
        cur.execute("""
            CREATE TABLE sales(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                seller TEXT,
                customer TEXT,
                item_name TEXT,
                quantity INTEGER,
                total REAL,
                timestamp TEXT
            )
        """)

        # --- INSERT ADMIN (NICK FURY) ---
        cur.execute("""
            INSERT INTO users VALUES(
                NULL, 'NICK', '1234', 'admin', 
                'DIR-001', '1950-12-21', '1995-05-01', 'CLASSIFIED', 'Director', ''
            )
        """)

        # --- INSERT STAFF (AVENGERS) ---
        staff = [
            ("TONY", "1234", "staff", "STK-001", "1970-05-29", "2008-05-02", "555-0198", "Consultant", ""),
            ("SPIDERMAN", "1234", "staff", "PRK-001", "2001-08-10", "2016-05-06", "555-0199", "Intern", ""),
            ("THOR", "1234", "staff", "ASD-001", "0964-01-01", "2011-05-06", "N/A", "Off-world Operative", ""),
            ("LOKI", "1234", "staff", "ASD-002", "0965-01-01", "2012-05-04", "N/A", "Prisoner", ""),
            ("CAPTAIN", "1234", "staff", "RGR-001", "1918-07-04", "1941-03-01", "555-0194", "Field Commander", ""),
        ]
        cur.executemany(
            """INSERT INTO users(
                username, password, role, staff_id, dob, doj, phone, position, photo_path
               ) VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            staff
        )

        # --- INSERT INVENTORY ---
        items = [
            ("Arc Reactor", 10, 50000),
            ("Vibranium Shield", 5, 75000),
            ("Web Shooters", 15, 20000),
            ("Infinity Stones", 6, 5000)
        ]
        cur.executemany(
            "INSERT INTO inventory(item_name, quantity, price) VALUES(?, ?, ?)",
            items
        )
        

    conn.commit()
    conn.close()