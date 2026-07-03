import sys, os, json, urllib.request, urllib.error
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

BASE = "http://localhost:8000/api/v1"

def post(path, data, token=None):
    body = json.dumps(data).encode()
    req = urllib.request.Request(f"{BASE}{path}", data=body, headers={"Content-Type": "application/json"})
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

def get(path, token=None):
    req = urllib.request.Request(f"{BASE}{path}")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())

print("=== 1. Login (existing user) ===")
code, resp = post("/auth/login", {"email": "priya.mehta@nba-banking.com", "password": "ChangeMe123!"})
print(f"  Status: {code}")
if code == 200:
    token = resp["access_token"]
    print(f"  User: {resp['user']}")
    print(f"  Token: {token[:40]}...")

    print("\n=== 2. GET /auth/me ===")
    code2, me = get("/auth/me", token)
    print(f"  Status: {code2}, Data: {me}")

    print("\n=== 3. GET /dashboard/stats (protected) ===")
    code3, stats = get("/dashboard/stats", token)
    print(f"  Status: {code3}, total_customers: {stats.get('total_customers')}")
else:
    print(f"  FAIL: {resp}")
    token = None

print("\n=== 4. Login (wrong password) ===")
code, resp = post("/auth/login", {"email": "priya.mehta@nba-banking.com", "password": "wrong"})
print(f"  Status: {code} (expected 401), detail: {resp.get('detail')}")

print("\n=== 5. Signup new user ===")
import random
new_email = f"test{random.randint(1000,9999)}@nba-banking.com"
code, resp = post("/auth/signup", {"full_name": "Test User", "email": new_email, "password": "Test@1234", "role": "RM"})
print(f"  Status: {code} (expected 200)")
if code == 200:
    print(f"  New user: {resp['user']}")
    t2 = resp["access_token"]
    code_me, me2 = get("/auth/me", t2)
    print(f"  /me after signup: status={code_me} data={me2}")

print("\n=== 6. Duplicate email signup ===")
code, resp = post("/auth/signup", {"full_name": "Dup", "email": new_email, "password": "Test@1234"})
print(f"  Status: {code} (expected 409), detail: {resp.get('detail')}")

print("\n=== 7. Protected route WITHOUT token ===")
code, resp = get("/customers")
print(f"  Status: {code} (expected 401), detail: {resp.get('detail')}")
