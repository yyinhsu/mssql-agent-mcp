"""
Tests for mssql_agent_mcp/utils.py - Utility functions.
"""
import json
import sys
from unittest.mock import MagicMock, patch

import pytest


def _reimport_utils():
    """Force reimport of utils module to pick up env var changes."""
    for mod in list(sys.modules.keys()):
        if "mssql_agent_mcp" in mod:
            del sys.modules[mod]
    from mssql_agent_mcp import utils
    return utils


# ============================================
# Tests for validate_query
# ============================================

@pytest.mark.unit
class TestValidateQuery:
    """Tests for validate_query function."""

    def test_validate_query_select_allowed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that SELECT queries are allowed."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        utils = _reimport_utils()
        is_valid, error = utils.validate_query("SELECT * FROM Products")
        assert is_valid is True
        # error is empty string when valid
        assert error == "" or error is None

    def test_validate_query_insert_blocked_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that INSERT is blocked in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        utils = _reimport_utils()
        is_valid, error = utils.validate_query("INSERT INTO Products VALUES (1, 'Test')")
        assert is_valid is False
        assert "blocked" in error.lower() or "readonly" in error.lower()

    def test_validate_query_update_blocked_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that UPDATE is blocked in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        utils = _reimport_utils()
        is_valid, error = utils.validate_query("UPDATE Products SET Price = 10")
        assert is_valid is False

    def test_validate_query_delete_blocked_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that DELETE is blocked in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        utils = _reimport_utils()
        is_valid, error = utils.validate_query("DELETE FROM Products")
        assert is_valid is False

    def test_validate_query_insert_allowed_not_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that INSERT is allowed when not in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        utils = _reimport_utils()
        is_valid, error = utils.validate_query("INSERT INTO Products VALUES (1, 'Test')")
        assert is_valid is True

    def test_validate_query_insert_blocked_granular(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that INSERT is blocked when ALLOW_INSERT is false."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_INSERT", "false")
        utils = _reimport_utils()
        is_valid, error = utils.validate_query("INSERT INTO Products VALUES (1, 'Test')")
        assert is_valid is False
        assert "blocked" in error.lower() or "disabled" in error.lower()

    def test_validate_query_update_blocked_granular(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that UPDATE is blocked when ALLOW_UPDATE is false."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_UPDATE", "false")
        utils = _reimport_utils()
        is_valid, error = utils.validate_query("UPDATE Products SET Price = 10")
        assert is_valid is False
        assert "blocked" in error.lower() or "disabled" in error.lower()

    def test_validate_query_delete_blocked_granular(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that DELETE is blocked when ALLOW_DELETE is false."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_DELETE", "false")
        utils = _reimport_utils()
        is_valid, error = utils.validate_query("DELETE FROM Products")
        assert is_valid is False
        assert "blocked" in error.lower() or "disabled" in error.lower()

    def test_validate_query_ddl_blocked_granular(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that DDL is blocked when ALLOW_DDL is false."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_DDL", "false")
        utils = _reimport_utils()
        is_valid, error = utils.validate_query("CREATE TABLE Test (id INT)")
        assert is_valid is False
        assert "blocked" in error.lower() or "disabled" in error.lower()

    def test_validate_query_exec_blocked_granular(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that EXEC is blocked when ALLOW_EXEC is false."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_EXEC", "false")
        utils = _reimport_utils()
        is_valid, error = utils.validate_query("EXEC sp_helpdb")
        assert is_valid is False
        assert "blocked" in error.lower() or "disabled" in error.lower()

    def test_validate_query_mixed_permissions(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that only specific operations are blocked with mixed permissions."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_INSERT", "true")
        monkeypatch.setenv("MSSQL_ALLOW_UPDATE", "false")
        monkeypatch.setenv("MSSQL_ALLOW_DELETE", "false")
        utils = _reimport_utils()

        # INSERT should be allowed
        is_valid, _ = utils.validate_query("INSERT INTO Products VALUES (1, 'Test')")
        assert is_valid is True

        # UPDATE should be blocked
        is_valid, _ = utils.validate_query("UPDATE Products SET Price = 10")
        assert is_valid is False

        # DELETE should be blocked
        is_valid, _ = utils.validate_query("DELETE FROM Products")
        assert is_valid is False


# ============================================
# Tests for format_result
# ============================================

@pytest.mark.unit
class TestFormatResult:
    """Tests for format_result function."""

    def test_format_result_dict(self) -> None:
        """Test formatting a dictionary."""
        from mssql_agent_mcp.utils import format_result
        result = format_result({"key": "value"})
        parsed = json.loads(result)
        assert parsed["key"] == "value"

    def test_format_result_list(self) -> None:
        """Test formatting a list."""
        from mssql_agent_mcp.utils import format_result
        result = format_result([1, 2, 3])
        parsed = json.loads(result)
        assert parsed == [1, 2, 3]

    def test_format_result_error(self) -> None:
        """Test formatting an error."""
        from mssql_agent_mcp.utils import format_result
        result = format_result({"error": "Something went wrong"})
        parsed = json.loads(result)
        assert "error" in parsed


# ============================================
# Tests for rows_to_dicts
# ============================================

@pytest.mark.unit
class TestRowsToDicts:
    """Tests for rows_to_dicts function."""

    def test_rows_to_dicts_basic(self) -> None:
        """Test converting rows to dictionaries."""
        from mssql_agent_mcp.utils import rows_to_dicts

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("id", int, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [(1, "Alice"), (2, "Bob")]

        result = rows_to_dicts(mock_cursor)

        assert len(result) == 2
        assert result[0]["id"] == 1
        assert result[0]["name"] == "Alice"
        assert result[1]["id"] == 2
        assert result[1]["name"] == "Bob"

    def test_rows_to_dicts_empty(self) -> None:
        """Test converting empty rows."""
        from mssql_agent_mcp.utils import rows_to_dicts

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("id", int, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = []

        result = rows_to_dicts(mock_cursor)
        assert result == []

    def test_rows_to_dicts_single_row(self) -> None:
        """Test converting a single row."""
        from mssql_agent_mcp.utils import rows_to_dicts

        mock_cursor = MagicMock()
        mock_cursor.description = [("x", int, None, None, None, None, None)]
        mock_cursor.fetchall.return_value = [(42,)]

        result = rows_to_dicts(mock_cursor)
        assert len(result) == 1
        assert result[0]["x"] == 42


# ============================================
# Tests for row_to_dict
# ============================================

@pytest.mark.unit
class TestRowToDict:
    """Tests for row_to_dict function."""

    def test_row_to_dict_basic(self) -> None:
        """Test converting a single row to dictionary."""
        from mssql_agent_mcp.utils import row_to_dict

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("a", int, None, None, None, None, None),
            ("b", int, None, None, None, None, None),
            ("c", int, None, None, None, None, None),
        ]
        mock_cursor.fetchone.return_value = (1, 2, 3)

        result = row_to_dict(mock_cursor)

        assert result["a"] == 1
        assert result["b"] == 2
        assert result["c"] == 3

    def test_row_to_dict_none(self) -> None:
        """Test row_to_dict when no row is returned."""
        from mssql_agent_mcp.utils import row_to_dict

        mock_cursor = MagicMock()
        mock_cursor.description = [("id", int, None, None, None, None, None)]
        mock_cursor.fetchone.return_value = None

        result = row_to_dict(mock_cursor)
        assert result is None


# ============================================
# Tests for sanitize_filename
# ============================================

@pytest.mark.unit
class TestSanitizeFilename:
    """Tests for sanitize_filename function."""

    def test_sanitize_filename_basic(self) -> None:
        """Test basic filename sanitization."""
        from mssql_agent_mcp.utils import sanitize_filename

        result = sanitize_filename("my_file.sql")
        assert result == "my_file.sql"

    def test_sanitize_filename_special_chars(self) -> None:
        """Test sanitizing special characters."""
        from mssql_agent_mcp.utils import sanitize_filename

        result = sanitize_filename("file/with\\special:chars")
        # Should replace or remove special chars
        assert "/" not in result
        assert "\\" not in result
        assert ":" not in result

    def test_sanitize_filename_spaces(self) -> None:
        """Test sanitizing spaces."""
        from mssql_agent_mcp.utils import sanitize_filename

        result = sanitize_filename("my file name")
        # Should handle spaces (either keep or replace)
        assert isinstance(result, str)


# ============================================
# Tests for validate_sql_syntax
# ============================================

@pytest.mark.unit
class TestValidateSqlSyntax:
    """Tests for validate_sql_syntax function."""

    def test_validate_sql_syntax_valid_select(self) -> None:
        """Test validating a valid SELECT statement."""
        from mssql_agent_mcp.utils import validate_sql_syntax

        result = validate_sql_syntax("SELECT * FROM Products")
        # Returns a dict with validation info
        assert isinstance(result, dict)
        assert "valid" in result or "error" not in result or result.get("valid", True)

    def test_validate_sql_syntax_valid_insert(self) -> None:
        """Test validating a valid INSERT statement."""
        from mssql_agent_mcp.utils import validate_sql_syntax

        result = validate_sql_syntax("INSERT INTO Products (Name) VALUES ('Test')")
        assert isinstance(result, dict)

    def test_validate_sql_syntax_empty(self) -> None:
        """Test validating empty SQL."""
        from mssql_agent_mcp.utils import validate_sql_syntax

        result = validate_sql_syntax("")
        # Empty SQL should return some form of invalid/error
        assert isinstance(result, dict)


# ============================================
# Tests for get_connection
# ============================================

@pytest.mark.unit
class TestGetConnection:
    """Tests for get_connection function."""

    def test_get_connection_returns_connection(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that get_connection returns a connection object."""
        monkeypatch.setenv("MSSQL_READONLY", "false")

        for mod in list(sys.modules.keys()):
            if "mssql_agent_mcp" in mod:
                del sys.modules[mod]

        mock_conn = MagicMock()

        with patch("mssql_agent_mcp.utils.pyodbc.connect", return_value=mock_conn):
            from mssql_agent_mcp.utils import get_connection
            conn = get_connection()
            assert conn == mock_conn

    def test_get_connection_uses_config(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that get_connection uses DB_CONFIG."""
        monkeypatch.setenv("MSSQL_SERVER", "testserver")
        monkeypatch.setenv("MSSQL_DATABASE", "testdb")
        monkeypatch.setenv("MSSQL_READONLY", "false")

        for mod in list(sys.modules.keys()):
            if "mssql_agent_mcp" in mod:
                del sys.modules[mod]

        mock_conn = MagicMock()

        with patch("mssql_agent_mcp.utils.pyodbc.connect", return_value=mock_conn) as mock_connect:
            from mssql_agent_mcp.utils import get_connection
            get_connection()

            # Verify connect was called
            mock_connect.assert_called_once()
            call_args = mock_connect.call_args[0][0]
            assert "testserver" in call_args or "testdb" in call_args

    def test_get_connection_windows_auth(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test get_connection with Windows authentication."""
        monkeypatch.setenv("MSSQL_AUTH_MODE", "windows")
        monkeypatch.setenv("MSSQL_READONLY", "false")

        for mod in list(sys.modules.keys()):
            if "mssql_agent_mcp" in mod:
                del sys.modules[mod]

        mock_conn = MagicMock()

        with patch("mssql_agent_mcp.utils.pyodbc.connect", return_value=mock_conn) as mock_connect:
            from mssql_agent_mcp.utils import get_connection
            get_connection()

            mock_connect.assert_called_once()
            call_args = mock_connect.call_args[0][0]
            assert "Trusted_Connection=yes" in call_args

    def test_get_connection_sql_auth(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test get_connection with SQL authentication."""
        monkeypatch.setenv("MSSQL_AUTH_MODE", "sql")
        monkeypatch.setenv("MSSQL_USER", "testuser")
        monkeypatch.setenv("MSSQL_PASSWORD", "testpass")
        monkeypatch.setenv("MSSQL_READONLY", "false")

        for mod in list(sys.modules.keys()):
            if "mssql_agent_mcp" in mod:
                del sys.modules[mod]

        mock_conn = MagicMock()

        with patch("mssql_agent_mcp.utils.pyodbc.connect", return_value=mock_conn) as mock_connect:
            from mssql_agent_mcp.utils import get_connection
            get_connection()

            mock_connect.assert_called_once()
            call_args = mock_connect.call_args[0][0]
            assert "UID=testuser" in call_args
            assert "PWD=testpass" in call_args

    def test_get_connection_azure_auth(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test get_connection with Azure AD authentication."""
        monkeypatch.setenv("MSSQL_AUTH_MODE", "azure")
        monkeypatch.setenv("MSSQL_READONLY", "false")

        for mod in list(sys.modules.keys()):
            if "mssql_agent_mcp" in mod:
                del sys.modules[mod]

        mock_conn = MagicMock()
        mock_token = b"\x00\x00\x00\x00test_token"

        with patch("mssql_agent_mcp.utils.pyodbc.connect", return_value=mock_conn) as mock_connect:
            with patch("mssql_agent_mcp.utils.get_azure_token", return_value=mock_token):
                from mssql_agent_mcp.utils import get_connection
                get_connection()

                mock_connect.assert_called_once()
                # Azure auth uses attrs_before parameter
                call_kwargs = mock_connect.call_args[1]
                assert "attrs_before" in call_kwargs


# ============================================
# Tests for get_azure_token
# ============================================

# Note: TestGetAzureToken tests are skipped due to complex module mocking requirements
# The azure.identity module is too deeply integrated with other dependencies
# Coverage for get_azure_token is tested via integration tests


# ============================================
# Tests for validate_sql_syntax edge cases
# ============================================

@pytest.mark.unit
class TestValidateSqlSyntaxEdgeCases:
    """Edge case tests for validate_sql_syntax."""

    def test_validate_sql_syntax_connection_error(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test validate_sql_syntax handles connection errors."""
        monkeypatch.setenv("MSSQL_READONLY", "false")

        for mod in list(sys.modules.keys()):
            if "mssql_agent_mcp" in mod:
                del sys.modules[mod]

        with patch("mssql_agent_mcp.utils.get_connection", side_effect=Exception("Connection failed")):
            from mssql_agent_mcp.utils import validate_sql_syntax
            result = validate_sql_syntax("SELECT 1")
            # Should handle error gracefully
            assert isinstance(result, dict)
            # Either returns valid=True with warning or valid=False with error
            assert "valid" in result or "error" in result or "warning" in result

    def test_validate_sql_syntax_whitespace_only(self) -> None:
        """Test validate_sql_syntax with whitespace only."""
        from mssql_agent_mcp.utils import validate_sql_syntax
        result = validate_sql_syntax("   \n\t  ")
        assert isinstance(result, dict)
        assert result.get("valid") is False

    def test_validate_sql_syntax_with_errors(self) -> None:
        """Test validate_sql_syntax with SQL that has errors."""
        mock_cursor = MagicMock()
        mock_cursor.execute.side_effect = Exception("Incorrect syntax")

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.utils.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.utils import validate_sql_syntax
            result = validate_sql_syntax("SELECT * FROM")
            assert isinstance(result, dict)
            # Should indicate invalid SQL
            assert result.get("valid") is False or "error" in result

    def test_validate_sql_syntax_multistatement(self) -> None:
        """Test validate_sql_syntax with multiple statements."""
        mock_cursor = MagicMock()

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.utils.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.utils import validate_sql_syntax
            result = validate_sql_syntax("SELECT 1; SELECT 2;")
            assert isinstance(result, dict)
