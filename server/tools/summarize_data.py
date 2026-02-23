"""
Summarize Data Tool
===================
MCP tool for generating statistical summaries with AI explanation.
"""

import json
from typing import Any, ClassVar

from loguru import logger

from server.config import settings
from server.models import ToolInputSchema, ToolCallResult
from server.tools.base import BaseTool, ToolRegistry
from utils.excel_handler import ExcelHandler, ExcelHandlerError
from utils.gemini_client import GeminiClient, GeminiClientError


@ToolRegistry.register
class SummarizeDataTool(BaseTool):
    """
    Generate statistical summary of Excel data with AI explanation.
    
    Reads the Excel file, calculates comprehensive statistics,
    and sends them to Gemini for natural language explanation.
    """
    
    name: ClassVar[str] = "summarize_data"
    description: ClassVar[str] = (
        "Generate a statistical summary of Excel data with AI-powered explanation. "
        "Calculates mean, std, null counts, unique values, and other statistics. "
        "Uses Google Gemini to provide a natural language explanation of the data."
    )
    input_schema: ClassVar[ToolInputSchema] = ToolInputSchema(
        properties={
            "file_path": {
                "type": "string",
                "description": "Absolute or relative path to the Excel file"
            },
            "context": {
                "type": "string",
                "description": "Optional context about the data to help Gemini provide better insights"
            }
        },
        required=["file_path"]
    )
    
    def __init__(self):
        """Initialize the tool with handlers."""
        self.excel_handler = ExcelHandler()
        self._gemini_client: GeminiClient | None = None
    
    @property
    def gemini_client(self) -> GeminiClient:
        """Lazy initialization of Gemini client."""
        if self._gemini_client is None:
            self._gemini_client = GeminiClient(
                api_key=settings.gemini_api_key,
                model_name=settings.gemini_model,
                temperature=settings.gemini_temperature,
                max_output_tokens=settings.gemini_max_tokens
            )
        return self._gemini_client
    
    async def execute(self, arguments: dict[str, Any]) -> ToolCallResult:
        """
        Execute the summarize_data tool.
        
        Args:
            arguments: {"file_path": str, "context": str (optional)}
            
        Returns:
            ToolCallResult with statistics and AI explanation
        """
        file_path = arguments.get("file_path")
        context = arguments.get("context")
        
        if not file_path:
            return self.error_result("file_path is required")
        
        logger.info(f"Summarizing data from: {file_path}")
        
        try:
            # Read the Excel file
            df = self.excel_handler.read_excel(file_path)
            
            # Generate summary statistics
            stats = self.excel_handler.get_summary_stats(df)
            
            logger.info("Requesting AI explanation from Gemini")
            
            # Get AI explanation
            explanation = await self.gemini_client.summarize_data(stats, context)
            
            # Build result
            result = {
                "success": True,
                "file_path": str(file_path),
                "statistics": stats,
                "ai_explanation": explanation
            }
            
            result_json = json.dumps(result, indent=2, default=str)
            
            logger.info("Successfully generated data summary")
            return self.success_result(result_json)
            
        except ExcelHandlerError as e:
            logger.error(f"Excel handler error: {e}")
            return self.error_result(str(e))
        except GeminiClientError as e:
            logger.error(f"Gemini client error: {e}")
            # Still return statistics even if AI fails
            if 'stats' in locals():
                result = {
                    "success": True,
                    "file_path": str(file_path),
                    "statistics": stats,
                    "ai_explanation": f"AI explanation unavailable: {e}"
                }
                return self.success_result(json.dumps(result, indent=2, default=str))
            return self.error_result(str(e))
        except Exception as e:
            logger.exception(f"Unexpected error summarizing data: {e}")
            return self.error_result(f"Unexpected error: {e}")
