import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database.connection import init_engine
from nba_system.config.settings import settings
from sqlalchemy import text

engine = init_engine(settings.database_url)
with engine.connect() as conn:
    conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS employee_id VARCHAR(50)"))
    conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS department VARCHAR(100)"))
    conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS status VARCHAR(20) DEFAULT 'active'"))
    conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS last_login TIMESTAMP WITH TIME ZONE"))
    conn.commit()
    print("Columns added successfully")
    from sqlalchemy import inspect as sa_inspect
    cols = [c['name'] for c in sa_inspect(engine).get_columns('users')]
    print("users columns now:", cols)
