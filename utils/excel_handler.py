"""
Excel Handler Utility
=====================
Handles Excel file reading, validation, and data extraction using pandas.
"""

import os
from pathlib import Path
from typing import Any

import pandas as pd
from loguru import logger


class ExcelHandlerError(Exception):
    """Base exception for Excel handler errors."""
    pass


class FileNotFoundError(ExcelHandlerError):
    """Raised when the specified file does not exist."""
    pass


class InvalidFileTypeError(ExcelHandlerError):
    """Raised when the file type is not supported."""
    pass


class FileTooLargeError(ExcelHandlerError):
    """Raised when the file exceeds size limits."""
    pass


class ExcelReadError(ExcelHandlerError):
    """Raised when there's an error reading the Excel file."""
    pass


class ExcelHandler:
    """
    Handles Excel file operations with validation and error handling.
    
    Attributes:
        allowed_extensions: Set of allowed file extensions
        max_file_size_mb: Maximum file size in megabytes
    """
    
    ALLOWED_EXTENSIONS = {'.xlsx', '.xls'}
    DEFAULT_MAX_FILE_SIZE_MB = 50
    
    def __init__(self, max_file_size_mb: int | None = None):
        """
        Initialize the Excel handler.
        
        Args:
            max_file_size_mb: Maximum allowed file size in MB
        """
        self.max_file_size_mb = max_file_size_mb or self.DEFAULT_MAX_FILE_SIZE_MB
        logger.debug(f"ExcelHandler initialized with max_file_size_mb={self.max_file_size_mb}")
    
    def validate_file_path(self, file_path: str) -> Path:
        """
        Validate the file path exists and is an allowed type.
        
        Args:
            file_path: Path to the Excel file
            
        Returns:
            Resolved Path object
            
        Raises:
            FileNotFoundError: If file doesn't exist
            InvalidFileTypeError: If file extension is not allowed
            FileTooLargeError: If file exceeds size limit
        """
        path = Path(file_path).resolve()
        
        # Check file exists
        if not path.exists():
            logger.error(f"File not found: {path}")
            raise FileNotFoundError(f"File not found: {path}")
        
        # Check file is a file (not directory)
        if not path.is_file():
            logger.error(f"Path is not a file: {path}")
            raise FileNotFoundError(f"Path is not a file: {path}")
        
        # Check extension
        if path.suffix.lower() not in self.ALLOWED_EXTENSIONS:
            logger.error(f"Invalid file type: {path.suffix}")
            raise InvalidFileTypeError(
                f"Invalid file type '{path.suffix}'. Allowed types: {self.ALLOWED_EXTENSIONS}"
            )
        
        # Check file size
        file_size_mb = path.stat().st_size / (1024 * 1024)
        if file_size_mb > self.max_file_size_mb:
            logger.error(f"File too large: {file_size_mb:.2f} MB > {self.max_file_size_mb} MB")
            raise FileTooLargeError(
                f"File too large ({file_size_mb:.2f} MB). Maximum allowed: {self.max_file_size_mb} MB"
            )
        
        logger.debug(f"File validated: {path} ({file_size_mb:.2f} MB)")
        return path
    
    def read_excel(
        self, 
        file_path: str, 
        sheet_name: str | int = 0,
        **kwargs
    ) -> pd.DataFrame:
        """
        Read an Excel file into a pandas DataFrame.
        
        Args:
            file_path: Path to the Excel file
            sheet_name: Sheet name or index to read
            **kwargs: Additional arguments passed to pd.read_excel
            
        Returns:
            DataFrame containing the Excel data
            
        Raises:
            ExcelReadError: If there's an error reading the file
        """
        path = self.validate_file_path(file_path)
        
        try:
            logger.info(f"Reading Excel file: {path}")
            df = pd.read_excel(
                path,
                sheet_name=sheet_name,
                engine='openpyxl',
                **kwargs
            )
            logger.info(f"Successfully read {len(df)} rows, {len(df.columns)} columns")
            return df
        except Exception as e:
            logger.error(f"Error reading Excel file: {e}")
            raise ExcelReadError(f"Failed to read Excel file: {e}") from e
    
    def to_json(
        self, 
        df: pd.DataFrame, 
        orient: str = 'records',
        date_format: str = 'iso'
    ) -> str:
        """
        Convert DataFrame to JSON string.
        
        Args:
            df: DataFrame to convert
            orient: JSON orientation (records, columns, index, etc.)
            date_format: Date format for datetime columns
            
        Returns:
            JSON string representation
        """
        return df.to_json(orient=orient, date_format=date_format, indent=2)
    
    def to_dict(
        self, 
        df: pd.DataFrame, 
        orient: str = 'records'
    ) -> list[dict[str, Any]] | dict[str, Any]:
        """
        Convert DataFrame to Python dictionary/list.
        
        Args:
            df: DataFrame to convert
            orient: Dictionary orientation
            
        Returns:
            Dictionary or list representation
        """
        return df.to_dict(orient=orient)
    
    def get_summary_stats(self, df: pd.DataFrame) -> dict[str, Any]:
        """
        Generate comprehensive summary statistics for a DataFrame.
        
        Args:
            df: DataFrame to analyze
            
        Returns:
            Dictionary containing summary statistics
        """
        logger.debug("Generating summary statistics")
        
        summary = {
            "shape": {
                "rows": len(df),
                "columns": len(df.columns)
            },
            "columns": {},
            "memory_usage_mb": df.memory_usage(deep=True).sum() / (1024 * 1024),
            "null_counts": df.isnull().sum().to_dict(),
            "null_percentage": (df.isnull().sum() / len(df) * 100).round(2).to_dict()
        }
        
        # Analyze each column
        for col in df.columns:
            col_info = {
                "dtype": str(df[col].dtype),
                "null_count": int(df[col].isnull().sum()),
                "unique_count": int(df[col].nunique())
            }
            
            # Numeric column statistics
            if pd.api.types.is_numeric_dtype(df[col]):
                col_info.update({
                    "min": float(df[col].min()) if not pd.isna(df[col].min()) else None,
                    "max": float(df[col].max()) if not pd.isna(df[col].max()) else None,
                    "mean": float(df[col].mean()) if not pd.isna(df[col].mean()) else None,
                    "median": float(df[col].median()) if not pd.isna(df[col].median()) else None,
                    "std": float(df[col].std()) if not pd.isna(df[col].std()) else None
                })
            
            # Categorical/object column statistics
            elif pd.api.types.is_object_dtype(df[col]) or pd.api.types.is_categorical_dtype(df[col]):
                value_counts = df[col].value_counts().head(5).to_dict()
                col_info["top_values"] = {str(k): int(v) for k, v in value_counts.items()}
            
            # DateTime column statistics
            elif pd.api.types.is_datetime64_any_dtype(df[col]):
                col_info.update({
                    "min_date": str(df[col].min()),
                    "max_date": str(df[col].max())
                })
            
            summary["columns"][col] = col_info
        
        logger.debug("Summary statistics generated")
        return summary
    
    def get_schema(self, df: pd.DataFrame) -> dict[str, Any]:
        """
        Get the schema (column names and types) of a DataFrame.
        
        Args:
            df: DataFrame to analyze
            
        Returns:
            Dictionary with schema information
        """
        schema = {
            "columns": [
                {
                    "name": col,
                    "dtype": str(df[col].dtype),
                    "nullable": bool(df[col].isnull().any())
                }
                for col in df.columns
            ],
            "index_dtype": str(df.index.dtype),
            "row_count": len(df)
        }
        return schema
    
    def get_sample_rows(
        self, 
        df: pd.DataFrame, 
        n: int = 5,
        include_head: bool = True,
        include_tail: bool = True
    ) -> dict[str, Any]:
        """
        Get sample rows from the DataFrame.
        
        Args:
            df: DataFrame to sample
            n: Number of rows to include
            include_head: Include first n rows
            include_tail: Include last n rows
            
        Returns:
            Dictionary with sample data
        """
        sample = {}
        
        if include_head:
            sample["head"] = df.head(n).to_dict(orient='records')
        
        if include_tail:
            sample["tail"] = df.tail(n).to_dict(orient='records')
        
        return sample
