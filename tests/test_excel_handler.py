"""
Tests for Excel Handler
=======================
"""

import pytest
import pandas as pd
import tempfile
from pathlib import Path

from utils.excel_handler import (
    ExcelHandler,
    FileNotFoundError,
    InvalidFileTypeError,
    FileTooLargeError,
)


@pytest.fixture
def excel_handler():
    """Create ExcelHandler instance."""
    return ExcelHandler(max_file_size_mb=10)


@pytest.fixture
def sample_dataframe():
    """Create sample DataFrame."""
    return pd.DataFrame({
        "name": ["Alice", "Bob", "Charlie"],
        "age": [25, 30, 35],
        "salary": [50000.0, 60000.0, 70000.0]
    })


@pytest.fixture
def temp_excel_file(sample_dataframe):
    """Create temporary Excel file."""
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        sample_dataframe.to_excel(f.name, index=False, engine="openpyxl")
        yield f.name
    # Cleanup
    Path(f.name).unlink(missing_ok=True)


class TestExcelHandler:
    """Tests for ExcelHandler class."""
    
    def test_validate_file_not_found(self, excel_handler):
        """Test validation of non-existent file."""
        with pytest.raises(FileNotFoundError):
            excel_handler.validate_file_path("/nonexistent/file.xlsx")
    
    def test_validate_invalid_extension(self, excel_handler, tmp_path):
        """Test validation of invalid file type."""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("a,b,c\n1,2,3")
        
        with pytest.raises(InvalidFileTypeError):
            excel_handler.validate_file_path(str(csv_file))
    
    def test_read_excel_success(self, excel_handler, temp_excel_file):
        """Test successful Excel file reading."""
        df = excel_handler.read_excel(temp_excel_file)
        
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 3
        assert list(df.columns) == ["name", "age", "salary"]
    
    def test_to_json(self, excel_handler, sample_dataframe):
        """Test DataFrame to JSON conversion."""
        json_str = excel_handler.to_json(sample_dataframe)
        
        assert isinstance(json_str, str)
        assert "Alice" in json_str
        assert "Bob" in json_str
    
    def test_to_dict(self, excel_handler, sample_dataframe):
        """Test DataFrame to dict conversion."""
        result = excel_handler.to_dict(sample_dataframe)
        
        assert isinstance(result, list)
        assert len(result) == 3
        assert result[0]["name"] == "Alice"
    
    def test_get_summary_stats(self, excel_handler, sample_dataframe):
        """Test summary statistics generation."""
        stats = excel_handler.get_summary_stats(sample_dataframe)
        
        assert "shape" in stats
        assert stats["shape"]["rows"] == 3
        assert stats["shape"]["columns"] == 3
        assert "columns" in stats
        assert "age" in stats["columns"]
        assert "mean" in stats["columns"]["age"]
    
    def test_get_schema(self, excel_handler, sample_dataframe):
        """Test schema extraction."""
        schema = excel_handler.get_schema(sample_dataframe)
        
        assert "columns" in schema
        assert len(schema["columns"]) == 3
        assert schema["row_count"] == 3
    
    def test_get_sample_rows(self, excel_handler, sample_dataframe):
        """Test sample rows extraction."""
        sample = excel_handler.get_sample_rows(sample_dataframe, n=2)
        
        assert "head" in sample
        assert "tail" in sample
        assert len(sample["head"]) == 2
