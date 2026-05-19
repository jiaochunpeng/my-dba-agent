import os
import sys
import configparser
import urllib.parse
import sqlalchemy
from sqlalchemy import text
from mcp.server.fastmcp import FastMCP

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
SERVERS_INI = os.path.join(SCRIPT_DIR, "servers.ini")

engine = None
connected_profile = None

mcp = FastMCP("DB-Expert-Agent")

def _build_mssql_url(server, database, auth, username=None, password=None,
                     port=1433, trust_cert=False, encrypt=True, driver="ODBC Driver 18 for SQL Server"):
    odbc_parts = [
        f"DRIVER={{{driver}}}",
        f"SERVER=tcp:{server},{port}",
        f"DATABASE={database}",
    ]
    if auth:
        odbc_parts.append(f"Authentication={auth}")
    if username:
        odbc_parts.append(f"UID={username}")
    if password:
        odbc_parts.append(f"PWD={password}")
    if encrypt:
        odbc_parts.append("Encrypt=yes")
    else:
        odbc_parts.append("Encrypt=no")
    if trust_cert:
        odbc_parts.append("TrustServerCertificate=yes")

    params = urllib.parse.quote_plus(";".join(odbc_parts))
    return f"mssql+pyodbc:///?odbc_connect={params}"

def _load_servers():
    if not os.path.isfile(SERVERS_INI):
        return {}
    cp = configparser.ConfigParser()
    cp.read(SERVERS_INI)
    return {s: dict(cp[s]) for s in cp.sections()}

def _save_servers(profiles):
    cp = configparser.ConfigParser()
    for name, vals in profiles.items():
        cp[name] = {k: str(v) for k, v in vals.items()}
    with open(SERVERS_INI, "w") as f:
        cp.write(f)

def _ensure_connection():
    if engine is None:
        raise RuntimeError("No active database connection. Use connect_to_server first.")

@mcp.tool()
def list_server_profiles() -> list[dict]:
    """List all saved server profiles from servers.ini"""
    profiles = _load_servers()
    return [{"profile_name": name, **vals} for name, vals in profiles.items()]

@mcp.tool()
def connect_to_server(profile_name: str) -> str:
    """
    Connect to a SQL Server database using a saved profile from servers.ini.
    Profile must exist in the INI file.
    """
    global engine, connected_profile
    profiles = _load_servers()
    if profile_name not in profiles:
        return f"[ERROR] Profile '{profile_name}' not found in servers.ini"

    cfg = profiles[profile_name]
    required = ["server", "database", "authentication"]
    missing = [k for k in required if k not in cfg]
    if missing:
        return f"[ERROR] Profile '{profile_name}' missing required fields: {', '.join(missing)}"

    try:
        url = _build_mssql_url(
            server=cfg["server"],
            database=cfg["database"],
            auth=cfg["authentication"],
            username=cfg.get("username"),
            password=cfg.get("password"),
            port=int(cfg.get("port", 1433)),
            trust_cert=cfg.get("trust_cert", "false").lower() == "true",
            encrypt=cfg.get("encrypt", "true").lower() == "true",
            driver=cfg.get("driver", "ODBC Driver 18 for SQL Server"),
        )
        new_engine = sqlalchemy.create_engine(url, pool_pre_ping=True)
        with new_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        engine = new_engine
        connected_profile = profile_name
        return f"[OK] {cfg['server']}/{cfg['database']} successfully connected"
    except Exception as e:
        engine = None
        connected_profile = None
        return f"[ERROR] {e}"

@mcp.tool()
def register_server_profile(
    profile_name: str,
    server: str,
    database: str,
    authentication: str,
    username: str = None,
    password: str = None,
    port: int = 1433,
    trust_cert: bool = False,
    encrypt: bool = True,
    driver: str = "ODBC Driver 18 for SQL Server",
) -> str:
    """
    Register a new SQL Server profile in servers.ini.
    Supported authentication values: ActiveDirectoryInteractive, ActiveDirectoryIntegrated,
    ActiveDirectoryPassword, ActiveDirectoryMSI, SqlPassword.
    """
    profiles = _load_servers()
    if profile_name in profiles:
        return f"[ERROR] Profile '{profile_name}' already exists"
    profiles[profile_name] = {
        "server": server,
        "database": database,
        "authentication": authentication,
        "username": username or "",
        "password": password or "",
        "port": str(port),
        "trust_cert": str(trust_cert),
        "encrypt": str(encrypt),
        "driver": driver,
    }
    _save_servers(profiles)
    return f"[OK] Profile '{profile_name}' registered"

@mcp.tool()
def remove_server_profile(profile_name: str) -> str:
    """Remove a saved server profile from servers.ini"""
    profiles = _load_servers()
    if profile_name not in profiles:
        return f"[ERROR] Profile '{profile_name}' not found"
    del profiles[profile_name]
    _save_servers(profiles)
    return f"[OK] Profile '{profile_name}' removed"

@mcp.tool()
def get_db_metadata():
    """List all tables, columns, and column types from the current connection"""
    _ensure_connection()
    sql = """
    SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_SCHEMA = 'dbo'
    ORDER BY TABLE_NAME
    """
    with engine.connect() as conn:
        rows = conn.execute(text(sql)).fetchall()
        return [dict(r._mapping) for r in rows]

@mcp.tool()
def run_sql_command(sql: str):
    """
    Universal SQL executor against the current connection.
    If SELECT, returns data.
    If UPDATE/DELETE/DROP, executes the modification and returns a success message.
    """
    _ensure_connection()
    stripped = sql.strip()
    sql_lower = stripped.lower()

    if sql_lower.startswith("select"):
        if "top" not in sql_lower:
            sql = f"SELECT TOP 100 {stripped[6:]}"
        with engine.connect() as conn:
            result = conn.execute(text(sql))
            return [dict(row._mapping) for row in result]
    else:
        with engine.begin() as conn:
            conn.execute(text(sql))
            return "[OK] Command executed, changes saved."

@mcp.tool()
def get_sample_with_header(table_name: str = None, limit: int = 200) -> list:
    """
    Retrieve sample data and column headers from tables in the current connection.
    If no table name is provided, scan the entire database.
    """
    _ensure_connection()
    if table_name:
        target_tables = [table_name]
    else:
        with engine.connect() as conn:
            res = conn.execute(
                text("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE = 'BASE TABLE'")
            ).fetchall()
            target_tables = [r[0] for r in res]

    findings = []
    with engine.connect() as conn:
        for t in target_tables:
            try:
                rows = conn.execute(text(f"SELECT TOP {limit} * FROM {t}")).fetchall()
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
