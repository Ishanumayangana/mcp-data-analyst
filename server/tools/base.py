"""
Base Tool Class
===============
Abstract base class and registry for MCP tools.
"""

from abc import ABC, abstractmethod
from typing import Any, ClassVar

from loguru import logger

from server.models import Tool, ToolInputSchema, ToolCallResult, TextContent


class BaseTool(ABC):
    """
    Abstract base class for all MCP tools.
    
    Subclasses must implement:
    - name: Tool name
    - description: Tool description
    - input_schema: JSON Schema for inputs
    - execute(): Tool execution logic
    """
    
    name: ClassVar[str]
    description: ClassVar[str]
    input_schema: ClassVar[ToolInputSchema]
    
    @abstractmethod
    async def execute(self, arguments: dict[str, Any]) -> ToolCallResult:
        """
        Execute the tool with given arguments.
        
        Args:
            arguments: Tool arguments matching input_schema
            
        Returns:
            ToolCallResult with content or error
        """
        pass
    
    @classmethod
    def get_tool_definition(cls) -> Tool:
        """
        Get the MCP Tool definition.
        
        Returns:
            Tool model instance
        """
        return Tool(
            name=cls.name,
            description=cls.description,
            inputSchema=cls.input_schema
        )
    
    def success_result(self, text: str) -> ToolCallResult:
        """
        Create a successful result.
        
        Args:
            text: Result text
            
        Returns:
            ToolCallResult with text content
        """
        return ToolCallResult(
            content=[TextContent(text=text)],
            isError=False
        )
    
    def error_result(self, error: str) -> ToolCallResult:
        """
        Create an error result.
        
        Args:
            error: Error message
            
        Returns:
            ToolCallResult with error
        """
        return ToolCallResult(
            content=[TextContent(text=f"Error: {error}")],
            isError=True
        )


class ToolRegistry:
    """
    Registry for managing MCP tools.
    
    Provides tool registration, lookup, and listing functionality.
    """
    
    _tools: dict[str, BaseTool] = {}
    
    @classmethod
    def register(cls, tool_class: type[BaseTool]) -> type[BaseTool]:
        """
        Register a tool class.
        
        Can be used as a decorator:
        @ToolRegistry.register
        class MyTool(BaseTool):
            ...
        
        Args:
            tool_class: Tool class to register
            
        Returns:
            The registered tool class
        """
        tool_instance = tool_class()
        cls._tools[tool_class.name] = tool_instance
        logger.debug(f"Registered tool: {tool_class.name}")
        return tool_class
    
    @classmethod
    def get_tool(cls, name: str) -> BaseTool | None:
        """
        Get a tool by name.
        
        Args:
            name: Tool name
            
        Returns:
            Tool instance or None if not found
        """
        return cls._tools.get(name)
    
    @classmethod
    def list_tools(cls) -> list[Tool]:
        """
        Get list of all registered tool definitions.
        
        Returns:
            List of Tool definitions
        """
        return [tool.get_tool_definition() for tool in cls._tools.values()]
    
    @classmethod
    def get_all_tools(cls) -> dict[str, BaseTool]:
        """
        Get all registered tools.
        
        Returns:
            Dictionary of tool name to tool instance
        """
        return cls._tools.copy()
    
    @classmethod
    def clear(cls) -> None:
        """Clear all registered tools."""
        cls._tools.clear()
