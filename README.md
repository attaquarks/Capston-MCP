# DevOps Health Monitor — MCP Capstone Project

**Author:** Atta Ur Rehman  
**Course:** AI407L — Spring 2026  

A production-ready **Model Context Protocol (MCP)** implementation that exposes
real-time DevOps monitoring tools through a standardized, protocol-driven
architecture. The system collects live system metrics, performs actual network
diagnostics, monitors running processes, and analyzes real log files — with
**zero mocked or hardcoded data**.

---

## Architecture

```
┌─────────────┐      MCP Protocol (stdio)      ┌──────────────────────────┐
│   Model /   │ <════════════════════════════> │      MCP Server          │
│   Client    │    tool discovery, invocation   │                          │
│             │    context passing, responses    │  ┌────────────────────┐ │
│ mcp_client  │                                 │  │   Tool Registry    │ │
│   .py       │                                 │  │  • system_health   │ │
│             │                                 │  │  • network_diag    │ │
│             │                                 │  │  • process_monitor │ │
│             │                                 │  │  • log_analyzer    │ │
│             │                                 │  └─────────┬──────────┘ │
└─────────────┘                                 │  ┌─────────▼──────────┐ │
                                                │  │  Execution Layer   │ │
                                                │  │  (tools.py)        │ │
                                                │  └────────────────────┘ │
                                                └──────────────────────────┘
```

### Layer Separation

| Layer | Responsibility | File |
|-------|---------------|------|
| **Model** | Decides which tools to call and with what arguments | `client/mcp_client.py` |
| **Context** | Protocol handling, session management, schema exchange | MCP SDK (`ClientSession` / `FastMCP`) |
| **Tools** | Declares tool interfaces with JSON-Schema definitions | `server/mcp_server.py` |
| **Execution** | Performs actual system operations | `server/tools.py` |

---

## Tools Exposed

| # | Tool | Description |
|---|------|-------------|
| 1 | `system_health_check` | CPU, memory, disk, swap usage and uptime with automatic threshold warnings |
| 2 | `network_diagnostics` | DNS resolution, ICMP ping with RTT stats, TCP port connectivity testing |
| 3 | `process_monitor` | Top-N processes sorted by CPU/memory, optional name filtering |
| 4 | `log_analyzer` | Regex-based log scanning with severity breakdown and sample matches |

Each tool has a fully defined **JSON-Schema** for both inputs and outputs,
enforced at the protocol level.

---

## Project Structure

```
Capstone-MCP/
├── server/
│   ├── __init__.py          # Server package metadata
│   ├── mcp_server.py        # MCP server — tool registration & protocol layer
│   └── tools.py             # Execution layer — pure tool logic
├── client/
│   ├── __init__.py          # Client package metadata
│   └── mcp_client.py        # MCP client — full interaction pipeline
├── docs/
│   └── technical_comparison.md  # Task 3 — formal technical justification
├── requirements.txt         # Python dependencies
└── README.md                # This file
```

---

## Quick Start

### Prerequisites

- Python 3.11+
- Linux environment (for system metrics and ping)

### Installation

```bash
# Clone the repository
git clone https://github.com/attaquarks/Capstone-MCP.git
cd Capstone-MCP

# Install dependencies
pip install -r requirements.txt
```

### Run the Full Pipeline

```bash
# From the project root directory:
python -m client.mcp_client
```

This single command will:
1. Spawn the MCP server as a subprocess (stdio transport)
2. Perform the MCP handshake and session initialization
3. Discover all 4 tools and print their schemas
4. Invoke each tool with sample arguments
5. Capture and pretty-print all structured JSON responses

### Run the Server Standalone (for integration with other clients)

```bash
python -m server.mcp_server
```

The server listens on **stdin/stdout** using the MCP stdio transport. Any
MCP-compliant client can connect to it.

---

## Sample Output

```
========================================================================
  DevOps Health Monitor — MCP Client Pipeline
========================================================================

[STEP 1] Establishing connection to MCP server via stdio...
  ✓ Connection established and session initialized.

[STEP 2] Discovering tools from the MCP server...
  ✓ Discovered 4 tool(s):

    • system_health_check
    • network_diagnostics
    • process_monitor
    • log_analyzer

[STEP 3] Invoking tool: system_health_check
  Context: { include_per_cpu: false }
════════════════════════════════════════════════════════════════════════════
  RESPONSE — system_health_check
════════════════════════════════════════════════════════════════════════════
{
  "hostname": "devops-node-01",
  "cpu": { "logical_cores": 4, "utilization_percent": 12.3 },
  "memory": { "total_gb": 15.63, "used_percent": 42.1 },
  "disk": { "used_percent": 58.7 },
  "status": "HEALTHY",
  ...
}
```

---

## MCP Design Principles Demonstrated

1. **Structured Tool Exposure** — Every tool has a typed JSON-Schema, registered
   via `@mcp.tool()` decorators with full descriptions.

2. **Protocol-Based Access** — The client never imports server code. All
   interaction flows through MCP's stdio transport using `ClientSession`.

3. **Context Separation** — The model (client) builds invocation contexts
   (structured arguments), the protocol layer handles serialization, and the
   server delegates to pure execution functions.

4. **Runtime Discovery** — The client calls `session.list_tools()` to discover
   available tools dynamically — no hardcoded tool knowledge.

5. **Process Isolation** — Server runs as a separate subprocess. The client
   cannot access server memory, credentials, or internal state.

---

## Documentation

- **Technical Comparison Report:** [`docs/technical_comparison.md`](docs/technical_comparison.md)  
  Formal comparison of MCP vs Direct Tool Invocation vs LangGraph, covering
  security, scalability, system abstraction, and separation of concerns.

---

## License

This project is submitted as part of the AI407L Mid-Exam, Spring 2026.
