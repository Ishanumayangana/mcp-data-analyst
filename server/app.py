"""
MCP Server Application
======================
FastAPI application implementing the Model Context Protocol.
"""

import sys
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from server.config import settings
from server.models import (
    JSONRPCRequest,
    JSONRPCResponse,
    JSONRPCError,
    MCPErrorCode,
    ServerInfo,
    HealthStatus,
    ToolsListResult,
    ToolCallParams,
)
from server.tools import ToolRegistry


# =============================================================================
# Logging Configuration
# =============================================================================

def configure_logging():
    """Configure loguru logging."""
    # Remove default handler
    logger.remove()
    
    # Add console handler
    logger.add(
        sys.stderr,
        format=settings.log_format,
        level=settings.log_level,
        colorize=True
    )
    
    # Add file handler
    logger.add(
        "logs/mcp_server_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="7 days",
        level="DEBUG",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}"
    )


# =============================================================================
# Application Lifecycle
# =============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager."""
    # Startup
    configure_logging()
    logger.info("=" * 50)
    logger.info("MCP Server Starting")
    logger.info(f"Host: {settings.mcp_server_host}")
    logger.info(f"Port: {settings.mcp_server_port}")
    logger.info(f"Gemini configured: {bool(settings.gemini_api_key)}")
    logger.info(f"Registered tools: {list(ToolRegistry.get_all_tools().keys())}")
    logger.info("=" * 50)
    
    yield
    
    # Shutdown
    logger.info("MCP Server Shutting Down")


# =============================================================================
# FastAPI Application
# =============================================================================

app = FastAPI(
    title="MCP Excel Server",
    description="Model Context Protocol server for Excel data analysis with Gemini AI",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# Helper Functions
# =============================================================================

def create_error_response(
    request_id: str | int | None,
    code: MCPErrorCode,
    message: str,
    data: any = None
) -> JSONRPCResponse:
    """Create a JSON-RPC error response."""
    return JSONRPCResponse(
        id=request_id,
        error=JSONRPCError(
            code=code.value,
            message=message,
            data=data
        )
    )


def create_success_response(
    request_id: str | int,
    result: any
) -> JSONRPCResponse:
    """Create a JSON-RPC success response."""
    return JSONRPCResponse(
        id=request_id,
        result=result
    )


# =============================================================================
# API Endpoints
# =============================================================================

@app.get("/", response_model=ServerInfo)
async def root():
    """Get server information."""
    return ServerInfo()


@app.get("/health", response_model=HealthStatus)
async def health_check():
    """Health check endpoint."""
    return HealthStatus(
        status="healthy",
        version="1.0.0",
        gemini_configured=bool(settings.gemini_api_key),
        timestamp=datetime.now(timezone.utc).isoformat()
    )


@app.post("/mcp/tools/list", response_model=JSONRPCResponse)
async def list_tools(request: JSONRPCRequest):
    """
    MCP tools/list endpoint.
    
    Returns list of all available tools with their schemas.
    """
    logger.info(f"tools/list request from {request.id}")
    
    if request.method != "tools/list":
        return create_error_response(
            request.id,
            MCPErrorCode.METHOD_NOT_FOUND,
            f"Method not found: {request.method}"
        )
    
    tools = ToolRegistry.list_tools()
    result = ToolsListResult(tools=tools)
    
    logger.info(f"Returning {len(tools)} tools")
    return create_success_response(request.id, result.model_dump())


@app.post("/mcp/tools/call", response_model=JSONRPCResponse)
async def call_tool(request: JSONRPCRequest):
    """
    MCP tools/call endpoint.
    
    Executes a tool with provided arguments.
    """
    logger.info(f"tools/call request from {request.id}")
    
    if request.method != "tools/call":
        return create_error_response(
            request.id,
            MCPErrorCode.METHOD_NOT_FOUND,
            f"Method not found: {request.method}"
        )
    
    # Validate params
    if not request.params:
        return create_error_response(
            request.id,
            MCPErrorCode.INVALID_PARAMS,
            "Missing params"
        )
    
    try:
        params = ToolCallParams(**request.params)
    except Exception as e:
        return create_error_response(
            request.id,
            MCPErrorCode.INVALID_PARAMS,
            f"Invalid params: {e}"
        )
    
    # Get the tool
    tool = ToolRegistry.get_tool(params.name)
    if not tool:
        logger.error(f"Tool not found: {params.name}")
        return create_error_response(
            request.id,
            MCPErrorCode.TOOL_NOT_FOUND,
            f"Tool not found: {params.name}"
        )
    
    logger.info(f"Executing tool: {params.name}")
    
    try:
        # Execute the tool
        result = await tool.execute(params.arguments)
        
        logger.info(f"Tool {params.name} executed successfully")
        return create_success_response(request.id, result.model_dump())
        
    except Exception as e:
        logger.exception(f"Tool execution error: {e}")
        return create_error_response(
            request.id,
            MCPErrorCode.TOOL_EXECUTION_ERROR,
            f"Tool execution failed: {e}"
        )


# =============================================================================
# Generic MCP Endpoint (for flexibility)
# =============================================================================

@app.post("/mcp", response_model=JSONRPCResponse)
async def mcp_endpoint(request: JSONRPCRequest):
    """
    Generic MCP endpoint that routes to appropriate handler.
    """
    logger.debug(f"MCP request: method={request.method}, id={request.id}")
    
    # Route based on method
    if request.method == "tools/list":
        return await list_tools(request)
    elif request.method == "tools/call":
        return await call_tool(request)
    else:
        return create_error_response(
            request.id,
            MCPErrorCode.METHOD_NOT_FOUND,
            f"Method not found: {request.method}"
        )
