import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database.connection import init_engine
from nba_system.config.settings import settings
from sqlalchemy import text
import bcrypt

engine = init_engine(settings.database_url)

def hash_pw(plain):
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt()).decode()

with engine.connect() as conn:
    # Fix existing user — set status=active
    conn.execute(text("UPDATE users SET status='active' WHERE status IS NULL"))

    # Upsert admin user
    existing = conn.execute(text("SELECT id FROM users WHERE email='admin@nbabanking.com'")).fetchone()
    if not existing:
        h = hash_pw("Admin@123")
        conn.execute(text(
            "INSERT INTO users (full_name, email, password_hash, role, status) VALUES (:fn, :em, :pw, :ro, 'active')"
        ), {"fn": "Admin User", "em": "admin@nbabanking.com", "pw": h, "ro": "ADMIN"})
        print("Admin user created")
    else:
        print("Admin user already exists")

    conn.commit()

    rows = conn.execute(text("SELECT id, email, role, status FROM users")).fetchall()
    print("All users:")
    for r in rows:
        print(" ", dict(r._mapping))
