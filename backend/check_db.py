import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from database.connection import init_engine, is_connected
from nba_system.config.settings import settings

print("DB URL hint:", settings.database_url.split("@")[-1] if "@" in settings.database_url else settings.database_url)
engine = init_engine(settings.database_url)
print("Engine:", engine)
print("Connected:", is_connected())
if engine:
    from sqlalchemy import inspect as sa_inspect
    inspector = sa_inspect(engine)
    tables = inspector.get_table_names()
    print("Tables:", sorted(tables))
