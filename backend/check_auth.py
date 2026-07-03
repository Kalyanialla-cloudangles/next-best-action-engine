import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database.connection import init_engine
from database.session import get_session_factory
from nba_system.config.settings import settings
from sqlalchemy import text, inspect as sa_inspect

engine = init_engine(settings.database_url)

# Check users table columns
inspector = sa_inspect(engine)
cols = [c['name'] for c in inspector.get_columns('users')]
print("users columns:", cols)

# Check users count
factory = get_session_factory()
db = factory()
try:
    result = db.execute(text("SELECT id, email, role, full_name FROM users LIMIT 10"))
    rows = result.fetchall()
    print(f"users rows ({len(rows)}):")
    for r in rows:
        print(" ", dict(r._mapping))
except Exception as e:
    print("Error reading users:", e)
finally:
    db.close()

# Try auth import chain
print("\n--- Testing auth import chain ---")
try:
    from nba_system.auth.jwt_utils import create_access_token, verify_token
    t = create_access_token({"sub": "1", "email": "test@test.com", "role": "RM"})
    print("JWT create:", t[:40], "...")
    payload = verify_token(t)
    print("JWT verify:", payload)
except Exception as e:
    print("JWT error:", e)

try:
    from nba_system.auth.auth_service import hash_password, verify_password
    h = hash_password("Test@1234")
    print("bcrypt hash:", h[:30], "...")
    print("bcrypt verify:", verify_password("Test@1234", h))
except Exception as e:
    print("bcrypt error:", e)
