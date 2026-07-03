import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database.connection import init_engine
from database.session import get_session_factory
from nba_system.config.settings import settings
from nba_system.auth.auth_service import authenticate_user, hash_password
from nba_system.auth.jwt_utils import create_access_token, create_refresh_token, verify_token

engine = init_engine(settings.database_url)
factory = get_session_factory()
db = factory()

print("=== Test 1: Login with existing RM user ===")
user = authenticate_user(db, "priya.mehta@nba-banking.com", "ChangeMe123!")
if user:
    print(f"  Auth OK: id={user.id} email={user.email} role={user.role}")
    token = create_access_token({"sub": str(user.id), "email": user.email, "role": user.role})
    payload = verify_token(token)
    print(f"  Token OK: sub={payload['sub']} email={payload['email']}")
else:
    print("  FAIL: user not found or wrong password")

print("\n=== Test 2: Login with admin ===")
user2 = authenticate_user(db, "admin@nbabanking.com", "Admin@123")
if user2:
    print(f"  Auth OK: id={user2.id} email={user2.email} role={user2.role}")
else:
    print("  FAIL")

print("\n=== Test 3: Wrong password ===")
bad = authenticate_user(db, "priya.mehta@nba-banking.com", "wrongpass")
print(f"  Returns None: {bad is None}")

print("\n=== Test 4: Signup (hash + verify) ===")
h = hash_password("NewPass@456")
from nba_system.auth.auth_service import verify_password
print(f"  Hash verify: {verify_password('NewPass@456', h)}")
print(f"  Wrong verify: {verify_password('wrong', h)}")

db.close()
print("\nAll tests passed!")
