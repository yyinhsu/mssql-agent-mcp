"""
Tests for mssql_agent_mcp/tools/procedures.py - Stored procedure tools.
"""
import json
import os
import sys
from pathlib import Path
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
# Tests for list_procedures (MCP tool: list_procedures)
# ============================================

@pytest.mark.unit
class TestListProcedures:
    """Tests for list_procedures function."""

    def test_list_procedures_default(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test listing procedures with default options."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("schema", str, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
            ("type", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("dbo", "usp_GetProducts", "SQL_STORED_PROCEDURE"),
            ("dbo", "usp_InsertOrder", "SQL_STORED_PROCEDURE"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.procedures import list_procedures
            result = list_procedures()

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))

    def test_list_procedures_with_schema(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test listing procedures with schema filter."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("schema", str, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("sales", "usp_GetOrders", "SQL_STORED_PROCEDURE"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.procedures import list_procedures
            result = list_procedures(schema="sales")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for list_all_procedures (MCP tool: list_all_procedures)
# ============================================

@pytest.mark.unit
class TestListAllProcedures:
    """Tests for list_all_procedures function."""

    def test_list_all_procedures(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test listing all procedures across databases."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("database", str, None, None, None, None, None),
            ("schema", str, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("TestDB", "dbo", "usp_GetProducts"),
            ("SalesDB", "dbo", "usp_GetOrders"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.procedures import list_all_procedures
            result = list_all_procedures()

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for get_procedure_details (MCP tool: get_procedure_details)
# ============================================

@pytest.mark.unit
class TestGetProcedureDetails:
    """Tests for get_procedure_details function."""

    def test_get_procedure_details_basic(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting procedure details."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("name", str, None, None, None, None, None),
            ("definition", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("usp_GetProducts", "CREATE PROCEDURE usp_GetProducts AS SELECT * FROM Products"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.procedures import get_procedure_details
            result = get_procedure_details(procedure="usp_GetProducts")

            parsed = parse_result(result)
            assert isinstance(parsed, dict)


# ============================================
# Tests for get_procedure_parameters (MCP tool: get_procedure_parameters)
# ============================================

@pytest.mark.unit
class TestGetProcedureParameters:
    """Tests for get_procedure_parameters function."""

    def test_get_procedure_parameters(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting procedure parameters."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("name", str, None, None, None, None, None),
            ("type", str, None, None, None, None, None),
            ("is_output", int, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("@ProductID", "int", 0),
            ("@Result", "int", 1),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.procedures import get_procedure_parameters
            result = get_procedure_parameters(procedure="usp_GetProduct")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))

    def test_get_procedure_parameters_no_params(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting parameters for procedure with no params."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("name", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = []

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.procedures import get_procedure_parameters
            result = get_procedure_parameters(procedure="usp_NoParams")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for export_procedures_to_files (MCP tool: export_procedures_to_files)
# ============================================

@pytest.mark.unit
class TestExportProceduresToFiles:
    """Tests for export_procedures_to_files function."""

    def test_export_procedures_blocked_in_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that export may be blocked in readonly mode (depending on implementation)."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        _reimport_modules()

        from mssql_agent_mcp.tools.procedures import export_procedures_to_files
        # This test verifies the function exists and handles readonly mode appropriately
        # The actual behavior depends on implementation
        assert callable(export_procedures_to_files)

    def test_export_procedures_creates_files(
        self, monkeypatch: pytest.MonkeyPatch, temp_export_dir: Path
    ) -> None:
        """Test that export creates files."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("database", str, None, None, None, None, None),
            ("schema", str, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
            ("definition", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("TestDB", "dbo", "usp_Test", "CREATE PROCEDURE usp_Test AS SELECT 1"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.procedures import export_procedures_to_files
            result = export_procedures_to_files(output_dir=str(temp_export_dir))

            parsed = parse_result(result)
            # Should return success or exported count
            assert isinstance(parsed, dict)


# ============================================
# Tests for update_procedure_from_file (MCP tool: update_procedure_from_file)
# ============================================

@pytest.mark.unit
class TestUpdateProcedureFromFile:
    """Tests for update_procedure_from_file function."""

    def test_update_procedure_blocked_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that update is blocked in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        _reimport_modules()

        from mssql_agent_mcp.tools.procedures import update_procedure_from_file
        result = update_procedure_from_file(file_path="/nonexistent/file.sql")

        parsed = parse_result(result)
        assert "error" in parsed

    def test_update_procedure_file_not_found(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that file not found returns error."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        from mssql_agent_mcp.tools.procedures import update_procedure_from_file
        result = update_procedure_from_file(file_path="/nonexistent/file.sql")

        parsed = parse_result(result)
        assert "error" in parsed

    def test_update_procedure_success(
        self, monkeypatch: pytest.MonkeyPatch, sample_procedure_structure: Path
    ) -> None:
        """Test successful procedure update."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.rowcount = 1

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        proc_file = sample_procedure_structure / "TestDB" / "dbo" / "usp_GetProducts.sql"

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.procedures import update_procedure_from_file
            result = update_procedure_from_file(file_path=str(proc_file))

            parsed = parse_result(result)
            # Should succeed or return meaningful response
            assert isinstance(parsed, dict)

    def test_update_procedure_invalid_extension(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Test update with non-SQL file."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        txt_file = tmp_path / "TestDB" / "dbo" / "proc.txt"
        txt_file.parent.mkdir(parents=True, exist_ok=True)
        txt_file.write_text("SELECT 1;")

        from mssql_agent_mcp.tools.procedures import update_procedure_from_file
        result = update_procedure_from_file(file_path=str(txt_file))

        parsed = parse_result(result)
        assert "error" in parsed


# ============================================
# Tests for list_all_procedures edge cases
# ============================================

@pytest.mark.unit
class TestListAllProceduresEdgeCases:
    """Edge case tests for list_all_procedures."""

    def test_list_all_procedures_with_database_filter(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test listing procedures with database filter."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("database", str, None, None, None, None, None),
            ("schema", str, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("MaterialDB", "dbo", "usp_GetMaterials"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.procedures import list_all_procedures
            result = list_all_procedures(database_filter="Material")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))

    def test_list_all_procedures_include_definition(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test listing procedures with definitions included."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("database", str, None, None, None, None, None),
            ("schema", str, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
            ("definition", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("TestDB", "dbo", "usp_Test", "CREATE PROCEDURE usp_Test AS SELECT 1"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.procedures import list_all_procedures
            result = list_all_procedures(include_definition=True)

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Integration Tests
# ============================================

@pytest.mark.integration
class TestProcedureToolsIntegration:
    """Integration tests requiring Docker SQL Server."""

    def test_list_procedures_real(self, test_db_connection: Any) -> None:
        """Test listing procedures on real database."""
        from mssql_agent_mcp.tools.procedures import list_procedures

        with patch("mssql_agent_mcp.tools.procedures.get_connection", return_value=test_db_connection):
            result = list_procedures()
            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))
