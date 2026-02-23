"""
Gemini Client Utility
=====================
Wrapper for Google Gemini API integration.
"""

import os
from typing import Any

import google.generativeai as genai
from loguru import logger


class GeminiClientError(Exception):
    """Base exception for Gemini client errors."""
    pass


class GeminiConfigError(GeminiClientError):
    """Raised when there's a configuration error."""
    pass


class GeminiAPIError(GeminiClientError):
    """Raised when there's an API error."""
    pass


class GeminiClient:
    """
    Client for interacting with Google Gemini API.
    
    Attributes:
        model_name: Name of the Gemini model to use
        generation_config: Configuration for text generation
    """
    
    DEFAULT_MODEL = "gemini-2.0-flash"
    
    def __init__(
        self,
        api_key: str | None = None,
        model_name: str | None = None,
        temperature: float = 0.7,
        max_output_tokens: int = 2048
    ):
        """
        Initialize the Gemini client.
        
        Args:
            api_key: Gemini API key (defaults to GEMINI_API_KEY env var)
            model_name: Model to use (defaults to gemini-1.5-flash)
            temperature: Generation temperature (0.0 to 1.0)
            max_output_tokens: Maximum tokens in response
            
        Raises:
            GeminiConfigError: If API key is not provided
        """
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        if not self.api_key:
            raise GeminiConfigError(
                "Gemini API key not found. Set GEMINI_API_KEY environment variable "
                "or pass api_key parameter."
            )
        
        self.model_name = model_name or self.DEFAULT_MODEL
        self.temperature = temperature
        self.max_output_tokens = max_output_tokens
        
        # Configure the API
        genai.configure(api_key=self.api_key)
        
        # Initialize the model
        self.generation_config = genai.GenerationConfig(
            temperature=self.temperature,
            max_output_tokens=self.max_output_tokens,
        )
        
        self.model = genai.GenerativeModel(
            model_name=self.model_name,
            generation_config=self.generation_config
        )
        
        logger.info(f"Gemini client initialized with model: {self.model_name}")
    
    async def generate_text(self, prompt: str) -> str:
        """
        Generate text using Gemini API.
        
        Args:
            prompt: The prompt to send to Gemini
            
        Returns:
            Generated text response
            
        Raises:
            GeminiAPIError: If there's an error calling the API
        """
        try:
            logger.debug(f"Sending prompt to Gemini (length: {len(prompt)} chars)")
            response = await self.model.generate_content_async(prompt)
            
            if not response.text:
                raise GeminiAPIError("Empty response from Gemini API")
            
            logger.debug(f"Received response (length: {len(response.text)} chars)")
            return response.text
            
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise GeminiAPIError(f"Failed to generate text: {e}") from e
    
    def generate_text_sync(self, prompt: str) -> str:
        """
        Synchronous version of generate_text.
        
        Args:
            prompt: The prompt to send to Gemini
            
        Returns:
            Generated text response
        """
        try:
            logger.debug(f"Sending prompt to Gemini (length: {len(prompt)} chars)")
            response = self.model.generate_content(prompt)
            
            if not response.text:
                raise GeminiAPIError("Empty response from Gemini API")
            
            logger.debug(f"Received response (length: {len(response.text)} chars)")
            return response.text
            
        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise GeminiAPIError(f"Failed to generate text: {e}") from e
    
    async def summarize_data(
        self, 
        data_summary: dict[str, Any],
        context: str | None = None
    ) -> str:
        """
        Generate a natural language summary of data statistics.
        
        Args:
            data_summary: Dictionary containing data statistics
            context: Additional context about the data
            
        Returns:
            Natural language explanation of the data
        """
        prompt = self._build_summary_prompt(data_summary, context)
        return await self.generate_text(prompt)
    
    async def generate_pandas_query(
        self,
        schema: dict[str, Any],
        user_query: str,
        sample_data: dict[str, Any] | None = None
    ) -> str:
        """
        Generate a pandas query based on user's natural language request.
        
        Args:
            schema: DataFrame schema information
            user_query: User's natural language query
            sample_data: Optional sample data for context
            
        Returns:
            Generated pandas query string
        """
        prompt = self._build_query_prompt(schema, user_query, sample_data)
        response = await self.generate_text(prompt)
        
        # Extract code from response (handle markdown code blocks)
        return self._extract_code(response)
    
    async def generate_insights(
        self,
        schema: dict[str, Any],
        sample_data: dict[str, Any],
        summary_stats: dict[str, Any]
    ) -> str:
        """
        Generate business insights from data.
        
        Args:
            schema: DataFrame schema
            sample_data: Sample rows from the data
            summary_stats: Summary statistics
            
        Returns:
            Business insights as natural language
        """
        prompt = self._build_insights_prompt(schema, sample_data, summary_stats)
        return await self.generate_text(prompt)
    
    def _build_summary_prompt(
        self, 
        data_summary: dict[str, Any],
        context: str | None
    ) -> str:
        """Build prompt for data summarization."""
        prompt = f"""You are a data analyst expert. Analyze the following data statistics and provide a clear, natural language explanation.

DATA STATISTICS:
{self._format_dict(data_summary)}

{f"ADDITIONAL CONTEXT: {context}" if context else ""}

Please provide:
1. A brief overview of the dataset
2. Key findings from the statistics
3. Notable patterns or anomalies in the data
4. Data quality observations (null values, outliers, etc.)

Keep the explanation concise and professional."""
        return prompt
    
    def _build_query_prompt(
        self,
        schema: dict[str, Any],
        user_query: str,
        sample_data: dict[str, Any] | None
    ) -> str:
        """Build prompt for pandas query generation."""
        prompt = f"""You are a pandas expert. Generate a SAFE pandas query based on the user's request.

DATAFRAME SCHEMA:
{self._format_dict(schema)}

{f"SAMPLE DATA: {self._format_dict(sample_data)}" if sample_data else ""}

USER REQUEST: {user_query}

RULES:
1. The DataFrame variable is named 'df'
2. Return ONLY the pandas expression, no explanation
3. Use ONLY these safe operations: 
   - Filtering: df[condition], df.query()
   - Selection: df['col'], df[['col1', 'col2']], df.loc[], df.iloc[]
   - Aggregation: df.groupby(), df.sum(), df.mean(), df.count(), df.max(), df.min()
   - Sorting: df.sort_values(), df.nlargest(), df.nsmallest()
   - String: df['col'].str methods
   - Basic math: +, -, *, /
4. DO NOT use: eval(), exec(), __import__, open(), os, sys, subprocess
5. Return a single expression that produces a DataFrame or Series result

PANDAS QUERY:"""
        return prompt
    
    def _build_insights_prompt(
        self,
        schema: dict[str, Any],
        sample_data: dict[str, Any],
        summary_stats: dict[str, Any]
    ) -> str:
        """Build prompt for business insights generation."""
        prompt = f"""You are a business analyst expert. Analyze the following data and provide actionable business insights.

DATASET SCHEMA:
{self._format_dict(schema)}

SAMPLE DATA:
{self._format_dict(sample_data)}

SUMMARY STATISTICS:
{self._format_dict(summary_stats)}

Please provide:
1. **Executive Summary**: A brief overview of what this data represents
2. **Key Insights**: 3-5 actionable business insights
3. **Trends & Patterns**: Notable trends or patterns in the data
4. **Recommendations**: Specific recommendations based on the analysis
5. **Data Quality Notes**: Any data quality issues that should be addressed

Format your response with clear headings and bullet points for readability."""
        return prompt
    
    def _format_dict(self, d: dict[str, Any], indent: int = 2) -> str:
        """Format a dictionary for inclusion in prompts."""
        import json
        return json.dumps(d, indent=indent, default=str)
    
    def _extract_code(self, response: str) -> str:
        """Extract code from a response that might contain markdown."""
        # Remove markdown code blocks if present
        response = response.strip()
        
        # Handle ```python ... ``` blocks
        if response.startswith("```python"):
            response = response[9:]
        elif response.startswith("```"):
            response = response[3:]
        
        if response.endswith("```"):
            response = response[:-3]
        
        return response.strip()
