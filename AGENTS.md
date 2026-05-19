# my-dba-agent

PostgreSQL database agent powered by OpenCode + FastMCP.

## Quick start

```bash
.venv/bin/python -m pip install -r /dev/stdin <<< "sqlalchemy mcp fastmcp psycopg2-binary"
```

Or activate venv: `source .venv/bin/activate`.

## Project structure

| Path | Purpose |
|------|---------|
| `mcp/db_agent.py` | Single MCP server — SQLAlchemy + FastMCP, connects to `pagila` on localhost:5432 |
| `.agents/skills/` | 4 skills: `pii-detector`, `data-masking`, `lineage-analysis`, `saved-queries` |
| `.opencode/opencode.json` | Registers MCP tool, loads `welcome.md` as instructions, defines `/db-status` / `/help` |
| `Instructions.md` | Safety constraints — confirm UPDATE/DELETE/DROP, no DROP DATABASE |

## Database

- **PostgreSQL** — `postgresql://joseph:!!!111QQQqqq@localhost:5432/pagila`
- SELECT auto-appends `LIMIT 100` unless `limit` already present (source: `mcp/db_agent.py:48`)

## Session rules

1. On every session start, run `run_sql_command("SELECT current_database()")` and display: `> [result]`
2. Before UPDATE/DELETE/DROP, show the full SQL and wait for explicit user confirmation
3. `/db-status` — check connection; `/help` — list tools + skills

## Tools

| Tool | Use |
|------|-----|
| `run_sql_command(sql)` | Universal SQL executor |
| `get_db_metadata()` | All public tables, columns, types |
| `get_sample_with_header(table?, limit?)` | Sample rows for analysis |

## Also configured for Goose

`.goose/config.yaml` mirrors the same MCP server. Any skill/instruction changes should keep both in sync.
