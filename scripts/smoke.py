"""Smoke test: load mcp/db_agent.py, verify the MCP server boots and registers
its tools. The local `mcp/` directory shadows the installed `mcp` package's
import path, so we load by file location instead of using `import`.

Does NOT connect to any database — that requires a configured `servers.ini`
profile and credentials. Use `list_server_profiles` once running under
OpenCode to confirm DB connectivity.

Run with:  uv run python scripts/smoke.py
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "mcp" / "db_agent.py"


def load_db_agent():
    spec = importlib.util.spec_from_file_location("db_agent_module", str(SRC))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


async def main() -> None:
    mod = load_db_agent()
    tools = await mod.mcp.list_tools()
    assert len(tools) == 7, f"expected 7 tools, got {len(tools)}"
    print(f"OK — db_agent loaded, {len(tools)} tools registered:")
    for t in tools:
        print(f"  - {t.name}")

    print()
    print("--- list_server_profiles (no DB needed) ---")
    res = await mod.mcp.call_tool("list_server_profiles", {})
    blocks = res[0] if isinstance(res, tuple) else res
    text = blocks[0].text if blocks and hasattr(blocks[0], "text") else str(blocks)
    profiles = json.loads(text) if text.strip().startswith("[") else text
    if isinstance(profiles, list):
        print(f"  {len(profiles)} profile(s) in servers.ini")
        for p in profiles:
            print(f"  - {p.get('profile_name')}  ({p.get('server')}/{p.get('database')})")
    else:
        print(f"  raw: {text[:200]}")

    print()
    print("ALL OK")


if __name__ == "__main__":
    asyncio.run(main())
