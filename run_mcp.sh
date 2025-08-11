#!/bin/bash

cd "$(dirname "$0")"
source venv/bin/activate
export CHARGES_API_URL=http://localhost:8000
export PYTHONUNBUFFERED=1
exec python3 mcp_server.py