# Contractor CRM & MCP Server (Monorepo)

This repository contains two decoupled Dockerized services under a single monorepo:

- `DemoCRMProject/` — FastAPI Contractor CRM API + vanilla HTML/CSS/JS frontend (auto-seeds 1,000 dummy contractors on startup).
- `DemoCRM-MCP/` — Standalone Python MCP server exposing 8 Contractor CRM tools over `stdio` (local Docker / Claude Desktop) or `streamable-http` (cloud hosting on Render).

---

## Option A: Deploy Both Projects for Free on Render

1. Push this repo to GitHub (`https://github.com/arungrajvlm/MCP-Demo`).
2. In the [Render Dashboard](https://dashboard.render.com/), click **New + → Blueprint** and select this repository (Render reads `render.yaml` automatically).
   - When prompted for `CRM_API_URL` on `contractor-crm-mcp`, enter your CRM service URL once created (e.g., `https://contractor-crm-api.onrender.com`).
3. Alternatively, create two **Web Services** manually from the same repo:
   - **Service 1 (`contractor-crm-api`):**
     - **Root Directory:** `DemoCRMProject`
     - **Runtime:** `Docker`
     - **Plan:** `Free`
     - **Health Check Path:** `/health`
   - **Service 2 (`contractor-crm-mcp`):**
     - **Root Directory:** `DemoCRM-MCP`
     - **Runtime:** `Docker`
     - **Plan:** `Free`
     - **Health Check Path:** `/health`
     - **Env Vars:** `MCP_TRANSPORT=streamable-http`, `MCP_STATELESS_HTTP=true`, `CRM_API_URL=https://<your-crm-service>.onrender.com`

Once deployed:
- CRM Web UI & Docs: `https://<your-crm-service>.onrender.com` and `/docs`
- MCP Health Check: `https://<your-mcp-service>.onrender.com/health`
- Remote MCP Endpoint: `https://<your-mcp-service>.onrender.com/mcp`

> **Tip for Free Tier Demos:** Render free services sleep after 15 minutes of inactivity (~50s wake-up). Open `/health` on both URLs ~1 minute before starting your demo.

### Connecting Claude Desktop to the Hosted Render MCP Server
If you want Claude Desktop on any machine to connect without local Docker, use `mcp-remote` in `~/Library/Application Support/Claude/claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "contractor-crm": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://<your-mcp-service>.onrender.com/mcp"]
    }
  }
}
```

---

## Option B: Run Locally with Docker & Claude Desktop (`stdio`)

1. Start the CRM API (from `DemoCRMProject`, listening on port `8000`):
   ```bash
   cd DemoCRMProject
   docker compose up --build
   ```
2. Build the MCP image (from `DemoCRM-MCP`):
   ```bash
   cd ../DemoCRM-MCP
   docker build -t contractor-crm-mcp .
   ```
3. Add to Claude Desktop (`~/Library/Application Support/Claude/claude_desktop_config.json`):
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
4. Restart Claude Desktop and ask it to check CRM health, inspect contractor stats, or search/create/update contractors.
