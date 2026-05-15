import os
import sys
import sqlalchemy
from sqlalchemy import text
from mcp.server.fastmcp import FastMCP

# 1. Base Configuration & Connection
# Modify the connection string as needed
DB_URL = "postgresql://joseph:!!!111QQQqqq@localhost:5432/pagila"

# Initialize engine at module level; it persists for the process lifetime
engine = sqlalchemy.create_engine(
    DB_URL,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True
)

mcp = FastMCP("DB-Expert-Agent")

# 2. Core Tools
@mcp.tool()
def get_db_metadata():
    """List all tables, columns, and column types"""
    sql = """
    SELECT table_name, column_name, data_type 
    FROM information_schema.columns 
    WHERE table_schema = 'public'
    ORDER BY table_name;
    """
    with engine.connect() as conn:
        rows = conn.execute(text(sql)).fetchall()
        return [dict(r._mapping) for r in rows]

@mcp.tool()
def run_sql_command(sql: str):
    """
    Universal SQL executor.
    If SELECT, returns data.
    If UPDATE/DELETE/DROP, executes the modification and returns a success message.
    """
    sql_lower = sql.lower().strip()
    
    # Automatically detect query vs. modification
    if sql_lower.startswith("select"):
        with engine.connect() as conn:
            # Enforce LIMIT 100 protection
            result = conn.execute(text(sql if "limit" in sql_lower else f"{sql} LIMIT 100"))
            return [dict(row._mapping) for row in result]
    else:
        # Management/modification operations use transaction commit
        with engine.begin() as conn:
            conn.execute(text(sql))
            return "[OK] Command executed, changes saved."

@mcp.tool()
def get_sample_with_header(table_name: str = None, limit: int = 200) -> list:
    """
    Retrieve sample data and column headers from tables.
    If no table name is provided, scan the entire database. Extracts the specified number of samples for AI-based PII identification.
    """
    # Determine which tables to scan
    if table_name:
        target_tables = [table_name]
    else:
        with engine.connect() as conn:
            res = conn.execute(text("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public' AND table_type = 'BASE TABLE'")).fetchall()
            target_tables = [r[0] for r in res]

    findings = []
    with engine.connect() as conn:
        for t in target_tables:
            try:
                # Get the specified number of samples, but only pass the first 3 rows as data characteristics
                # to avoid exceeding the LLM token limit while retaining column names.
                rows = conn.execute(text(f"SELECT * FROM {t} LIMIT {limit}")).fetchall()
                if rows:
                    findings.append({
                        "table": t,
                        "all_columns": list(rows[0]._mapping.keys()),
                        "sample_data": [dict(r._mapping) for r in rows[:3]]
                    })
            except Exception as e:
                findings.append({"table": t, "error": str(e)})
    return findings

if __name__ == "__main__":
    mcp.run()
