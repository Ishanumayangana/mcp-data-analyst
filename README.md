# MCP Server & Client - Excel Data Analysis with AI

A production-ready **Model Context Protocol (MCP)** implementation for Excel data analysis powered by Google Gemini AI.

## Features

- 📊 **Read Excel Files** - Load and display Excel data
- 🤖 **AI-Powered Queries** - Ask natural language questions about your data
- 📈 **Data Summarization** - Get automatic statistical summaries
- 💡 **Generate Insights** - AI-generated business insights
- 🔒 **Secure Query Execution** - Sandboxed pandas operations

## Project Structure

```
MCP Project/
├── server/                 # FastAPI MCP Server
│   ├── app.py             # Main application
│   ├── config.py          # Configuration settings
│   ├── models.py          # Pydantic models
│   └── tools/             # MCP Tools
│       ├── read_excel.py
│       ├── summarize_data.py
│       ├── query_data.py
│       └── generate_insights.py
├── client/                 # CLI Client
│   ├── cli.py             # Typer CLI commands
│   └── mcp_client.py      # HTTP client
├── utils/                  # Utilities
│   ├── excel_handler.py   # Excel operations
│   ├── gemini_client.py   # Google Gemini API
│   └── safe_eval.py       # Secure query executor
├── data/                   # Sample data
│   └── sample_sales.xlsx
├── tests/                  # Unit tests
├── .env                    # API keys (create this)
├── requirements.txt        # Dependencies
├── run_server.bat          # Start server (Windows)
└── run_client.bat          # Start client (Windows)
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure API Key

Create `.env` file:
```
GEMINI_API_KEY=your_api_key_here
```

Get your API key from: https://aistudio.google.com/apikey

### 3. Run Server

**Windows:**
```bash
run_server.bat
```

**Or manually:**
```bash
python -m server
```

Server runs at: http://127.0.0.1:8000

### 4. Run Client (in separate terminal)

**Windows:**
```bash
run_client.bat
```

**Or use commands directly:**
```bash
python -m client <command>
```

## Client Commands

| Command | Description |
|---------|-------------|
| `health` | Check server status |
| `list-tools` | Show available MCP tools |
| `read-excel FILE` | Read and display Excel file |
| `summarize FILE` | Get AI-powered data summary |
| `query FILE "QUESTION"` | Ask questions about data |
| `insights FILE` | Generate AI business insights |
| `interactive` | Interactive mode |

## Usage Examples

```bash
# Check server health
python -m client health

# List available tools
python -m client list-tools

# Read Excel file
python -m client read-excel "data/sample_sales.xlsx"

# Ask questions about data (requires Gemini API)
python -m client query "data/sample_sales.xlsx" "What are the top 5 products by revenue?"

# Get AI summary
python -m client summarize "data/sample_sales.xlsx"

# Generate insights
python -m client insights "data/sample_sales.xlsx"
```

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Server health check |
| `/mcp/tools/list` | POST | List available tools |
| `/mcp/tools/call` | POST | Execute a tool |

## MCP Tools

### 1. read_excel
Read Excel file contents.
```json
{
  "file_path": "data/sample_sales.xlsx",
  "sheet": 0
}
```

### 2. summarize_data
Get statistical summary with AI insights.
```json
{
  "file_path": "data/sample_sales.xlsx"
}
```

### 3. query_data
Natural language queries about data.
```json
{
  "file_path": "data/sample_sales.xlsx",
  "query": "Total revenue by region"
}
```

### 4. generate_insights
AI-generated business insights.
```json
{
  "file_path": "data/sample_sales.xlsx"
}
```

## Configuration

Environment variables (`.env`):

| Variable | Default | Description |
|----------|---------|-------------|
| `GEMINI_API_KEY` | - | Google Gemini API key (required for AI features) |
| `GEMINI_MODEL` | gemini-2.0-flash | Gemini model name |
| `HOST` | 127.0.0.1 | Server host |
| `PORT` | 8000 | Server port |
| `MAX_FILE_SIZE_MB` | 50 | Max Excel file size |
| `LOG_LEVEL` | INFO | Logging level |

## Requirements

- Python 3.11+
- Google Gemini API key (for AI features)

## Tech Stack

- **FastAPI** - Web framework
- **Typer + Rich** - CLI interface
- **pandas + openpyxl** - Excel handling
- **google-generativeai** - Gemini AI
- **Pydantic** - Data validation
- **httpx** - Async HTTP client
- **Loguru** - Logging

