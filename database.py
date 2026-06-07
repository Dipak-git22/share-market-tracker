import sqlite3
import os
from datetime import datetime
import json
import requests

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "database.db")

def get_db_connection():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create news table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS news (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            summary TEXT NOT NULL,
            content TEXT NOT NULL,
            category TEXT NOT NULL,
            author TEXT NOT NULL,
            image_url TEXT,
            created_at TEXT NOT NULL
        )
    """)
    
    # Create visitors table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS visitors (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ip TEXT,
            user_agent TEXT,
            referrer TEXT,
            page_visited TEXT,
            timestamp TEXT NOT NULL,
            country TEXT,
            city TEXT
        )
    """)
    # Create/Upgrade users table
    cursor.execute("PRAGMA table_info(users)")
    columns = [row[1] for row in cursor.fetchall()]
    if columns and "email" not in columns:
        cursor.execute("DROP TABLE users")
        
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE,
            name TEXT,
            phone_number TEXT,
            created_at TEXT NOT NULL
        )
    """)
    
    # Seed initial news articles if empty
    cursor.execute("SELECT COUNT(*) FROM news")
    if cursor.fetchone()[0] == 0:
        seed_data = [
            (
                "Market Surge: Tech Stocks Lead Massive Rally",
                "Technology giants spearhead market recovery as inflation rates cool down faster than anticipated.",
                "<p>Wall Street experienced a significant surge today as major technology shares propelled indices to record heights. Lower inflation metrics have bolstered investor confidence, with the Federal Reserve hinting at potential interest rate cuts in the upcoming quarters.</p><p>Key companies like NVIDIA, Microsoft, and Apple saw gains upwards of 3.5%, pulling up the S&P 500 and Nasdaq Composite. Analysts suggest that the momentum is robust and could carry over into the next trading week.</p>",
                "Tech & Innovation",
                "Sarah Jenkins",
                "https://images.unsplash.com/photo-1611974789855-9c2a0a7236a3?w=800&auto=format&fit=crop&q=60",
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ),
            (
                "Federal Reserve Keeps Key Interest Rate Steady",
                "Central Bank signals wait-and-see approach as economy remains resilient amid moderate growth.",
                "<p>The Federal Reserve decided to maintain its benchmark interest rate, expressing cautious optimism about the cooling inflation but stating that further data is needed before any policy easing begins.</p><p>Chairman Jerome Powell highlighted that while the labor market is strong and inflation has moderated, the central bank remains fully committed to bringing inflation back down to its target 2% level.</p>",
                "Economy & Policy",
                "David Vance",
                "https://images.unsplash.com/photo-1526304640581-d334cdbbf45e?w=800&auto=format&fit=crop&q=60",
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            ),
            (
                "Green Energy Stocks Witness Inflow Surge",
                "Renewable energy sector gains traction as global policy agreements favor carbon-neutral targets.",
                "<p>Investors are pouring record funds into environmental, social, and governance (ESG) assets, with solar and wind manufacturers seeing double-digit growth. New federal subsidies and tax credits have made clean energy ventures extremely profitable, causing a major shift in capital allocation away from traditional fossil fuel industries.</p>",
                "Renewable Energy",
                "Elena Rostov",
                "https://images.unsplash.com/photo-1473341304170-971dccb5ac1e?w=800&auto=format&fit=crop&q=60",
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        ]
        cursor.executemany("""
            INSERT INTO news (title, summary, content, category, author, image_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, seed_data)
        
    conn.commit()
    conn.close()

# News operations
def get_news_articles():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM news ORDER BY id DESC")
    rows = cursor.fetchall()
    articles = [dict(row) for row in rows]
    conn.close()
    return articles

def add_news_article(title, summary, content, category, author, image_url):
    conn = get_db_connection()
    cursor = conn.cursor()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO news (title, summary, content, category, author, image_url, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (title, summary, content, category, author, image_url, created_at))
    conn.commit()
    article_id = cursor.lastrowid
    conn.close()
    return article_id

# Visitor logging
def log_visitor(ip, user_agent, referrer, page_visited):
    # Determine location from IP (if public IP, query ip-api.com)
    country = "Local / Private"
    city = "Development"
    
    if ip and ip not in ("127.0.0.1", "localhost", "::1") and not ip.startswith("192.168.") and not ip.startswith("10."):
        try:
            # Quick request with a short timeout to prevent blocking
            res = requests.get(f"http://ip-api.com/json/{ip}", timeout=1.5)
            if res.status_code == 200:
                data = res.json()
                if data.get("status") == "success":
                    country = data.get("country", "Unknown")
                    city = data.get("city", "Unknown")
        except Exception:
            pass

    conn = get_db_connection()
    cursor = conn.cursor()
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("""
        INSERT INTO visitors (ip, user_agent, referrer, page_visited, timestamp, country, city)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (ip, user_agent, referrer or "Direct", page_visited, timestamp, country, city))
    conn.commit()
    conn.close()

def get_visitor_logs():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM visitors ORDER BY id DESC LIMIT 500")
    rows = cursor.fetchall()
    logs = [dict(row) for row in rows]
    conn.close()
    return logs

# User profile management
def create_or_get_user(email, default_name):
    conn = get_db_connection()
    cursor = conn.cursor()
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    if not user:
        try:
            cursor.execute("""
                INSERT INTO users (email, name, phone_number, created_at)
                VALUES (?, ?, ?, ?)
            """, (email, default_name, "", created_at))
            conn.commit()
        except sqlite3.IntegrityError:
            pass
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = cursor.fetchone()
    user_dict = dict(user) if user else None
    conn.close()
    return user_dict

def update_user_profile(email, name, phone_number):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("""
        UPDATE users
        SET name = ?, phone_number = ?
        WHERE email = ?
    """, (name, phone_number, email))
    conn.commit()
    conn.close()

def get_user(email):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
    user = cursor.fetchone()
    user_dict = dict(user) if user else None
    conn.close()
    return user_dict

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
