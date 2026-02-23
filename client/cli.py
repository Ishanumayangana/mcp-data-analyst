"""
MCP Client CLI
==============
Command-line interface for interacting with MCP servers.
"""

import asyncio
import json
import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.syntax import Syntax
from rich.markdown import Markdown
from rich import print as rprint
from loguru import logger

from client.mcp_client import MCPClient, MCPClientError, MCPConnectionError


# Configure loguru
logger.remove()
logger.add(sys.stderr, level="WARNING")

# Typer app
app = typer.Typer(
    name="mcp-client",
    help="CLI client for MCP Excel Server",
    add_completion=False
)

# Rich console
console = Console()


# =============================================================================
# Helper Functions
# =============================================================================

def get_client(server_url: str) -> MCPClient:
    """Create MCP client instance."""
    return MCPClient(server_url=server_url)


def format_json(data: dict | list | str) -> str:
    """Format data as JSON string."""
    if isinstance(data, str):
        try:
            data = json.loads(data)
        except json.JSONDecodeError:
            return data
    return json.dumps(data, indent=2, default=str)


def print_error(message: str):
    """Print error message."""
    console.print(f"[bold red]Error:[/bold red] {message}")


def print_success(message: str):
    """Print success message."""
    console.print(f"[bold green]✓[/bold green] {message}")


def print_result(result: dict, title: str = "Result"):
    """Print formatted result."""
    # Check if there's content to display
    content = result.get("content", [])
    
    if content:
        for item in content:
            if item.get("type") == "text":
                text = item.get("text", "")
                try:
                    # Try to parse as JSON for pretty printing
                    data = json.loads(text)
                    
                    # Check for AI explanation or insights
                    if "ai_explanation" in data:
                        console.print(Panel(
                            Markdown(data["ai_explanation"]),
                            title="[bold blue]AI Explanation[/bold blue]",
                            border_style="blue"
                        ))
                        
                        # Print statistics separately if present
                        if "statistics" in data:
                            syntax = Syntax(
                                json.dumps(data["statistics"], indent=2, default=str),
                                "json",
                                theme="monokai"
                            )
                            console.print(Panel(syntax, title="Statistics"))
                    
                    elif "insights" in data:
                        console.print(Panel(
                            Markdown(data["insights"]),
                            title="[bold magenta]Business Insights[/bold magenta]",
                            border_style="magenta"
                        ))
                    
                    elif "result" in data and "generated_pandas_query" in data:
                        # Query result
                        console.print(Panel(
                            f"[cyan]{data['generated_pandas_query']}[/cyan]",
                            title="Generated Query"
                        ))
                        syntax = Syntax(
                            json.dumps(data["result"], indent=2, default=str),
                            "json",
                            theme="monokai"
                        )
                        console.print(Panel(syntax, title="Query Result"))
                    
                    else:
                        # Generic JSON result
                        syntax = Syntax(
                            json.dumps(data, indent=2, default=str),
                            "json",
                            theme="monokai"
                        )
                        console.print(Panel(syntax, title=title))
                        
                except json.JSONDecodeError:
                    # Plain text
                    console.print(Panel(text, title=title))
    
    # Check for errors
    if result.get("isError"):
        print_error("Tool execution returned an error")


# =============================================================================
# CLI Commands
# =============================================================================

@app.command()
def list_tools(
    server: str = typer.Option(
        "http://127.0.0.1:8000",
        "--server", "-s",
        help="MCP server URL"
    )
):
    """List available tools on the server."""
    async def _list_tools():
        async with get_client(server) as client:
            try:
                tools = await client.list_tools()
                
                table = Table(title="Available MCP Tools")
                table.add_column("Name", style="cyan", no_wrap=True)
                table.add_column("Description", style="white")
                table.add_column("Parameters", style="yellow")
                
                for tool in tools:
                    params = tool.get("inputSchema", {}).get("required", [])
                    table.add_row(
                        tool["name"],
                        tool["description"][:60] + "..." if len(tool["description"]) > 60 else tool["description"],
                        ", ".join(params)
                    )
                
                console.print(table)
                
            except MCPConnectionError as e:
                print_error(f"Cannot connect to server: {e}")
                raise typer.Exit(1)
    
    asyncio.run(_list_tools())


@app.command("read-excel")
def read_excel(
    file_path: str = typer.Argument(..., help="Path to Excel file"),
    sheet: str = typer.Option("0", "--sheet", "-s", help="Sheet name or index"),
    server: str = typer.Option(
        "http://127.0.0.1:8000",
        "--server",
        help="MCP server URL"
    )
):
    """Read an Excel file and display its contents."""
    async def _read_excel():
        async with get_client(server) as client:
            try:
                # Convert sheet to int if possible
                try:
                    sheet_val = int(sheet)
                except ValueError:
                    sheet_val = sheet
                
                console.print(f"[dim]Reading {file_path}...[/dim]")
                result = await client.read_excel(file_path, sheet_val)
                print_result(result, "Excel Data")
                
            except MCPClientError as e:
                print_error(str(e))
                raise typer.Exit(1)
    
    asyncio.run(_read_excel())


@app.command()
def summarize(
    file_path: str = typer.Argument(..., help="Path to Excel file"),
    context: str = typer.Option(None, "--context", "-c", help="Additional context"),
    server: str = typer.Option(
        "http://127.0.0.1:8000",
        "--server",
        help="MCP server URL"
    )
):
    """Generate statistical summary with AI explanation."""
    async def _summarize():
        async with get_client(server) as client:
            try:
                console.print(f"[dim]Analyzing {file_path}...[/dim]")
                result = await client.summarize_data(file_path, context)
                print_result(result, "Data Summary")
                
            except MCPClientError as e:
                print_error(str(e))
                raise typer.Exit(1)
    
    asyncio.run(_summarize())


@app.command()
def query(
    file_path: str = typer.Argument(..., help="Path to Excel file"),
    user_query: str = typer.Argument(..., help="Natural language query"),
    server: str = typer.Option(
        "http://127.0.0.1:8000",
        "--server",
        help="MCP server URL"
    )
):
    """Query data using natural language."""
    async def _query():
        async with get_client(server) as client:
            try:
                console.print(f"[dim]Processing query: '{user_query}'...[/dim]")
                result = await client.query_data(file_path, user_query)
                print_result(result, "Query Result")
                
            except MCPClientError as e:
                print_error(str(e))
                raise typer.Exit(1)
    
    asyncio.run(_query())


@app.command()
def insights(
    file_path: str = typer.Argument(..., help="Path to Excel file"),
    server: str = typer.Option(
        "http://127.0.0.1:8000",
        "--server",
        help="MCP server URL"
    )
):
    """Generate AI-powered business insights."""
    async def _insights():
        async with get_client(server) as client:
            try:
                console.print(f"[dim]Generating insights for {file_path}...[/dim]")
                result = await client.generate_insights(file_path)
                print_result(result, "Business Insights")
                
            except MCPClientError as e:
                print_error(str(e))
                raise typer.Exit(1)
    
    asyncio.run(_insights())


@app.command()
def health(
    server: str = typer.Option(
        "http://127.0.0.1:8000",
        "--server", "-s",
        help="MCP server URL"
    )
):
    """Check server health status."""
    async def _health():
        async with get_client(server) as client:
            try:
                status = await client.health_check()
                
                color = "green" if status.get("status") == "healthy" else "red"
                console.print(Panel(
                    f"[bold {color}]Status: {status.get('status', 'unknown').upper()}[/bold {color}]\n\n"
                    f"Version: {status.get('version', 'unknown')}\n"
                    f"Gemini: {'✓ Configured' if status.get('gemini_configured') else '✗ Not configured'}\n"
                    f"Time: {status.get('timestamp', 'unknown')}",
                    title="Server Health"
                ))
                
            except MCPConnectionError as e:
                print_error(f"Cannot connect to server at {server}")
                raise typer.Exit(1)
    
    asyncio.run(_health())


@app.command()
def interactive(
    server: str = typer.Option(
        "http://127.0.0.1:8000",
        "--server", "-s",
        help="MCP server URL"
    )
):
    """Start interactive mode."""
    console.print(Panel(
        "[bold cyan]MCP Client Interactive Mode[/bold cyan]\n\n"
        "Commands:\n"
        "  [green]list[/green]       - List available tools\n"
        "  [green]read[/green] FILE  - Read Excel file\n"
        "  [green]summarize[/green] FILE - Summarize data\n"
        "  [green]query[/green] FILE QUERY - Query data\n"
        "  [green]insights[/green] FILE - Generate insights\n"
        "  [green]health[/green]     - Check server health\n"
        "  [green]help[/green]       - Show help\n"
        "  [green]quit[/green]       - Exit\n",
        title="Welcome"
    ))
    
    async def _interactive():
        async with get_client(server) as client:
            while True:
                try:
                    command = console.input("\n[bold cyan]mcp>[/bold cyan] ").strip()
                    
                    if not command:
                        continue
                    
                    parts = command.split(maxsplit=2)
                    cmd = parts[0].lower()
                    
                    if cmd in ("quit", "exit", "q"):
                        console.print("[dim]Goodbye![/dim]")
                        break
                    
                    elif cmd == "help":
                        console.print(
                            "  [green]list[/green]              - List available tools\n"
                            "  [green]read[/green] <file>       - Read Excel file\n"
                            "  [green]summarize[/green] <file>  - Summarize data with AI\n"
                            "  [green]query[/green] <file> <q>  - Query data with natural language\n"
                            "  [green]insights[/green] <file>   - Generate business insights\n"
                            "  [green]health[/green]            - Check server health\n"
                            "  [green]quit[/green]              - Exit"
                        )
                    
                    elif cmd == "list":
                        tools = await client.list_tools()
                        for tool in tools:
                            console.print(f"  [cyan]{tool['name']}[/cyan]: {tool['description'][:50]}...")
                    
                    elif cmd == "health":
                        status = await client.health_check()
                        console.print(f"  Status: [green]{status.get('status')}[/green]")
                    
                    elif cmd == "read" and len(parts) >= 2:
                        result = await client.read_excel(parts[1])
                        print_result(result)
                    
                    elif cmd == "summarize" and len(parts) >= 2:
                        result = await client.summarize_data(parts[1])
                        print_result(result)
                    
                    elif cmd == "query" and len(parts) >= 3:
                        result = await client.query_data(parts[1], parts[2])
                        print_result(result)
                    
                    elif cmd == "insights" and len(parts) >= 2:
                        result = await client.generate_insights(parts[1])
                        print_result(result)
                    
                    else:
                        print_error(f"Unknown command or missing arguments: {command}")
                        
                except MCPClientError as e:
                    print_error(str(e))
                except KeyboardInterrupt:
                    console.print("\n[dim]Use 'quit' to exit[/dim]")
    
    asyncio.run(_interactive())


def main():
    """Main entry point."""
    app()


if __name__ == "__main__":
    main()
