"""
Tests for Safe Pandas Evaluator
===============================
"""

import pytest
import pandas as pd

from utils.safe_eval import (
    SafePandasEvaluator,
    UnsafeOperationError,
    QueryValidationError,
    QueryExecutionError,
)


@pytest.fixture
def evaluator():
    """Create SafePandasEvaluator instance."""
    return SafePandasEvaluator(strict_mode=True)


@pytest.fixture
def sample_df():
    """Create sample DataFrame for testing."""
    return pd.DataFrame({
        "name": ["Alice", "Bob", "Charlie", "Diana"],
        "age": [25, 30, 35, 28],
        "salary": [50000, 60000, 70000, 55000],
        "department": ["Sales", "Engineering", "Engineering", "Sales"]
    })


class TestSafePandasEvaluator:
    """Tests for SafePandasEvaluator class."""
    
    # =========================================================================
    # Valid Query Tests
    # =========================================================================
    
    def test_simple_filter(self, evaluator, sample_df):
        """Test simple filter query."""
        result = evaluator.execute("df[df['age'] > 28]", sample_df)
        assert len(result) == 2
    
    def test_column_selection(self, evaluator, sample_df):
        """Test column selection."""
        result = evaluator.execute("df['name']", sample_df)
        assert isinstance(result, pd.Series)
    
    def test_multiple_columns(self, evaluator, sample_df):
        """Test multiple column selection."""
        result = evaluator.execute("df[['name', 'age']]", sample_df)
        assert len(result.columns) == 2
    
    def test_groupby_aggregation(self, evaluator, sample_df):
        """Test groupby with aggregation."""
        result = evaluator.execute("df.groupby('department')['salary'].mean()", sample_df)
        assert isinstance(result, pd.Series)
    
    def test_sort_values(self, evaluator, sample_df):
        """Test sorting."""
        result = evaluator.execute("df.sort_values('salary', ascending=False)", sample_df)
        assert result.iloc[0]['salary'] == 70000
    
    def test_nlargest(self, evaluator, sample_df):
        """Test nlargest."""
        result = evaluator.execute("df.nlargest(2, 'salary')", sample_df)
        assert len(result) == 2
    
    def test_describe(self, evaluator, sample_df):
        """Test describe."""
        result = evaluator.execute("df.describe()", sample_df)
        assert isinstance(result, pd.DataFrame)
    
    def test_value_counts(self, evaluator, sample_df):
        """Test value counts."""
        result = evaluator.execute("df['department'].value_counts()", sample_df)
        assert isinstance(result, pd.Series)
    
    # =========================================================================
    # Blocked Query Tests
    # =========================================================================
    
    def test_block_eval(self, evaluator, sample_df):
        """Test that eval is blocked."""
        is_valid, error = evaluator.validate_query("eval('print(1)')")
        assert not is_valid
        assert "Blocked pattern" in error
    
    def test_block_exec(self, evaluator, sample_df):
        """Test that exec is blocked."""
        is_valid, error = evaluator.validate_query("exec('import os')")
        assert not is_valid
    
    def test_block_import(self, evaluator, sample_df):
        """Test that import is blocked."""
        is_valid, error = evaluator.validate_query("import os; df")
        assert not is_valid
    
    def test_block_open(self, evaluator, sample_df):
        """Test that open is blocked."""
        is_valid, error = evaluator.validate_query("open('/etc/passwd').read()")
        assert not is_valid
    
    def test_block_os(self, evaluator, sample_df):
        """Test that os module access is blocked."""
        is_valid, error = evaluator.validate_query("os.system('ls')")
        assert not is_valid
    
    def test_block_dunder(self, evaluator, sample_df):
        """Test that dunder methods are blocked."""
        is_valid, error = evaluator.validate_query("df.__class__.__bases__")
        assert not is_valid
    
    def test_block_subprocess(self, evaluator, sample_df):
        """Test that subprocess is blocked."""
        is_valid, error = evaluator.validate_query("subprocess.run(['ls'])")
        assert not is_valid
    
    def test_block_getattr(self, evaluator, sample_df):
        """Test that getattr is blocked."""
        is_valid, error = evaluator.validate_query("getattr(df, '__class__')")
        assert not is_valid
    
    # =========================================================================
    # Validation Tests
    # =========================================================================
    
    def test_validate_empty_query(self, evaluator):
        """Test validation of empty query."""
        is_valid, error = evaluator.validate_query("")
        assert not is_valid
        assert "empty" in error.lower()
    
    def test_validate_syntax_error(self, evaluator):
        """Test validation of syntax error."""
        is_valid, error = evaluator.validate_query("df[['name'")
        assert not is_valid
        assert "Syntax error" in error
    
    # =========================================================================
    # Execution Error Tests
    # =========================================================================
    
    def test_execution_invalid_column(self, evaluator, sample_df):
        """Test execution with invalid column name."""
        with pytest.raises(QueryExecutionError):
            evaluator.execute("df['nonexistent']", sample_df)
    
    def test_execution_validation_failure(self, evaluator, sample_df):
        """Test that invalid queries raise validation error."""
        with pytest.raises(QueryValidationError):
            evaluator.execute("eval('1+1')", sample_df)
