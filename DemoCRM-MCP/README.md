# Contractor CRM MCP Server

Standalone **Model Context Protocol (MCP)** server (`stdio` transport) built as a separate Dockerized project that connects to the **Contractor CRM API** (`DemoCRMProject`).

## Available MCP Tools

- `crm_health_check` — Check API connectivity and total contractor count
- `list_contractors` — Search, filter, sort, and paginate contractors
- `get_contractor_stats` — Aggregate metrics by status, specialty, country, rate, and capacity
- `get_contractor_by_id` — Fetch a contractor by numeric ID
- `get_contractor_by_code` — Fetch a contractor by code (e.g. `CTR-0042`)
- `create_contractor` — Create a new contractor
- `update_contractor` — Partially update a contractor
- `delete_contractor` — Delete a contractor

## 1. Start the Contractor CRM API (`DemoCRMProject`)

Make sure the CRM API is running on port `8000` (via `docker compose up` or `uvicorn`).

## 2. Build the MCP Docker Image

```bash
docker build -t contractor-crm-mcp .
```

## 3. Connect from Claude Desktop (macOS)

Edit `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "contractor-crm": {
      "command": "docker",
      "args": [
        "run",
        "-i",
        "--rm",
        "-e",
        "CRM_API_URL=http://host.docker.internal:8000",
        "contractor-crm-mcp"
      ]
    }
  }
}
```

Restart Claude Desktop after saving.

### Notes
- `-i` is required for `stdio` MCP transport; do **not** add `-t` (TTY breaks JSON-RPC framing).
- If both containers share a custom Docker network (e.g. `crm-net`), you can pass `--network crm-net` and `-e CRM_API_URL=http://contractor-crm-api:8000`.

## Running Tests Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -v
```
