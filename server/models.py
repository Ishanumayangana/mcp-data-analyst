"""
MCP Protocol Models
===================
Pydantic models for MCP (Model Context Protocol) JSON-RPC communication.
"""

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


# =============================================================================
# JSON-RPC Base Models
# =============================================================================

class JSONRPCRequest(BaseModel):
    """JSON-RPC 2.0 Request."""
    jsonrpc: Literal["2.0"] = "2.0"
    id: str | int
    method: str
    params: dict[str, Any] | None = None


class JSONRPCError(BaseModel):
    """JSON-RPC 2.0 Error."""
    code: int
    message: str
    data: Any | None = None


class JSONRPCResponse(BaseModel):
    """JSON-RPC 2.0 Response."""
    jsonrpc: Literal["2.0"] = "2.0"
    id: str | int | None
    result: Any | None = None
    error: JSONRPCError | None = None


# =============================================================================
# MCP Error Codes
# =============================================================================

class MCPErrorCode(int, Enum):
    """Standard MCP error codes."""
    # JSON-RPC standard errors
    PARSE_ERROR = -32700
    INVALID_REQUEST = -32600
    METHOD_NOT_FOUND = -32601
    INVALID_PARAMS = -32602
    INTERNAL_ERROR = -32603
    
    # MCP-specific errors
    TOOL_NOT_FOUND = -32001
    TOOL_EXECUTION_ERROR = -32002
    RESOURCE_NOT_FOUND = -32003
    PERMISSION_DENIED = -32004
    RATE_LIMITED = -32005


# =============================================================================
# MCP Content Types
# =============================================================================

class ContentType(str, Enum):
    """MCP content types."""
    TEXT = "text"
    IMAGE = "image"
    RESOURCE = "resource"


class TextContent(BaseModel):
    """Text content in MCP responses."""
    type: Literal["text"] = "text"
    text: str


class ImageContent(BaseModel):
    """Image content in MCP responses."""
    type: Literal["image"] = "image"
    data: str  # Base64 encoded
    mimeType: str = "image/png"


class ResourceContent(BaseModel):
    """Resource content in MCP responses."""
    type: Literal["resource"] = "resource"
    resource: dict[str, Any]


MCPContent = TextContent | ImageContent | ResourceContent


# =============================================================================
# MCP Tool Models
# =============================================================================

class ToolParameter(BaseModel):
    """Schema for a tool parameter."""
    type: str
    description: str | None = None
    required: bool = False
    default: Any | None = None
    enum: list[Any] | None = None


class ToolInputSchema(BaseModel):
    """JSON Schema for tool input."""
    type: Literal["object"] = "object"
    properties: dict[str, dict[str, Any]] = Field(default_factory=dict)
    required: list[str] = Field(default_factory=list)


class Tool(BaseModel):
    """MCP Tool definition."""
    name: str
    description: str
    inputSchema: ToolInputSchema


class ToolsListResult(BaseModel):
    """Result of tools/list request."""
    tools: list[Tool]


class ToolCallParams(BaseModel):
    """Parameters for tools/call request."""
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class ToolCallResult(BaseModel):
    """Result of a tool call."""
    content: list[MCPContent]
    isError: bool = False


# =============================================================================
# Tool-Specific Input/Output Models
# =============================================================================

class ReadExcelInput(BaseModel):
    """Input for read_excel tool."""
    file_path: str = Field(..., description="Path to the Excel file")
    sheet_name: str | int = Field(default=0, description="Sheet name or index")


class ReadExcelOutput(BaseModel):
    """Output for read_excel tool."""
    success: bool
    row_count: int
    column_count: int
    columns: list[str]
    data: list[dict[str, Any]]


class SummarizeDataInput(BaseModel):
    """Input for summarize_data tool."""
    file_path: str = Field(..., description="Path to the Excel file")
    context: str | None = Field(default=None, description="Additional context about the data")


class SummarizeDataOutput(BaseModel):
    """Output for summarize_data tool."""
    success: bool
    statistics: dict[str, Any]
    explanation: str


class QueryDataInput(BaseModel):
    """Input for query_data tool."""
    file_path: str = Field(..., description="Path to the Excel file")
    user_query: str = Field(..., description="Natural language query")


class QueryDataOutput(BaseModel):
    """Output for query_data tool."""
    success: bool
    generated_query: str
    result: Any
    row_count: int | None = None


class GenerateInsightsInput(BaseModel):
    """Input for generate_insights tool."""
    file_path: str = Field(..., description="Path to the Excel file")


class GenerateInsightsOutput(BaseModel):
    """Output for generate_insights tool."""
    success: bool
    insights: str


# =============================================================================
# Server Info Models
# =============================================================================

class ServerInfo(BaseModel):
    """MCP server information."""
    name: str = "mcp-excel-server"
    version: str = "1.0.0"
    description: str = "MCP server for Excel data analysis with Gemini AI"


class HealthStatus(BaseModel):
    """Health check response."""
    status: Literal["healthy", "unhealthy"]
    version: str
    gemini_configured: bool
    timestamp: str
