"""
DevOps Health Monitor - Tool Definitions

This module defines the core tool functions that are exposed via the MCP server.
Each tool performs real system operations (no mocked data) and returns structured results.

Tools:
    1. system_health_check  - CPU, memory, disk, and uptime metrics
    2. network_diagnostics  - DNS lookup, ping, and port connectivity checks
    3. process_monitor      - List top processes or search by name
    4. log_analyzer         - Parse and analyze log files for patterns/errors
"""

import asyncio
import datetime
import os
import platform
import re
import socket
from collections import Counter
from typing import Any

import psutil


# ---------------------------------------------------------------------------
# Tool 1: System Health Check
# ---------------------------------------------------------------------------

def system_health_check(include_per_cpu: bool = False) -> dict[str, Any]:
    """
    Collect real-time system health metrics.

    Parameters
    ----------
    include_per_cpu : bool
        If True, include per-core CPU utilization.

    Returns
    -------
    dict
        Structured health report with CPU, memory, disk, swap, and uptime data.
    """
    cpu_percent = psutil.cpu_percent(interval=1, percpu=include_per_cpu)
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()
    disk = psutil.disk_usage("/")
    boot_time = datetime.datetime.fromtimestamp(
        psutil.boot_time(), tz=datetime.timezone.utc
    )
    uptime_seconds = (
        datetime.datetime.now(datetime.timezone.utc) - boot_time
    ).total_seconds()

    report: dict[str, Any] = {
        "hostname": platform.node(),
        "platform": platform.platform(),
        "cpu": {
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
            "utilization_percent": cpu_percent,
        },
        "memory": {
            "total_gb": round(memory.total / (1024**3), 2),
            "available_gb": round(memory.available / (1024**3), 2),
            "used_percent": memory.percent,
        },
        "swap": {
            "total_gb": round(swap.total / (1024**3), 2),
            "used_gb": round(swap.used / (1024**3), 2),
            "used_percent": swap.percent,
        },
        "disk": {
            "total_gb": round(disk.total / (1024**3), 2),
            "used_gb": round(disk.used / (1024**3), 2),
            "free_gb": round(disk.free / (1024**3), 2),
            "used_percent": disk.percent,
        },
        "uptime_seconds": round(uptime_seconds),
        "uptime_human": str(datetime.timedelta(seconds=int(uptime_seconds))),
        "boot_time_utc": boot_time.isoformat(),
        "timestamp_utc": datetime.datetime.now(
            datetime.timezone.utc
        ).isoformat(),
    }

    # Health status evaluation
    warnings: list[str] = []
    if isinstance(cpu_percent, float) and cpu_percent > 85:
        warnings.append(f"HIGH CPU usage: {cpu_percent}%")
    if memory.percent > 85:
        warnings.append(f"HIGH memory usage: {memory.percent}%")
    if disk.percent > 90:
        warnings.append(f"CRITICAL disk usage: {disk.percent}%")

    report["status"] = "WARNING" if warnings else "HEALTHY"
    report["warnings"] = warnings

    return report


# ---------------------------------------------------------------------------
# Tool 2: Network Diagnostics
# ---------------------------------------------------------------------------

async def network_diagnostics(
    target: str,
    check_dns: bool = True,
    check_ping: bool = True,
    check_port: int | None = None,
) -> dict[str, Any]:
    """
    Perform network diagnostic checks on a target host.

    Parameters
    ----------
    target : str
        Hostname or IP address to diagnose.
    check_dns : bool
        Perform DNS resolution.
    check_ping : bool
        Perform ICMP ping (via system ping command).
    check_port : int | None
        If provided, test TCP connectivity on this port.

    Returns
    -------
    dict
        Structured diagnostic results.
    """
    results: dict[str, Any] = {
        "target": target,
        "timestamp_utc": datetime.datetime.now(
            datetime.timezone.utc
        ).isoformat(),
    }

    # DNS resolution
    if check_dns:
        try:
            addresses = socket.getaddrinfo(target, None)
            unique_ips = list({addr[4][0] for addr in addresses})
            results["dns"] = {
                "status": "RESOLVED",
                "addresses": unique_ips,
            }
        except socket.gaierror as exc:
            results["dns"] = {
                "status": "FAILED",
                "error": str(exc),
            }

    # Ping check
    if check_ping:
        try:
            proc = await asyncio.create_subprocess_exec(
                "ping", "-c", "3", "-W", "3", target,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, _ = await asyncio.wait_for(proc.communicate(), timeout=15)
            output = stdout.decode()

            # Parse round-trip stats
            rtt_match = re.search(
                r"rtt min/avg/max/mdev = ([\d.]+)/([\d.]+)/([\d.]+)/([\d.]+)",
                output,
            )
            loss_match = re.search(r"(\d+)% packet loss", output)

            results["ping"] = {
                "status": "OK" if proc.returncode == 0 else "FAILED",
                "packet_loss_percent": (
                    float(loss_match.group(1)) if loss_match else None
                ),
                "rtt_min_ms": float(rtt_match.group(1)) if rtt_match else None,
                "rtt_avg_ms": float(rtt_match.group(2)) if rtt_match else None,
                "rtt_max_ms": float(rtt_match.group(3)) if rtt_match else None,
            }
        except (asyncio.TimeoutError, OSError) as exc:
            results["ping"] = {"status": "FAILED", "error": str(exc)}

    # Port check
    if check_port is not None:
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(target, check_port), timeout=5
            )
            writer.close()
            await writer.wait_closed()
            results["port_check"] = {
                "port": check_port,
                "status": "OPEN",
            }
        except (OSError, asyncio.TimeoutError) as exc:
            results["port_check"] = {
                "port": check_port,
                "status": "CLOSED",
                "error": str(exc),
            }

    return results


# ---------------------------------------------------------------------------
# Tool 3: Process Monitor
# ---------------------------------------------------------------------------

def process_monitor(
    top_n: int = 10,
    sort_by: str = "cpu",
    filter_name: str | None = None,
) -> dict[str, Any]:
    """
    Monitor running processes, optionally filtering by name.

    Parameters
    ----------
    top_n : int
        Number of top processes to return (sorted by *sort_by*).
    sort_by : str
        Sort key – ``"cpu"`` or ``"memory"``.
    filter_name : str | None
        If provided, only return processes whose name contains this string
        (case-insensitive).

    Returns
    -------
    dict
        Structured list of processes and system summary.
    """
    process_list: list[dict[str, Any]] = []

    for proc in psutil.process_iter(
        ["pid", "name", "username", "cpu_percent", "memory_percent", "status"]
    ):
        try:
            info = proc.info
            if filter_name and filter_name.lower() not in (info["name"] or "").lower():
                continue
            process_list.append({
                "pid": info["pid"],
                "name": info["name"],
                "username": info["username"],
                "cpu_percent": info["cpu_percent"] or 0.0,
                "memory_percent": round(info["memory_percent"] or 0.0, 2),
                "status": info["status"],
            })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue

    sort_key = "cpu_percent" if sort_by == "cpu" else "memory_percent"
    process_list.sort(key=lambda p: p[sort_key], reverse=True)

    return {
        "total_processes": len(psutil.pids()),
        "returned_count": min(top_n, len(process_list)),
        "sort_by": sort_by,
        "filter_name": filter_name,
        "processes": process_list[:top_n],
        "timestamp_utc": datetime.datetime.now(
            datetime.timezone.utc
        ).isoformat(),
    }


# ---------------------------------------------------------------------------
# Tool 4: Log Analyzer
# ---------------------------------------------------------------------------

def log_analyzer(
    file_path: str,
    pattern: str = r"(?i)(error|warn|critical|fatal)",
    tail_lines: int = 500,
) -> dict[str, Any]:
    """
    Analyze a log file for patterns and produce a structured summary.

    Parameters
    ----------
    file_path : str
        Absolute path to the log file.
    pattern : str
        Regex pattern to search for (default: common severity keywords).
    tail_lines : int
        Number of lines to read from the end of the file.

    Returns
    -------
    dict
        Analysis report with match counts, sample lines, and statistics.
    """
    result: dict[str, Any] = {
        "file_path": file_path,
        "pattern": pattern,
        "timestamp_utc": datetime.datetime.now(
            datetime.timezone.utc
        ).isoformat(),
    }

    if not os.path.isfile(file_path):
        result["status"] = "ERROR"
        result["error"] = f"File not found: {file_path}"
        return result

    try:
        file_stat = os.stat(file_path)
        result["file_size_bytes"] = file_stat.st_size
        result["last_modified_utc"] = datetime.datetime.fromtimestamp(
            file_stat.st_mtime, tz=datetime.timezone.utc
        ).isoformat()
    except OSError as exc:
        result["status"] = "ERROR"
        result["error"] = f"Cannot stat file: {exc}"
        return result

    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as fh:
            all_lines = fh.readlines()
    except PermissionError:
        result["status"] = "ERROR"
        result["error"] = "Permission denied"
        return result

    lines = all_lines[-tail_lines:]
    result["total_lines_in_file"] = len(all_lines)
    result["lines_analyzed"] = len(lines)

    compiled = re.compile(pattern)
    matches: list[dict[str, Any]] = []
    severity_counter: Counter[str] = Counter()

    for idx, line in enumerate(lines):
        match = compiled.search(line)
        if match:
            matched_text = match.group(0).upper()
            severity_counter[matched_text] += 1
            if len(matches) < 20:  # Keep at most 20 sample matches
                matches.append({
                    "line_number": len(all_lines) - len(lines) + idx + 1,
                    "matched_keyword": matched_text,
                    "content": line.strip()[:300],
                })

    result["match_count"] = sum(severity_counter.values())
    result["severity_breakdown"] = dict(severity_counter)
    result["sample_matches"] = matches
    result["status"] = "OK"

    return result
