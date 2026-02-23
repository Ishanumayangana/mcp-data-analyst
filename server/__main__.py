"""
MCP Server Entry Point
======================
Run the MCP server with: python -m server
"""

import argparse
import uvicorn

from server.config import settings


def main():
    """Main entry point for MCP server."""
    parser = argparse.ArgumentParser(description="MCP Excel Server")
    parser.add_argument(
        "--host",
        type=str,
        default=settings.mcp_server_host,
        help=f"Server host (default: {settings.mcp_server_host})"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=settings.mcp_server_port,
        help=f"Server port (default: {settings.mcp_server_port})"
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="Enable auto-reload for development"
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="info",
        choices=["debug", "info", "warning", "error"],
        help="Logging level"
    )
    
    args = parser.parse_args()
    
    print(f"""
╔══════════════════════════════════════════════════════════════╗
║                    MCP Excel Server                          ║
╠══════════════════════════════════════════════════════════════╣
║  Starting server at http://{args.host}:{args.port}                    ║
║                                                              ║
║  Endpoints:                                                  ║
║    GET  /           - Server info                            ║
║    GET  /health     - Health check                           ║
║    POST /mcp/tools/list - List available tools               ║
║    POST /mcp/tools/call - Execute a tool                     ║
║    POST /mcp        - Generic MCP endpoint                   ║
║                                                              ║
║  Press CTRL+C to stop                                        ║
╚══════════════════════════════════════════════════════════════╝
""")
    
    uvicorn.run(
        "server.app:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=args.log_level
    )


if __name__ == "__main__":
    main()
