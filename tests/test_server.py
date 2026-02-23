"""
Tests for MCP Server
====================
"""

import pytest
from fastapi.testclient import TestClient

from server.app import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestMCPServer:
    """Tests for MCP server endpoints."""
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns server info."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data
    
    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "version" in data
        assert "timestamp" in data
    
    def test_list_tools(self, client):
        """Test tools/list endpoint."""
        response = client.post(
            "/mcp/tools/list",
            json={
                "jsonrpc": "2.0",
                "id": "test-1",
                "method": "tools/list"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["jsonrpc"] == "2.0"
        assert data["id"] == "test-1"
        assert "result" in data
        assert "tools" in data["result"]
        
        tools = data["result"]["tools"]
        tool_names = [t["name"] for t in tools]
        assert "read_excel" in tool_names
        assert "summarize_data" in tool_names
        assert "query_data" in tool_names
        assert "generate_insights" in tool_names
    
    def test_call_tool_invalid_method(self, client):
        """Test tools/call with wrong method returns error."""
        response = client.post(
            "/mcp/tools/call",
            json={
                "jsonrpc": "2.0",
                "id": "test-2",
                "method": "wrong/method"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == -32601  # Method not found
    
    def test_call_tool_missing_params(self, client):
        """Test tools/call without params returns error."""
        response = client.post(
            "/mcp/tools/call",
            json={
                "jsonrpc": "2.0",
                "id": "test-3",
                "method": "tools/call"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == -32602  # Invalid params
    
    def test_call_tool_not_found(self, client):
        """Test calling non-existent tool returns error."""
        response = client.post(
            "/mcp/tools/call",
            json={
                "jsonrpc": "2.0",
                "id": "test-4",
                "method": "tools/call",
                "params": {
                    "name": "nonexistent_tool",
                    "arguments": {}
                }
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "error" in data
        assert data["error"]["code"] == -32001  # Tool not found
    
    def test_generic_mcp_endpoint_tools_list(self, client):
        """Test generic /mcp endpoint with tools/list."""
        response = client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": "test-5",
                "method": "tools/list"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "result" in data
        assert "tools" in data["result"]
