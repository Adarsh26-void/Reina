import os
import requests

MCP_URL = "http://127.0.0.1:3847/mcp"
MCP_TOKEN = os.environ.get("COMPROOT_MCP_TOKEN", "")

HEADERS = {
    "Content-Type": "application/json",
    "Accept": "application/json, text/event-stream",
    "Authorization": f"Bearer {MCP_TOKEN}",
}

def list_tools():
    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/list",
        "params": {},
    }
    res = requests.post(MCP_URL, json=payload, headers=HEADERS, timeout=10)
    return res.json()

def call_tool(name, arguments=None):
    payload = {
        "jsonrpc": "2.0",
        "id": 2,
        "method": "tools/call",
        "params": {
            "name": name,
            "arguments": arguments or {},
        },
    }
    res = requests.post(MCP_URL, json=payload, headers=HEADERS, timeout=15)
    return res.json()

if __name__ == "__main__":
    print(list_tools())
