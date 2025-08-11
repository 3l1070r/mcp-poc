# Charges API - MCP Testing

A simple FastAPI CRUD for charge management, designed for testing with Model Context Protocol (MCP).

## What's Included

- **Charges API** (`main.py`) - Main CRUD API with SQLite storage
- **MCP Server** (`mcp_server.py`) - Real MCP server using official protocol
- **Environment Config** - Uses environment variables for configuration

## Quick Start

### 1. Install Dependencies

```bash
pip install fastapi uvicorn httpx python-dotenv mcp
```

### 2. Environment Setup

Create a `.env` file:

```bash
CHARGES_API_URL=http://localhost:8000
DATABASE_URL=sqlite:///charges.db
```

### 3. Run the Services

```bash
# Terminal 1 - Start Charges API
uvicorn main:app --port 8000 --reload

# Terminal 2 - Test MCP Server (optional)
python mcp_server.py
```

## API Endpoints

### Charges API (Port 8000)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/charges` | Create a new charge |
| `GET` | `/charges` | List all charges |
| `GET` | `/charges/{id}` | Get charge by ID |
| `PUT` | `/charges/{id}` | Update charge |
| `PATCH` | `/charges/{id}/status` | Update charge status |
| `DELETE` | `/charges/{id}` | Delete charge |
| `GET` | `/charges/status/{status}` | Filter by status |

## MCP Tools Available

The MCP server exposes these tools to Claude:

- **create_charge** - Create new charges
- **list_charges** - List all charges  
- **get_charge** - Get specific charge by ID
- **update_charge_status** - Update charge status
- **list_charges_by_status** - Filter charges by status

## Claude Desktop Integration

### 1. Configure the MCP Server

Add to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "charges": {
        "command": "/bin/bash",
        "args": ["/Users/eliosf27/Mi/jobs/personal/repos/mcp-poc/run_mcp.sh"],
        "env": {
            "CHARGES_API_URL": "http://localhost:8000"
        }
    }
  }
}
```

### 2. Locate Configuration File

**macOS:**

```bash
~/Library/Application Support/Claude/claude_desktop_config.json
```

**Windows:**

```bash
%APPDATA%/Claude/claude_desktop_config.json
```

**Linux:**

```bash
~/.config/Claude/claude_desktop_config.json
```

### 3. Restart Claude Desktop

After updating the config file, restart Claude Desktop to load the MCP server.

### 4. Verify Integration

Check if the integration works by asking Claude:

- "List all available tools" (should show charges tools)
- "Create a test charge for $10 USD"

## MCP Integration Guide

### Step-by-Step Setup

1. **Start the Charges API**:

   ```bash
   uvicorn main:app --port 8000 --reload
   ```

2. **Test MCP Server** (optional):

   ```bash
   python mcp_server.py
   # Should wait for input (press Ctrl+C to exit)
   ```

3. **Add to Claude Desktop** using config above

4. **Test with Claude** using example prompts below

### Environment Variables for MCP

You can override the API URL in the Claude Desktop config:

```json
{
  "mcpServers": {
    "charges": {
        "command": "/bin/bash",
        "args": ["/Users/eliosf27/Mi/jobs/personal/repos/mcp-poc/run_mcp.sh"],
        "env": {
            "CHARGES_API_URL": "http://localhost:8000"
        }
    }
  }
}
```

### Troubleshooting

**MCP Server not loading:**

- Check that Python is in your PATH
- Verify `mcp_server.py` path in config
- Check Claude Desktop logs

**API connection failed:**

- Ensure Charges API is running on port 8000
- Check `CHARGES_API_URL` environment variable
- Verify firewall settings

**Tools not appearing:**

- Restart Claude Desktop after config changes
- Check JSON syntax in config file
- Verify file permissions

## Testing with Claude

Once configured, you can interact with Claude:

- "Create a charge for $50 USD for `john@example.com`"
- "Show me all pending charges"
- "Update charge ABC123 to completed status"
- "List all charges with failed status"

## Data Storage

- Uses SQLite database (`charges.db`) for persistence
- Requires SQLite database - no fallback to in-memory storage
- Data persists between server restarts
- Database file is created automatically if it doesn't exist

## Architecture

```bash
Claude Desktop → MCP Server (stdio) → Charges API (Port 8000) → SQLite Database
```
