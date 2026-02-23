"""
Read Excel Tool
===============
MCP tool for reading Excel files and returning JSON representation.
"""

import json
from typing import Any, ClassVar

from loguru import logger

from server.models import ToolInputSchema, ToolCallResult
from server.tools.base import BaseTool, ToolRegistry
from utils.excel_handler import ExcelHandler, ExcelHandlerError


@ToolRegistry.register
class ReadExcelTool(BaseTool):
    """
    Read an Excel file and return its contents as JSON.
    
    Validates file existence and type, then converts the data
    to a JSON-serializable format.
    """
    
    name: ClassVar[str] = "read_excel"
    description: ClassVar[str] = (
        "Read an Excel file (.xlsx, .xls) and return its contents as JSON. "
        "Validates file existence, checks file type, and handles errors properly. "
        "Returns column names, row count, and all data in JSON format."
    )
    input_schema: ClassVar[ToolInputSchema] = ToolInputSchema(
        properties={
            "file_path": {
                "type": "string",
                "description": "Absolute or relative path to the Excel file"
            },
            "sheet_name": {
                "type": ["string", "integer"],
                "description": "Sheet name or index to read (default: first sheet)",
                "default": 0
            }
        },
        required=["file_path"]
    )
    
    def __init__(self):
        """Initialize the tool with Excel handler."""
        self.excel_handler = ExcelHandler()
    
    async def execute(self, arguments: dict[str, Any]) -> ToolCallResult:
        """
        Execute the read_excel tool.
        
        Args:
            arguments: {"file_path": str, "sheet_name": str|int (optional)}
            
        Returns:
            ToolCallResult with JSON data or error
        """
        file_path = arguments.get("file_path")
        sheet_name = arguments.get("sheet_name", 0)
        
        if not file_path:
            return self.error_result("file_path is required")
        
        logger.info(f"Reading Excel file: {file_path}")
        
        try:
            # Read the Excel file
            df = self.excel_handler.read_excel(file_path, sheet_name=sheet_name)
            
            # Convert to JSON-serializable format
            result = {
                "success": True,
                "file_path": str(file_path),
                "sheet_name": sheet_name,
                "row_count": len(df),
                "column_count": len(df.columns),
                "columns": list(df.columns),
                "dtypes": {col: str(dtype) for col, dtype in df.dtypes.items()},
                "data": self.excel_handler.to_dict(df, orient='records')
            }
            
            # Convert datetime objects to strings for JSON serialization
            result_json = json.dumps(result, indent=2, default=str)
            
            logger.info(f"Successfully read {len(df)} rows from {file_path}")
            return self.success_result(result_json)
            
        except ExcelHandlerError as e:
            logger.error(f"Excel handler error: {e}")
            return self.error_result(str(e))
        except Exception as e:
            logger.exception(f"Unexpected error reading Excel file: {e}")
            return self.error_result(f"Unexpected error: {e}")
