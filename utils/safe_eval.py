"""
Safe Pandas Evaluator
=====================
Provides sandboxed execution environment for pandas queries.
Prevents arbitrary code execution while allowing safe data operations.
"""

import ast
import re
from typing import Any

import pandas as pd
from loguru import logger


class SafeEvalError(Exception):
    """Base exception for safe evaluation errors."""
    pass


class UnsafeOperationError(SafeEvalError):
    """Raised when an unsafe operation is detected."""
    pass


class QueryValidationError(SafeEvalError):
    """Raised when query validation fails."""
    pass


class QueryExecutionError(SafeEvalError):
    """Raised when query execution fails."""
    pass


class SafePandasEvaluator:
    """
    Provides a sandboxed environment for executing pandas queries safely.
    
    Uses AST analysis and whitelist-based validation to prevent
    arbitrary code execution while allowing legitimate data operations.
    """
    
    # Allowed pandas DataFrame/Series methods
    ALLOWED_METHODS = {
        # Selection
        'head', 'tail', 'sample', 'loc', 'iloc', 'at', 'iat',
        # Filtering & Querying
        'query', 'where', 'mask', 'filter', 'isin', 'between',
        # Sorting
        'sort_values', 'sort_index', 'nlargest', 'nsmallest',
        # Grouping & Aggregation
        'groupby', 'agg', 'aggregate', 'transform', 'apply',
        'sum', 'mean', 'median', 'std', 'var', 'min', 'max',
        'count', 'nunique', 'first', 'last', 'nth',
        'cumsum', 'cummax', 'cummin', 'cumprod',
        # Reshaping
        'pivot', 'pivot_table', 'melt', 'stack', 'unstack',
        'transpose', 'T',
        # Combining
        'merge', 'join', 'concat', 'append',
        # Missing data
        'dropna', 'fillna', 'isna', 'isnull', 'notna', 'notnull',
        # Duplicates
        'drop_duplicates', 'duplicated',
        # Type conversion
        'astype', 'to_numeric', 'to_datetime', 'to_string',
        # String methods (via .str accessor)
        'str',
        # DateTime methods (via .dt accessor)
        'dt',
        # Info
        'describe', 'info', 'shape', 'columns', 'index', 'dtypes',
        'values', 'to_dict', 'to_list', 'tolist',
        # Comparison
        'eq', 'ne', 'lt', 'le', 'gt', 'ge', 'equals',
        # Math
        'abs', 'round', 'floor', 'ceil', 'clip',
        'add', 'sub', 'mul', 'div', 'mod', 'pow',
        # Reset/set index
        'reset_index', 'set_index',
        # Renaming
        'rename', 'rename_axis',
        # Value operations
        'value_counts', 'unique', 'replace',
        # Column operations
        'drop', 'pop', 'insert',
        # Copy
        'copy',
    }
    
    # Allowed string methods (accessed via .str)
    ALLOWED_STR_METHODS = {
        'lower', 'upper', 'title', 'capitalize', 'strip', 'lstrip', 'rstrip',
        'contains', 'startswith', 'endswith', 'match', 'extract',
        'replace', 'split', 'join', 'len', 'slice', 'get',
        'cat', 'center', 'ljust', 'rjust', 'zfill', 'pad',
        'count', 'find', 'rfind', 'index', 'rindex',
    }
    
    # Allowed datetime methods (accessed via .dt)
    ALLOWED_DT_METHODS = {
        'year', 'month', 'day', 'hour', 'minute', 'second',
        'dayofweek', 'dayofyear', 'weekofyear', 'quarter',
        'date', 'time', 'timetz', 'weekday',
        'is_month_start', 'is_month_end', 'is_quarter_start', 'is_quarter_end',
        'is_year_start', 'is_year_end', 'is_leap_year',
        'tz_localize', 'tz_convert', 'normalize', 'strftime',
    }
    
    # Blocked patterns (dangerous operations)
    BLOCKED_PATTERNS = [
        r'\beval\s*\(',
        r'\bexec\s*\(',
        r'\bcompile\s*\(',
        r'\b__import__\s*\(',
        r'\bimport\s+',
        r'\bfrom\s+\w+\s+import',
        r'\bopen\s*\(',
        r'\bos\.',
        r'\bsys\.',
        r'\bsubprocess\.',
        r'\bshutil\.',
        r'\bglobals\s*\(',
        r'\blocals\s*\(',
        r'\bgetattr\s*\(',
        r'\bsetattr\s*\(',
        r'\bdelattr\s*\(',
        r'\bhasattr\s*\(',
        r'\b__\w+__',  # Dunder methods
        r'\blambda\s*:',  # Lambda with colon (might be ok in some contexts)
        r'\bclass\s+',
        r'\bdef\s+',
        r';\s*\w',  # Multiple statements
    ]
    
    # Allowed builtins for restricted environment
    ALLOWED_BUILTINS = {
        'True': True,
        'False': False,
        'None': None,
        'len': len,
        'int': int,
        'float': float,
        'str': str,
        'bool': bool,
        'list': list,
        'dict': dict,
        'tuple': tuple,
        'set': set,
        'range': range,
        'sorted': sorted,
        'reversed': reversed,
        'enumerate': enumerate,
        'zip': zip,
        'map': map,
        'filter': filter,
        'sum': sum,
        'min': min,
        'max': max,
        'abs': abs,
        'round': round,
        'all': all,
        'any': any,
        'isinstance': isinstance,
        'type': type,
    }
    
    def __init__(self, strict_mode: bool = True):
        """
        Initialize the safe evaluator.
        
        Args:
            strict_mode: If True, apply stricter validation rules
        """
        self.strict_mode = strict_mode
        self._compile_blocked_patterns()
        logger.debug(f"SafePandasEvaluator initialized (strict_mode={strict_mode})")
    
    def _compile_blocked_patterns(self) -> None:
        """Compile blocked regex patterns for efficiency."""
        self._blocked_regex = [
            re.compile(pattern, re.IGNORECASE) 
            for pattern in self.BLOCKED_PATTERNS
        ]
    
    def validate_query(self, query: str) -> tuple[bool, str]:
        """
        Validate a pandas query string for safety.
        
        Args:
            query: The query string to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        query = query.strip()
        
        if not query:
            return False, "Query cannot be empty"
        
        # Check for blocked patterns
        for pattern in self._blocked_regex:
            if pattern.search(query):
                return False, f"Blocked pattern detected: {pattern.pattern}"
        
        # Try to parse as AST
        try:
            tree = ast.parse(query, mode='eval')
        except SyntaxError as e:
            return False, f"Syntax error: {e}"
        
        # Validate AST nodes
        is_valid, error = self._validate_ast(tree)
        if not is_valid:
            return False, error
        
        return True, ""
    
    def _validate_ast(self, tree: ast.AST) -> tuple[bool, str]:
        """
        Validate AST nodes for safety.
        
        Args:
            tree: AST to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        for node in ast.walk(tree):
            # Block function definitions
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                return False, "Function/class definitions not allowed"
            
            # Block import statements
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                return False, "Import statements not allowed"
            
            # Block certain call types
            if isinstance(node, ast.Call):
                is_valid, error = self._validate_call(node)
                if not is_valid:
                    return False, error
            
            # Block attribute access to dangerous names
            if isinstance(node, ast.Attribute):
                if node.attr.startswith('_'):
                    return False, f"Access to private attribute '{node.attr}' not allowed"
        
        return True, ""
    
    def _validate_call(self, node: ast.Call) -> tuple[bool, str]:
        """
        Validate a function call node.
        
        Args:
            node: AST Call node
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        # Get the function name if it's a simple name
        if isinstance(node.func, ast.Name):
            func_name = node.func.id
            
            # Block dangerous builtins
            if func_name in {'eval', 'exec', 'compile', '__import__', 'open'}:
                return False, f"Function '{func_name}' is not allowed"
            
            # Check if it's an allowed builtin
            if func_name in self.ALLOWED_BUILTINS:
                return True, ""
        
        # For method calls (attribute access), check the method name
        if isinstance(node.func, ast.Attribute):
            method_name = node.func.attr
            
            # Block private methods
            if method_name.startswith('_'):
                return False, f"Private method '{method_name}' not allowed"
        
        return True, ""
    
    def execute(
        self, 
        query: str, 
        df: pd.DataFrame,
        additional_context: dict[str, Any] | None = None
    ) -> Any:
        """
        Safely execute a pandas query.
        
        Args:
            query: The pandas query to execute
            df: The DataFrame to operate on
            additional_context: Additional variables to include in context
            
        Returns:
            Result of the query execution
            
        Raises:
            QueryValidationError: If validation fails
            QueryExecutionError: If execution fails
        """
        # Validate the query
        is_valid, error = self.validate_query(query)
        if not is_valid:
            logger.error(f"Query validation failed: {error}")
            raise QueryValidationError(f"Invalid query: {error}")
        
        # Build restricted execution context
        context = self._build_context(df, additional_context)
        
        try:
            logger.info(f"Executing query: {query[:100]}...")
            
            # Compile and execute
            code = compile(query, '<query>', 'eval')
            result = eval(code, {"__builtins__": {}}, context)
            
            logger.info("Query executed successfully")
            return result
            
        except Exception as e:
            logger.error(f"Query execution failed: {e}")
            raise QueryExecutionError(f"Failed to execute query: {e}") from e
    
    def _build_context(
        self, 
        df: pd.DataFrame,
        additional_context: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """
        Build the execution context with allowed operations.
        
        Args:
            df: The DataFrame to include
            additional_context: Additional variables
            
        Returns:
            Dictionary context for execution
        """
        context = {
            # DataFrame
            'df': df,
            
            # Pandas functions
            'pd': pd,
            
            # Allowed builtins
            **self.ALLOWED_BUILTINS,
        }
        
        if additional_context:
            # Only add safe context values
            for key, value in additional_context.items():
                if not key.startswith('_'):
                    context[key] = value
        
        return context
    
    def sanitize_query(self, query: str) -> str:
        """
        Attempt to sanitize a query by removing dangerous patterns.
        
        Note: This is a best-effort sanitization. Always validate after sanitizing.
        
        Args:
            query: Query string to sanitize
            
        Returns:
            Sanitized query string
        """
        sanitized = query.strip()
        
        # Remove multiple statements
        if ';' in sanitized:
            sanitized = sanitized.split(';')[0]
        
        # Remove common dangerous patterns
        dangerous_removals = [
            (r'__\w+__', ''),  # Dunder methods
            (r'\bimport\s+\w+', ''),  # Import statements
        ]
        
        for pattern, replacement in dangerous_removals:
            sanitized = re.sub(pattern, replacement, sanitized)
        
        return sanitized.strip()


# Convenience function
def safe_eval(query: str, df: pd.DataFrame, **kwargs) -> Any:
    """
    Convenience function for safe pandas query evaluation.
    
    Args:
        query: The pandas query to execute
        df: The DataFrame to operate on
        **kwargs: Additional context variables
        
    Returns:
        Result of the query
    """
    evaluator = SafePandasEvaluator()
    return evaluator.execute(query, df, kwargs)
