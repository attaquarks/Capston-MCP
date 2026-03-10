#!/usr/bin/env python3
"""
DevOps Health Monitor - MCP Server

A standalone Model Context Protocol (MCP) server that exposes real-time system
monitoring and network diagnostic tools.  The server communicates over **stdio**
transport, following the MCP specification for tool registration, schema
advertisement, and structured JSON responses.

Architecture
------------
    Model  <-->  MCP Client  <-->  [ MCP Protocol / stdio ]  <-->  MCP Server
                                                                      |
                                                               Execution Layer
                                                           (tools.py functions)

The server acts as the *Context + Tool Exposure* layer.  It:
  1. Registers tools with fully typed JSON-Schema input/output definitions.
  2. Receives invocation requests from the client via the MCP protocol.
  3. Delegates execution to the pure-logic functions in ``tools.py``.
  4. Returns structured JSON responses back through the protocol.
"""

from mcp.server.fastmcp import FastMCP

from server.tools import (
    log_analyzer,
    network_diagnostics,
    process_monitor,
    system_health_check,
)

# ── Create the MCP Server instance ──────────────────────────────────────────
mcp = FastMCP(
    name="DevOpsHealthMonitor",
)


# ── Tool 1: System Health Check ─────────────────────────────────────────────

@mcp.tool(
    name="system_health_check",
    description=(
        "Collect real-time system health metrics including CPU utilization, "
        "memory usage, disk space, swap, and uptime.  Returns a structured "
        "health report with automatic warning detection for critical thresholds."
    ),
)
async def tool_system_health_check(include_per_cpu: bool = False) -> dict:
    """
    Parameters
    ----------
    include_per_cpu : bool
        When True, return per-core CPU utilization instead of aggregate.

    Returns
    -------
    dict
        Structured health report.
    """
    return system_health_check(include_per_cpu=include_per_cpu)


# ── Tool 2: Network Diagnostics ─────────────────────────────────────────────

@mcp.tool(
    name="network_diagnostics",
    description=(
        "Perform network diagnostic checks on a target host.  Supports DNS "
        "resolution, ICMP ping with RTT statistics, and TCP port connectivity "
        "testing.  Useful for verifying service reachability and latency."
    ),
)
async def tool_network_diagnostics(
    target: str,
    check_dns: bool = True,
    check_ping: bool = True,
    check_port: int | None = None,
) -> dict:
    """
    Parameters
    ----------
    target : str
        Hostname or IP address to diagnose.
    check_dns : bool
        Perform forward DNS resolution.
    check_ping : bool
        Run ICMP ping (3 packets).
    check_port : int | None
        TCP port number to test connectivity on.

    Returns
    -------
    dict
        Structured diagnostic results.
    """
    return await network_diagnostics(
        target=target,
        check_dns=check_dns,
        check_ping=check_ping,
        check_port=check_port,
    )


# ── Tool 3: Process Monitor ─────────────────────────────────────────────────

@mcp.tool(
    name="process_monitor",
    description=(
        "List and monitor running system processes.  Can sort by CPU or memory "
        "usage and optionally filter by process name.  Returns structured "
        "process data suitable for dashboards and alerting."
    ),
)
async def tool_process_monitor(
    top_n: int = 10,
    sort_by: str = "cpu",
    filter_name: str | None = None,
) -> dict:
    """
    Parameters
    ----------
    top_n : int
        Number of top processes to return.
    sort_by : str
        Sort key – ``"cpu"`` or ``"memory"``.
    filter_name : str | None
        Filter processes whose name contains this substring (case-insensitive).

    Returns
    -------
    dict
        Process listing with system summary.
    """
    return process_monitor(
        top_n=top_n,
        sort_by=sort_by,
        filter_name=filter_name,
    )


# ── Tool 4: Log Analyzer ────────────────────────────────────────────────────

@mcp.tool(
    name="log_analyzer",
    description=(
        "Analyze a log file for error patterns and produce a structured "
        "summary.  Scans the tail of the file using a configurable regex "
        "pattern, counts severity occurrences, and returns sample matched "
        "lines.  Ideal for post-incident diagnostics."
    ),
)
async def tool_log_analyzer(
    file_path: str,
    pattern: str = r"(?i)(error|warn|critical|fatal)",
    tail_lines: int = 500,
) -> dict:
    """
    Parameters
    ----------
    file_path : str
        Absolute path to the log file to analyze.
    pattern : str
        Regex pattern to search for.
    tail_lines : int
        Number of trailing lines to scan.

    Returns
    -------
    dict
        Analysis report with match counts, severity breakdown, and samples.
    """
    return log_analyzer(
        file_path=file_path,
        pattern=pattern,
        tail_lines=tail_lines,
    )


# ── Entrypoint ──────────────────────────────────────────────────────────────

def main() -> None:
    """Start the MCP server using stdio transport."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
