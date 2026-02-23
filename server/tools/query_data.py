"""
Query Data Tool
===============
MCP tool for natural language querying of Excel data.
"""

import json
from typing import Any, ClassVar

import pandas as pd
from loguru import logger

from server.config import settings
from server.models import ToolInputSchema, ToolCallResult
from server.tools.base import BaseTool, ToolRegistry
from utils.excel_handler import ExcelHandler, ExcelHandlerError
from utils.gemini_client import GeminiClient, GeminiClientError
from utils.safe_eval import SafePandasEvaluator, SafeEvalError


@ToolRegistry.register
class QueryDataTool(BaseTool):
    """
    Query Excel data using natural language.
    
    Converts natural language queries to pandas operations using Gemini,
    then safely executes the generated query in a sandboxed environment.
    """
    
    name: ClassVar[str] = "query_data"
    description: ClassVar[str] = (
        "Query Excel data using natural language. "
        "Converts your question to a pandas query using AI, then safely executes it. "
        "Example: 'What are the top 5 products by revenue?' or 'Show sales by region'"
    )
    input_schema: ClassVar[ToolInputSchema] = ToolInputSchema(
        properties={
            "file_path": {
                "type": "string",
                "description": "Absolute or relative path to the Excel file"
            },
            "user_query": {
                "type": "string",
                "description": "Natural language query about the data"
            }
        },
        required=["file_path", "user_query"]
    )
    
    def __init__(self):
        """Initialize the tool with handlers."""
        self.excel_handler = ExcelHandler()
        self.safe_evaluator = SafePandasEvaluator(strict_mode=settings.safe_eval_strict_mode)
        self._gemini_client: GeminiClient | None = None
    
    @property
    def gemini_client(self) -> GeminiClient:
        """Lazy initialization of Gemini client."""
        if self._gemini_client is None:
            self._gemini_client = GeminiClient(
                api_key=settings.gemini_api_key,
                model_name=settings.gemini_model,
                temperature=0.3,  # Lower temperature for code generation
                max_output_tokens=settings.gemini_max_tokens
            )
        return self._gemini_client
    
    async def execute(self, arguments: dict[str, Any]) -> ToolCallResult:
        """
        Execute the query_data tool.
        
        Args:
            arguments: {"file_path": str, "user_query": str}
            
        Returns:
            ToolCallResult with query results or error
        """
        file_path = arguments.get("file_path")
        user_query = arguments.get("user_query")
        
        if not file_path:
            return self.error_result("file_path is required")
        if not user_query:
            return self.error_result("user_query is required")
        
        logger.info(f"Processing query: '{user_query}' on file: {file_path}")
        
        try:
            # Read the Excel file
            df = self.excel_handler.read_excel(file_path)
            
            # Get schema and sample data for context
            schema = self.excel_handler.get_schema(df)
            sample_data = self.excel_handler.get_sample_rows(df, n=3)
            
            logger.info("Generating pandas query with Gemini")
            
            # Generate pandas query using Gemini
            generated_query = await self.gemini_client.generate_pandas_query(
                schema=schema,
                user_query=user_query,
                sample_data=sample_data
            )
            
            logger.info(f"Generated query: {generated_query}")
            
            # Validate and execute the query safely
            logger.info("Executing query in sandboxed environment")
            query_result = self.safe_evaluator.execute(generated_query, df)
            
            # Format the result
            formatted_result = self._format_result(query_result)
            
            result = {
                "success": True,
                "file_path": str(file_path),
                "user_query": user_query,
                "generated_pandas_query": generated_query,
                "result": formatted_result,
                "result_type": type(query_result).__name__
            }
            
            # Add row count if applicable
            if isinstance(query_result, (pd.DataFrame, pd.Series)):
                result["row_count"] = len(query_result)
            
            result_json = json.dumps(result, indent=2, default=str)
            
            logger.info("Query executed successfully")
            return self.success_result(result_json)
            
        except ExcelHandlerError as e:
            logger.error(f"Excel handler error: {e}")
            return self.error_result(str(e))
        except GeminiClientError as e:
            logger.error(f"Gemini client error: {e}")
            return self.error_result(f"Failed to generate query: {e}")
        except SafeEvalError as e:
            logger.error(f"Safe eval error: {e}")
            return self.error_result(f"Query execution failed: {e}")
        except Exception as e:
            logger.exception(f"Unexpected error processing query: {e}")
            return self.error_result(f"Unexpected error: {e}")
    
    def _format_result(self, result: Any) -> Any:
        """
        Format query result for JSON serialization.
        
        Args:
            result: Query result (DataFrame, Series, or other)
            
        Returns:
            JSON-serializable result
        """
        if isinstance(result, pd.DataFrame):
            # Limit output size
            if len(result) > 100:
                logger.warning(f"Result has {len(result)} rows, truncating to 100")
                result = result.head(100)
            return {
                "type": "dataframe",
                "columns": list(result.columns),
                "data": result.to_dict(orient='records')
            }
        elif isinstance(result, pd.Series):
            if len(result) > 100:
                logger.warning(f"Result has {len(result)} rows, truncating to 100")
                result = result.head(100)
            return {
                "type": "series",
                "name": result.name,
                "data": result.to_dict()
            }
        elif isinstance(result, (int, float, str, bool)):
            return {
                "type": "scalar",
                "value": result
            }
        else:
            return {
                "type": str(type(result).__name__),
                "value": str(result)
            }
