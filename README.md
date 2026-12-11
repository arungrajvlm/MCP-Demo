Build & Connect in Claude Desktop
Start the CRM API (from DemoCRMProject, listening on port 8000):
bash
docker compose up --build
Build the MCP image (from DemoCRM-MCP):
bash
docker build -t contractor-crm-mcp .
Add to Claude Desktop (~/Library/Application Support/Claude/claude_desktop_config.json):
json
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
Restart Claude Desktop and ask it to check CRM health, inspect contractor stats, or search/create/update contractors.
