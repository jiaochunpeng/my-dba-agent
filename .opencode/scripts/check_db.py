#!/usr/bin/env python3
"""Check database connection status"""
import re
import sqlalchemy
from sqlalchemy import text

with open(__file__) as f:
    pass

mcp_path = __file__.rsplit("/.opencode", 1)[0] + "/mcp/db_agent.py"
with open(mcp_path) as f:
    content = f.read()

m = re.search(r'DB_URL\s*=\s*"([^"]+)"', content)
if not m:
    print("[ERROR] Unable to read DB_URL")
    exit(1)

engine = sqlalchemy.create_engine(m.group(1), pool_size=1)
with engine.connect() as conn:
    db = conn.execute(text("SELECT current_database()")).scalar()
    print(f"[OK] Connected to PostgreSQL [{db}]")
