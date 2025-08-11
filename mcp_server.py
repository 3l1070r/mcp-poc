#!/usr/bin/env python3
import asyncio
import json
import os
import sys
from typing import Any, Dict
import httpx
from dotenv import load_dotenv

# Add error logging to stderr for debugging
print("Starting MCP server...", file=sys.stderr)

load_dotenv()

# Configuration
CHARGES_API_URL = os.getenv("CHARGES_API_URL", "http://localhost:8000")
print(f"Using API URL: {CHARGES_API_URL}", file=sys.stderr)

class MCPServer:
    """Real MCP Server implementation for Charges API"""
    
    def __init__(self):
        self.tools = {
            "create_charge": {
                "description": "Create a new charge",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "amount": {"type": "number", "description": "Charge amount"},
                        "currency": {"type": "string", "description": "Currency code (e.g., USD)"},
                        "description": {"type": "string", "description": "Charge description"},
                        "customer_email": {"type": "string", "description": "Customer email"}
                    },
                    "required": ["amount", "currency", "customer_email"]
                }
            },
            "list_charges": {
                "description": "List all charges",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "skip": {"type": "number", "description": "Number of charges to skip"},
                        "limit": {"type": "number", "description": "Maximum number of charges to return"}
                    }
                }
            },
            "get_charge": {
                "description": "Get a specific charge by ID",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "charge_id": {"type": "string", "description": "Charge ID"}
                    },
                    "required": ["charge_id"]
                }
            },
            "update_charge_status": {
                "description": "Update the status of a charge by sending status as query parameter",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "charge_id": {"type": "string", "description": "Charge ID"},
                        "status": {"type": "string", "enum": ["pending", "completed", "failed", "cancelled"], "description": "New status (sent as query parameter)"}
                    },
                    "required": ["charge_id", "status"]
                }
            },
            "list_charges_by_status": {
                "description": "List charges filtered by status",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "status": {"type": "string", "enum": ["pending", "completed", "failed", "cancelled"], "description": "Status to filter by"}
                    },
                    "required": ["status"]
                }
            }
        }

    def handle_initialize(self, msg_id: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle initialize method"""
        print(f"Handling initialize message: {msg_id}", file=sys.stderr)
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {}
                },
                "serverInfo": {
                    "name": "charges-mcp-server",
                    "version": "1.0.0"
                }
            }
        }

    def handle_tools_list(self, msg_id: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tools/list method"""
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "tools": [
                    {"name": name, **tool_info}
                    for name, tool_info in self.tools.items()
                ]
            }
        }

    async def handle_tools_call(self, msg_id: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tools/call method"""
        tool_name = params.get("name")
        arguments = params.get("arguments", {})
        
        if tool_name not in self.tools:
            raise ValueError(f"Unknown tool: {tool_name}")
        
        result = await self.call_tool(tool_name, arguments)
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(result, indent=2)
                    }
                ]
            }
        }

    async def handle_message(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """Handle incoming MCP messages"""
        method = message.get("method")
        params = message.get("params", {})
        msg_id = message.get("id")

        print(f"Received message: {method}", file=sys.stderr)

        # Method handlers mapping
        method_handlers = {
            "initialize": self.handle_initialize,
            "tools/list": self.handle_tools_list,
            "tools/call": self.handle_tools_call
        }

        try:
            handler = method_handlers.get(method)
            if not handler:
                print(f"Unknown method: {method}", file=sys.stderr)
                return None  # Don't respond to unknown methods
            
            if asyncio.iscoroutinefunction(handler):
                return await handler(msg_id, params)
            else:
                return handler(msg_id, params)
                
        except Exception as e:
            print(f"Error handling message: {e}", file=sys.stderr)
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "error": {
                    "code": -1,
                    "message": str(e)
                }
            }

    async def call_create_charge(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Create a new charge"""
        async with httpx.AsyncClient() as client:
            response = await client.post(f"{CHARGES_API_URL}/charges", json=arguments)
            return self.format_response(response)

    async def call_list_charges(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """List all charges"""
        skip = arguments.get("skip", 0)
        limit = arguments.get("limit", 100)
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{CHARGES_API_URL}/charges?skip={skip}&limit={limit}")
            return self.format_response(response)

    async def call_get_charge(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Get a specific charge"""
        charge_id = arguments["charge_id"]
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{CHARGES_API_URL}/charges/{charge_id}")
            return self.format_response(response)

    async def call_update_charge_status(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Update charge status"""
        charge_id = arguments["charge_id"]
        status = arguments["status"]
        
        async with httpx.AsyncClient() as client:
            # Send status as query parameter, not JSON body
            response = await client.patch(f"{CHARGES_API_URL}/charges/{charge_id}/status?status={status}")
            return self.format_response(response)

    async def call_list_charges_by_status(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """List charges by status"""
        status = arguments["status"]
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{CHARGES_API_URL}/charges/status/{status}")
            return self.format_response(response)

    def format_response(self, response: httpx.Response) -> Dict[str, Any]:
        """Format HTTP response consistently"""
        if response.status_code in [200, 201]:
            return {"success": True, "data": response.json()}
        else:
            return {"success": False, "error": f"API Error: {response.status_code} - {response.text}"}

    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute the requested tool"""
        tool_handlers = {
            "create_charge": self.call_create_charge,
            "list_charges": self.call_list_charges,
            "get_charge": self.call_get_charge,
            "update_charge_status": self.call_update_charge_status,
            "list_charges_by_status": self.call_list_charges_by_status
        }

        try:
            handler = tool_handlers.get(tool_name)
            if not handler:
                return {"success": False, "error": f"Unknown tool: {tool_name}"}
            
            return await handler(arguments)
                    
        except Exception as e:
            return {"success": False, "error": f"Request failed: {str(e)}"}

    def run(self):
        """Run the MCP server using stdio (synchronous)"""
        print("MCP Server loop starting", file=sys.stderr)
        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    print("No more input, exiting", file=sys.stderr)
                    break
                
                message = json.loads(line.strip())
                response = asyncio.run(self.handle_message(message))
                
                if response:  # Only send response if not None
                    print(json.dumps(response), flush=True)
                
            except json.JSONDecodeError as e:
                print(f"JSON decode error: {e}", file=sys.stderr)
                continue
            except Exception as e:
                print(f"Unexpected error: {e}", file=sys.stderr)
                error_response = {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {
                        "code": -1,
                        "message": str(e)
                    }
                }
                print(json.dumps(error_response), flush=True)

def main():
    """Main entry point"""
    try:
        print("Creating MCP server instance", file=sys.stderr)
        server = MCPServer()
        server.run()
    except Exception as e:
        print(f"Fatal error: {e}", file=sys.stderr)
        raise

if __name__ == "__main__":
    main()