#!/usr/bin/env python3
"""
DevOps Health Monitor - MCP Client

A fully functional MCP client that demonstrates the complete client-side
interaction pipeline:

    1. **Connection Establishment** – Spawns and connects to the MCP server
       via stdio transport.
    2. **Tool Discovery** – Queries the server for its advertised tool catalog
       and prints schemas.
    3. **Context Exchange** – Builds structured invocation contexts and sends
       them to the server through the MCP protocol.
    4. **Tool Execution** – Invokes each discovered tool with sample arguments.
    5. **Response Handling** – Captures, parses, and pretty-prints the
       structured JSON responses.

Architecture Separation
-----------------------
    ┌─────────┐       ┌─────────────┐       ┌────────────────┐
    │  Model  │ <---> │ MCP Client  │ <---> │   MCP Server   │
    │ (this   │       │ (protocol   │       │ (tool exposure  │
    │  script │       │  handler)   │       │  + execution)   │
    │  acts as│       │             │       │                 │
    │  model) │       │             │       │  tools.py       │
    └─────────┘       └─────────────┘       └────────────────┘
"""

import asyncio
import json
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# ── Utilities ────────────────────────────────────────────────────────────────

def pretty_print(title: str, data: object) -> None:
    """Print a section header followed by indented JSON."""
    separator = "═" * 72
    print(f"\n{separator}")
    print(f"  {title}")
    print(separator)
    if isinstance(data, (dict, list)):
        print(json.dumps(data, indent=2, default=str))
    else:
        print(data)
    print()


# ── Core Client Pipeline ────────────────────────────────────────────────────

async def run_client() -> None:
    """Execute the full MCP client interaction pipeline."""

    # ── Step 1: Establish Connection ─────────────────────────────────────
    print("\n" + "=" * 72)
    print("  DevOps Health Monitor — MCP Client Pipeline")
    print("=" * 72)
    print("\n[STEP 1] Establishing connection to MCP server via stdio...")

    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "server.mcp_server"],
    )

    async with stdio_client(server_params) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:

            # Initialize the MCP session (handshake)
            await session.initialize()
            print("  OK Connection established and session initialized.\n")

            # ── Step 2: Tool Discovery ───────────────────────────────────
            print("[STEP 2] Discovering tools from the MCP server...")

            tools_response = await session.list_tools()
            discovered_tools = tools_response.tools

            print(f"  OK Discovered {len(discovered_tools)} tool(s):\n")
            tool_registry: dict[str, dict] = {}
            for tool in discovered_tools:
                tool_registry[tool.name] = {
                    "description": tool.description,
                    "input_schema": tool.inputSchema,
                }
                print(f"    • {tool.name}")
                print(f"      Description : {tool.description[:80]}...")
                print(f"      Input Schema: {json.dumps(tool.inputSchema, indent=6)}")
                print()

            pretty_print(
                "TOOL REGISTRY (all discovered tools)",
                {name: info["description"] for name, info in tool_registry.items()},
            )

            # ── Step 3: Tool Invocation — system_health_check ────────────
            print("[STEP 3] Invoking tool: system_health_check")
            print("  Context: { include_per_cpu: false }")

            health_result = await session.call_tool(
                "system_health_check",
                arguments={"include_per_cpu": False},
            )
            health_data = _parse_tool_result(health_result)
            pretty_print("RESPONSE — system_health_check", health_data)

            # ── Step 4: Tool Invocation — network_diagnostics ────────────
            print("[STEP 4] Invoking tool: network_diagnostics")
            print("  Context: { target: 'google.com', check_dns: true, check_ping: true, check_port: 443 }")

            net_result = await session.call_tool(
                "network_diagnostics",
                arguments={
                    "target": "google.com",
                    "check_dns": True,
                    "check_ping": True,
                    "check_port": 443,
                },
            )
            net_data = _parse_tool_result(net_result)
            pretty_print("RESPONSE — network_diagnostics", net_data)

            # ── Step 5: Tool Invocation — process_monitor ────────────────
            print("[STEP 5] Invoking tool: process_monitor")
            print("  Context: { top_n: 5, sort_by: 'memory' }")

            proc_result = await session.call_tool(
                "process_monitor",
                arguments={
                    "top_n": 5,
                    "sort_by": "memory",
                },
            )
            proc_data = _parse_tool_result(proc_result)
            pretty_print("RESPONSE — process_monitor", proc_data)

            # ── Step 6: Tool Invocation — log_analyzer ───────────────────
            # Use the bundled sample log; fall back to /var/log/syslog
            import pathlib
            _sample_log = str(
                pathlib.Path(__file__).resolve().parent.parent
                / "sample_data" / "sample_application.log"
            )
            print("[STEP 6] Invoking tool: log_analyzer")
            print(f"  Context: {{ file_path: '{_sample_log}', tail_lines: 200 }}")

            log_result = await session.call_tool(
                "log_analyzer",
                arguments={
                    "file_path": _sample_log,
                    "tail_lines": 200,
                },
            )
            log_data = _parse_tool_result(log_result)
            pretty_print("RESPONSE — log_analyzer", log_data)

            # ── Summary ──────────────────────────────────────────────────
            print("=" * 72)
            print("  Pipeline Complete — All tools invoked successfully via MCP")
            print("=" * 72)
            print()
            print("  Demonstrated:")
            print("    1. Connection establishment (stdio transport)")
            print("    2. Tool discovery and schema inspection")
            print("    3. Context passing (structured arguments)")
            print("    4. Tool invocation through MCP protocol")
            print("    5. Structured response capture and display")
            print()


def _parse_tool_result(result: object) -> object:
    """
    Extract the payload from an MCP tool result.

    The MCP SDK wraps responses in a ``CallToolResult`` object whose
    ``content`` list contains ``TextContent`` items.  This helper
    extracts and JSON-parses the first text item.
    """
    if hasattr(result, "content") and result.content:
        text = result.content[0].text
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError):
            return text
    return str(result)


# ── Entrypoint ──────────────────────────────────────────────────────────────

def main() -> None:
    """Run the MCP client pipeline."""
    asyncio.run(run_client())


if __name__ == "__main__":
    main()
