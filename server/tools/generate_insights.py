"""
Generate Insights Tool
======================
MCP tool for generating AI-powered business insights from data.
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
class GenerateInsightsTool(BaseTool):
    """
    Generate AI-powered business insights from Excel data.
    
    Sends data schema, sample rows, and statistics to Gemini
    to produce actionable business insights.
    """
    
    name: ClassVar[str] = "generate_insights"
    description: ClassVar[str] = (
        "Generate AI-powered business insights from Excel data. "
        "Analyzes the data structure, patterns, and statistics to provide "
        "actionable recommendations, trends, and key findings."
    )
    input_schema: ClassVar[ToolInputSchema] = ToolInputSchema(
        properties={
            "file_path": {
                "type": "string",
                "description": "Absolute or relative path to the Excel file"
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
                temperature=0.8,  # Higher temperature for creative insights
                max_output_tokens=settings.gemini_max_tokens
            )
        return self._gemini_client
    
    async def execute(self, arguments: dict[str, Any]) -> ToolCallResult:
        """
        Execute the generate_insights tool.
        
        Args:
            arguments: {"file_path": str}
            
        Returns:
            ToolCallResult with business insights or error
        """
        file_path = arguments.get("file_path")
        
        if not file_path:
            return self.error_result("file_path is required")
        
        logger.info(f"Generating insights for: {file_path}")
        
        try:
            # Read the Excel file
            df = self.excel_handler.read_excel(file_path)
            
            # Gather data context
            schema = self.excel_handler.get_schema(df)
            sample_data = self.excel_handler.get_sample_rows(df, n=10)
            summary_stats = self.excel_handler.get_summary_stats(df)
            
            logger.info("Requesting insights from Gemini")
            
            # Generate insights
            insights = await self.gemini_client.generate_insights(
                schema=schema,
                sample_data=sample_data,
                summary_stats=summary_stats
            )
            
            # Build result
            result = {
                "success": True,
                "file_path": str(file_path),
                "data_overview": {
                    "rows": len(df),
                    "columns": len(df.columns),
                    "column_names": list(df.columns)
                },
                "insights": insights
            }
            
            result_json = json.dumps(result, indent=2, default=str)
            
            logger.info("Successfully generated insights")
            return self.success_result(result_json)
            
        except ExcelHandlerError as e:
            logger.error(f"Excel handler error: {e}")
            return self.error_result(str(e))
        except GeminiClientError as e:
            logger.error(f"Gemini client error: {e}")
            return self.error_result(f"Failed to generate insights: {e}")
        except Exception as e:
            logger.exception(f"Unexpected error generating insights: {e}")
            return self.error_result(f"Unexpected error: {e}")
