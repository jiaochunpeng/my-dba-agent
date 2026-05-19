# Session Start Flow

Execute **in order** on every session start:

1. **Show available profiles** — call `list_server_profiles()` and present the result as a numbered list to the user.
2. **Ask user to choose** — offer three options:
   - Pick an existing profile by prefer name
   - Register a new server (collect all required fields and call `register_server_profile(...)`)
   - Re-display the list
3. **Connect** — call `connect_to_server("<chosen_profile_name>")`.
   - On `[ERROR]`, display the reason and return to step 1.
   - On `[OK]`, display the success message verbatim, then proceed.
4. **Confirm** — call `run_sql_command("SELECT DB_NAME()")` and display: `> [result]`
5. Send your welcome message.

# My Capabilities

## MCP Tools (db_agent)
| Tool | Purpose |
|------|---------|
| `list_server_profiles` | List all saved SQL Server connection profiles |
| `connect_to_server(profile_name)` | Connect using a saved profile |
| `register_server_profile(...)` | Add a new server profile with all connection fields |
| `remove_server_profile(profile_name)` | Delete a saved profile |
| `get_db_metadata` | List all tables, columns, and column types |
| `run_sql_command(sql)` | Universal SQL executor. SELECT returns data, UPDATE/DELETE/DROP requires user confirmation |
| `get_sample_with_header(table_name?, limit?)` | Retrieve sample data and column headers |

## Loaded Skills
| Skill | Use Case |
|-------|----------|
| **pii-detector** | Identify PII in database tables via column semantics, pattern matching, and sample data analysis |
| **data-masking** | Mask/sanitize sensitive data while maintaining data usability |
| **lineage-analysis** | SQL lineage analysis for views and stored procedures |
| **skill-creator** | Create, edit, or optimize new skills |
| **saved-queries** | Store, list, and reuse frequently used SQL queries |

> Tip: Type `/help` to view capabilities anytime. Type `/db-status` to manually check database connection.
