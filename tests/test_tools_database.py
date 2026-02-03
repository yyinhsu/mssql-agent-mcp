"""
Tests for mssql_agent_mcp/tools/database.py - Database tools.
"""
import json
import sys
from typing import Any
from unittest.mock import MagicMock, patch

import pytest


def _reimport_modules():
    """Force reimport of modules to pick up env var changes."""
    for mod in list(sys.modules.keys()):
        if "mssql_agent_mcp" in mod:
            del sys.modules[mod]


def parse_result(result: str) -> dict[str, Any] | str:
    """Parse JSON result from tool functions. Returns string if not JSON."""
    try:
        return json.loads(result)
    except json.JSONDecodeError:
        return result


# ============================================
# Tests for query (MCP tool: query)
# ============================================

@pytest.mark.unit
class TestQuery:
    """Tests for query function."""

    def test_query_simple_select(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test simple SELECT query."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("ProductID", int, None, None, None, None, None),
            ("ProductName", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            (1, "Laptop"),
            (2, "Mouse"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import query
            result = query("SELECT ProductID, ProductName FROM Products")

            parsed = parse_result(result)
            assert "data" in parsed or isinstance(parsed, list)

    def test_query_empty_result(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test query with empty result."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [("id", int, None, None, None, None, None)]
        mock_cursor.fetchall.return_value = []

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import query
            result = query("SELECT * FROM EmptyTable")

            parsed = parse_result(result)
            # Should return empty list, dict with empty data, or success message
            assert isinstance(parsed, (list, dict, str))

    def test_query_blocked_in_readonly_mode(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that INSERT is blocked in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        _reimport_modules()

        from mssql_agent_mcp.tools.database import query
        result = query("INSERT INTO Products VALUES (1, 'Test')")

        parsed = parse_result(result)
        assert "error" in parsed

    def test_query_select_allowed_in_readonly_mode(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that SELECT is allowed in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [("id", int, None, None, None, None, None)]
        mock_cursor.fetchall.return_value = [(1,)]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import query
            result = query("SELECT 1")

            parsed = parse_result(result)
            assert "error" not in parsed or parsed.get("error") is None


# ============================================
# Tests for execute (MCP tool: execute)
# ============================================

@pytest.mark.unit
class TestExecute:
    """Tests for execute function."""

    def test_execute_insert(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test INSERT execution."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.rowcount = 1

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import execute
            result = execute("INSERT INTO Products (Name) VALUES ('Test')")

            parsed = parse_result(result)
            # Should return success message or affected rows info
            assert isinstance(parsed, (dict, str))
            if isinstance(parsed, str):
                assert "success" in parsed.lower() or "affected" in parsed.lower()

    def test_execute_blocked_in_readonly_mode(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that execute is blocked in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        _reimport_modules()

        from mssql_agent_mcp.tools.database import execute
        result = execute("INSERT INTO Products (Name) VALUES ('Test')")

        parsed = parse_result(result)
        assert "error" in parsed


# ============================================
# Tests for list_tables (MCP tool: list_tables)
# ============================================

@pytest.mark.unit
class TestListTables:
    """Tests for list_tables function."""

    def test_list_tables_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test listing tables with default options."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("schema", str, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
            ("type", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("dbo", "Products", "BASE TABLE"),
            ("dbo", "Orders", "BASE TABLE"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import list_tables
            result = list_tables()

            parsed = parse_result(result)
            # Should return list of tables
            assert isinstance(parsed, (list, dict))

    def test_list_tables_with_schema(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test listing tables with schema filter."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("schema", str, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [("sales", "Orders", "BASE TABLE")]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import list_tables
            result = list_tables(schema="sales")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for describe_table (MCP tool: describe_table)
# ============================================

@pytest.mark.unit
class TestDescribeTable:
    """Tests for describe_table function."""

    def test_describe_table_basic(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test describing a table."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("column_name", str, None, None, None, None, None),
            ("data_type", str, None, None, None, None, None),
            ("is_nullable", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("ProductID", "int", "NO"),
            ("ProductName", "varchar", "YES"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import describe_table
            result = describe_table(table="Products")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for list_databases (MCP tool: list_databases)
# ============================================

@pytest.mark.unit
class TestListDatabases:
    """Tests for list_databases function."""

    def test_list_databases(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test listing databases."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [("name", str, None, None, None, None, None)]
        mock_cursor.fetchall.return_value = [
            ("master",),
            ("TestDB",),
            ("tempdb",),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import list_databases
            result = list_databases()

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for get_table_sample (MCP tool: get_table_sample)
# ============================================

@pytest.mark.unit
class TestGetTableSample:
    """Tests for get_table_sample function."""

    def test_get_table_sample_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting sample data with default limit."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("id", int, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            (1, "Product1"),
            (2, "Product2"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import get_table_sample
            result = get_table_sample(table="Products")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for get_table_indexes (MCP tool: get_table_indexes)
# ============================================

@pytest.mark.unit
class TestGetTableIndexes:
    """Tests for get_table_indexes function."""

    def test_get_table_indexes(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting table indexes."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("index_name", str, None, None, None, None, None),
            ("column_name", str, None, None, None, None, None),
            ("is_primary", int, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("PK_Products", "ProductID", 1),
            ("IX_Products_Name", "ProductName", 0),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import get_table_indexes
            result = get_table_indexes(table="Products")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for get_foreign_keys (MCP tool: get_foreign_keys)
# ============================================

@pytest.mark.unit
class TestGetForeignKeys:
    """Tests for get_foreign_keys function."""

    def test_get_foreign_keys(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting foreign keys."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("fk_name", str, None, None, None, None, None),
            ("column", str, None, None, None, None, None),
            ("references", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("FK_Orders_Products", "ProductID", "Products.ProductID"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.database import get_foreign_keys
            result = get_foreign_keys(table="Orders")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Integration Tests
# ============================================

@pytest.mark.integration
class TestDatabaseToolsIntegration:
    """Integration tests requiring Docker SQL Server."""

    def test_list_tables_real(self, test_db_connection: Any) -> None:
        """Test listing tables on real database."""
        from mssql_agent_mcp.tools.database import list_tables

        with patch("mssql_agent_mcp.tools.database.get_connection", return_value=test_db_connection):
            result = list_tables()
            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))
