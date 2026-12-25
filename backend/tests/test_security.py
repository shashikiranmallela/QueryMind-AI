import pytest
from app.security import validate_sql, UnsafeQuery

def test_select_is_allowed_and_limited():
    assert "LIMIT 100" in validate_sql("SELECT name FROM customers", "sqlite", 100).upper()

def test_delete_is_blocked():
    with pytest.raises(UnsafeQuery):
        validate_sql("DELETE FROM customers", "sqlite")

def test_multiple_statements_are_blocked():
    with pytest.raises(UnsafeQuery):
        validate_sql("SELECT 1; DROP TABLE customers", "sqlite")
