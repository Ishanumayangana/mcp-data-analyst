"""
MCP Client
==========
HTTP client for communicating with MCP servers.
"""

import json
import uuid
from typing import Any

import httpx
from loguru import logger


class MCPClientError(Exception):
    """Base exception for MCP client errors."""
    pass


class MCPConnectionError(MCPClientError):
    """Raised when connection to MCP server fails."""
    pass


class MCPRequestError(MCPClientError):
    """Raised when MCP request fails."""
    pass


class MCPClient:
    """
    Client for communicating with MCP servers.
    
    Implements JSON-RPC 2.0 protocol for MCP communication.
    """
    
    def __init__(
        self,
        server_url: str = "http://127.0.0.1:8000",
        timeout: float = 30.0
    ):
        """
        Initialize the MCP client.
        
        Args:
            server_url: Base URL of the MCP server
            timeout: Request timeout in seconds
        """
        self.server_url = server_url.rstrip('/')
        self.timeout = timeout
        self._client: httpx.AsyncClient | None = None
        
        logger.debug(f"MCPClient initialized for {self.server_url}")
    
    @property
    def client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None:
            self._client = httpx.AsyncClient(
                base_url=self.server_url,
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )
        return self._client
    
    async def close(self):
        """Close the HTTP client."""
        if self._client:
            await self._client.aclose()
            self._client = None
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
    
    def _create_request(
        self, 
        method: str, 
        params: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        Create a JSON-RPC request.
        
        Args:
            method: MCP method name
            params: Optional parameters
            
        Returns:
            JSON-RPC request dictionary
        """
        request = {
            "jsonrpc": "2.0",
            "id": str(uuid.uuid4()),
            "method": method
        }
        if params:
            request["params"] = params
        return request
    
    async def _send_request(
        self, 
        endpoint: str, 
        request: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Send a request to the MCP server.
        
        Args:
            endpoint: API endpoint
            request: JSON-RPC request
            
        Returns:
            JSON-RPC response
            
        Raises:
            MCPConnectionError: If connection fails
            MCPRequestError: If request fails
        """
        try:
            logger.debug(f"Sending request to {endpoint}: {request['method']}")
            response = await self.client.post(endpoint, json=request)
            response.raise_for_status()
            
            data = response.json()
            logger.debug(f"Received response: {data.get('id')}")
            
            # Check for errors
            if "error" in data and data["error"]:
                error = data["error"]
                raise MCPRequestError(
                    f"MCP Error [{error['code']}]: {error['message']}"
                )
            
            return data
            
        except httpx.ConnectError as e:
            logger.error(f"Connection error: {e}")
            raise MCPConnectionError(f"Failed to connect to {self.server_url}: {e}")
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error: {e}")
            raise MCPRequestError(f"HTTP error: {e}")
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}")
            raise MCPRequestError(f"Invalid JSON response: {e}")
    
    async def health_check(self) -> dict[str, Any]:
        """
        Check server health.
        
        Returns:
            Health status dictionary
        """
        try:
            response = await self.client.get("/health")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            raise MCPConnectionError(f"Health check failed: {e}")
    
    async def list_tools(self) -> list[dict[str, Any]]:
        """
        List available tools from the server.
        
        Returns:
            List of tool definitions
        """
        request = self._create_request("tools/list")
        response = await self._send_request("/mcp/tools/list", request)
        
        result = response.get("result", {})
        return result.get("tools", [])
    
    async def call_tool(
        self, 
        tool_name: str, 
        arguments: dict[str, Any]
    ) -> dict[str, Any]:
        """
        Call a tool on the server.
        
        Args:
            tool_name: Name of the tool to call
            arguments: Tool arguments
            
        Returns:
            Tool call result
        """
        request = self._create_request(
            "tools/call",
            {
                "name": tool_name,
                "arguments": arguments
            }
        )
        response = await self._send_request("/mcp/tools/call", request)
        return response.get("result", {})
    
    async def read_excel(
        self, 
        file_path: str, 
        sheet_name: str | int = 0
    ) -> dict[str, Any]:
        """
        Read an Excel file.
        
        Args:
            file_path: Path to Excel file
            sheet_name: Sheet name or index
            
        Returns:
            Excel data as dictionary
        """
        return await self.call_tool("read_excel", {
            "file_path": file_path,
            "sheet_name": sheet_name
        })
    
    async def summarize_data(
        self, 
        file_path: str, 
        context: str | None = None
    ) -> dict[str, Any]:
        """
        Get data summary with AI explanation.
        
        Args:
            file_path: Path to Excel file
            context: Optional context
            
        Returns:
            Summary result
        """
        args = {"file_path": file_path}
        if context:
            args["context"] = context
        return await self.call_tool("summarize_data", args)
    
    async def query_data(
        self, 
        file_path: str, 
        query: str
    ) -> dict[str, Any]:
        """
        Query data using natural language.
        
        Args:
            file_path: Path to Excel file
            query: Natural language query
            
        Returns:
            Query result
        """
        return await self.call_tool("query_data", {
            "file_path": file_path,
            "user_query": query
        })
    
    async def generate_insights(self, file_path: str) -> dict[str, Any]:
        """
        Generate business insights.
        
        Args:
            file_path: Path to Excel file
            
        Returns:
            Insights result
        """
        return await self.call_tool("generate_insights", {
            "file_path": file_path
        })
