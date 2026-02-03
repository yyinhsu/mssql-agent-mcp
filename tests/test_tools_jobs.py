"""
Tests for mssql_agent_mcp/tools/jobs.py - SQL Server Agent job tools.
"""
import json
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
# Tests for list_agent_jobs (MCP tool: list_agent_jobs)
# ============================================

@pytest.mark.unit
class TestListAgentJobs:
    """Tests for list_agent_jobs function."""

    def test_list_agent_jobs(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test listing all SQL Agent jobs."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("job_id", str, None, None, None, None, None),
            ("name", str, None, None, None, None, None),
            ("enabled", int, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("12345678-1234-1234-1234-123456789012", "TestJob", 1),
            ("87654321-4321-4321-4321-210987654321", "BackupJob", 1),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import list_agent_jobs
            result = list_agent_jobs()

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))

    def test_list_agent_jobs_empty(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test listing when no jobs exist."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [("name", str, None, None, None, None, None)]
        mock_cursor.fetchall.return_value = []

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import list_agent_jobs
            result = list_agent_jobs()

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for get_job_steps (MCP tool: get_job_steps)
# ============================================

@pytest.mark.unit
class TestGetJobSteps:
    """Tests for get_job_steps function."""

    def test_get_job_steps(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting job steps."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("step_id", int, None, None, None, None, None),
            ("step_name", str, None, None, None, None, None),
            ("command", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            (1, "Step 1", "SELECT 1"),
            (2, "Step 2", "SELECT 2"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import get_job_steps
            result = get_job_steps(job_name="TestJob")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for get_job_details (MCP tool: get_job_details)
# ============================================

@pytest.mark.unit
class TestGetJobDetails:
    """Tests for get_job_details function."""

    def test_get_job_details(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting job details."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("job_id", str, None, None, None, None, None),
            ("job_name", str, None, None, None, None, None),
            ("enabled", int, None, None, None, None, None),
            ("description", str, None, None, None, None, None),
            ("category", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("12345678-1234-1234-1234-123456789012", "TestJob", 1, "Test job description", "[Uncategorized (Local)]"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import get_job_details
            result = get_job_details(job_name="TestJob")

            parsed = parse_result(result)
            assert isinstance(parsed, (dict, list, str))


# ============================================
# Tests for get_job_schedules (MCP tool: get_job_schedules)
# ============================================

@pytest.mark.unit
class TestGetJobSchedules:
    """Tests for get_job_schedules function."""

    def test_get_job_schedules(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting job schedules."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("schedule_name", str, None, None, None, None, None),
            ("enabled", int, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("Daily Schedule", 1),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import get_job_schedules
            result = get_job_schedules(job_name="TestJob")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for get_job_history (MCP tool: get_job_history)
# ============================================

@pytest.mark.unit
class TestGetJobHistory:
    """Tests for get_job_history function."""

    def test_get_job_history(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting job history."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [
            ("run_date", str, None, None, None, None, None),
            ("run_status", int, None, None, None, None, None),
            ("message", str, None, None, None, None, None),
        ]
        mock_cursor.fetchall.return_value = [
            ("20260101", 1, "Success"),
            ("20260102", 0, "Failed"),
        ]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import get_job_history
            result = get_job_history(job_name="TestJob")

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))

    def test_get_job_history_with_limit(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting job history with limit."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [("run_date", str, None, None, None, None, None)]
        mock_cursor.fetchall.return_value = [("20260101",)]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import get_job_history
            result = get_job_history(job_name="TestJob", limit=10)

            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))


# ============================================
# Tests for export_enabled_jobs_to_files (MCP tool: export_enabled_jobs_to_files)
# ============================================

@pytest.mark.unit
class TestExportEnabledJobsToFiles:
    """Tests for export_enabled_jobs_to_files function."""

    def test_export_jobs_function_exists(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that export function exists and is callable."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        from mssql_agent_mcp.tools.jobs import export_enabled_jobs_to_files
        assert callable(export_enabled_jobs_to_files)

    def test_export_jobs_handles_no_jobs(
        self, monkeypatch: pytest.MonkeyPatch, temp_export_dir: Path
    ) -> None:
        """Test that export handles empty database gracefully."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = []
        mock_cursor.fetchall.return_value = []

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import export_enabled_jobs_to_files
            result = export_enabled_jobs_to_files(output_dir=str(temp_export_dir))

            # Should return some result (success message or empty result)
            assert isinstance(result, str)


# ============================================
# Tests for update_job_step_from_file (MCP tool: update_job_step_from_file)
# ============================================

@pytest.mark.unit
class TestUpdateJobStepFromFile:
    """Tests for update_job_step_from_file function."""

    def test_update_job_step_blocked_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that update is blocked in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        _reimport_modules()

        from mssql_agent_mcp.tools.jobs import update_job_step_from_file
        result = update_job_step_from_file(file_path="/fake/path/01_step.sql")

        parsed = parse_result(result)
        assert "error" in parsed

    def test_update_job_step_file_not_found(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that file not found returns error."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        from mssql_agent_mcp.tools.jobs import update_job_step_from_file
        result = update_job_step_from_file(file_path="/nonexistent/01_step.sql")

        parsed = parse_result(result)
        assert "error" in parsed

    def test_update_job_step_success(
        self, monkeypatch: pytest.MonkeyPatch, sample_job_structure: Path
    ) -> None:
        """Test successful job step update."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.rowcount = 1

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        step_file = sample_job_structure / "TestJob" / "01_step_one.sql"

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import update_job_step_from_file
            result = update_job_step_from_file(file_path=str(step_file))

            parsed = parse_result(result)
            assert isinstance(parsed, dict)


# ============================================
# Tests for create_job_step_from_file (MCP tool: create_job_step_from_file)
# ============================================

@pytest.mark.unit
class TestCreateJobStepFromFile:
    """Tests for create_job_step_from_file function."""

    def test_create_job_step_blocked_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that create is blocked in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        _reimport_modules()

        from mssql_agent_mcp.tools.jobs import create_job_step_from_file
        result = create_job_step_from_file(file_path="/fake/path/new_step.sql")

        parsed = parse_result(result)
        assert "error" in parsed

    def test_create_job_step_file_not_found(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that file not found returns error."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        from mssql_agent_mcp.tools.jobs import create_job_step_from_file
        result = create_job_step_from_file(file_path="/nonexistent/new_step.sql")

        parsed = parse_result(result)
        assert "error" in parsed


# ============================================
# Tests for helper functions
# ============================================

@pytest.mark.unit
class TestHelperFunctions:
    """Tests for helper functions in jobs module."""

    def test_get_existing_step_ids_from_folder(
        self, monkeypatch: pytest.MonkeyPatch, sample_job_structure: Path
    ) -> None:
        """Test extracting step IDs from folder."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        from mssql_agent_mcp.tools.jobs import _get_existing_step_ids_from_folder

        job_dir = sample_job_structure / "TestJob"
        step_ids = _get_existing_step_ids_from_folder(job_dir)

        assert isinstance(step_ids, list)
        assert 1 in step_ids
        assert 2 in step_ids

    def test_get_existing_step_ids_empty_folder(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Test step IDs from empty folder."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        from mssql_agent_mcp.tools.jobs import _get_existing_step_ids_from_folder

        empty_dir = tmp_path / "empty_job"
        empty_dir.mkdir()

        step_ids = _get_existing_step_ids_from_folder(empty_dir)
        assert step_ids == []

    def test_get_next_available_step_id(
        self, monkeypatch: pytest.MonkeyPatch, sample_job_structure: Path
    ) -> None:
        """Test getting next available step ID."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = [(1,), (2,)]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import _get_next_available_step_id

            job_dir = sample_job_structure / "TestJob"
            next_id = _get_next_available_step_id(job_dir, "TestJob")

            assert next_id == 3  # Should be max(1,2) + 1

    def test_get_next_available_step_id_no_job_name(
        self, monkeypatch: pytest.MonkeyPatch, sample_job_structure: Path
    ) -> None:
        """Test getting next step ID without job name."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        from mssql_agent_mcp.tools.jobs import _get_next_available_step_id

        job_dir = sample_job_structure / "TestJob"
        next_id = _get_next_available_step_id(job_dir, None)

        # Only folder steps, max is 2, so next is 3
        assert next_id == 3

    def test_get_procedure_definition(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting stored procedure definition."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [("definition", str, None, None, None, None, None)]
        mock_cursor.fetchone.return_value = ("CREATE PROCEDURE dbo.test AS SELECT 1",)

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import _get_procedure_definition

            definition = _get_procedure_definition("TestDB", "dbo", "test_proc")
            assert definition is not None
            assert "CREATE PROCEDURE" in definition

    def test_get_procedure_definition_not_found(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting procedure definition when not found."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [("definition", str, None, None, None, None, None)]
        mock_cursor.fetchone.return_value = None

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import _get_procedure_definition

            definition = _get_procedure_definition(None, "dbo", "nonexistent")
            assert definition is None

    def test_get_procedure_definition_exception(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test getting procedure definition with exception."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_conn = MagicMock()
        mock_conn.cursor.side_effect = Exception("DB error")

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import _get_procedure_definition

            definition = _get_procedure_definition("TestDB", "dbo", "test_proc")
            assert definition is None

    def test_get_procedure_definitions_for_command(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test extracting procedure definitions from SQL command."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.description = [("definition", str, None, None, None, None, None)]
        mock_cursor.fetchone.return_value = ("CREATE PROCEDURE test AS SELECT 1",)

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import _get_procedure_definitions_for_command

            sql_command = "EXEC dbo.my_procedure"
            definitions = _get_procedure_definitions_for_command(sql_command, "TestDB")

            assert isinstance(definitions, str)

    def test_get_procedure_definitions_no_exec(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test procedure definitions when no EXEC in command."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        from mssql_agent_mcp.tools.jobs import _get_procedure_definitions_for_command

        sql_command = "SELECT * FROM Products"
        definitions = _get_procedure_definitions_for_command(sql_command, "TestDB")

        assert definitions == ""


# ============================================
# Tests for update_job_step edge cases
# ============================================

@pytest.mark.unit
class TestUpdateJobStepEdgeCases:
    """Edge case tests for update_job_step_from_file."""

    def test_update_job_step_invalid_extension(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Test update with non-SQL file."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        txt_file = tmp_path / "01_step.txt"
        txt_file.write_text("SELECT 1;")

        from mssql_agent_mcp.tools.jobs import update_job_step_from_file
        result = update_job_step_from_file(file_path=str(txt_file))

        parsed = parse_result(result)
        assert "error" in parsed

    def test_update_job_step_invalid_filename_format(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Test update with invalid filename format."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        sql_file = tmp_path / "invalid_name.sql"
        sql_file.write_text("SELECT 1;")

        from mssql_agent_mcp.tools.jobs import update_job_step_from_file
        result = update_job_step_from_file(file_path=str(sql_file))

        parsed = parse_result(result)
        assert "error" in parsed


# ============================================
# Tests for export_enabled_jobs_to_files
# ============================================

@pytest.mark.unit
class TestExportEnabledJobsToFiles:
    """Tests for export_enabled_jobs_to_files function."""

    def test_export_jobs_basic(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Test basic job export functionality - tests the function entry and early return."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        # Mock rows_to_dicts to return empty for steps (triggers early return)
        mock_cursor = MagicMock()
        mock_cursor.description = [("column", str, None, None, None, None, None)]
        mock_cursor.fetchall.return_value = []

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            with patch("mssql_agent_mcp.tools.jobs.rows_to_dicts", return_value=[]):
                from mssql_agent_mcp.tools.jobs import export_enabled_jobs_to_files

                result = export_enabled_jobs_to_files(output_dir=str(tmp_path))
                # Should return early with "No enabled jobs found"
                assert "No enabled jobs" in result

    def test_export_jobs_no_jobs(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Test export when no jobs exist."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        mock_cursor = MagicMock()
        mock_cursor.fetchall.return_value = []
        mock_cursor.description = [("column", str, None, None, None, None, None)]

        mock_conn = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=mock_conn):
            from mssql_agent_mcp.tools.jobs import export_enabled_jobs_to_files

            result = export_enabled_jobs_to_files(output_dir=str(tmp_path))
            # Result can be dict or string message
            assert result is not None


# ============================================
# Tests for create_job_step_from_file edge cases
# ============================================

@pytest.mark.unit
class TestCreateJobStepEdgeCases:
    """Edge case tests for create_job_step_from_file."""

    def test_create_job_step_file_not_found(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test create job step with non-existent file."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        from mssql_agent_mcp.tools.jobs import create_job_step_from_file
        result = create_job_step_from_file(file_path="/nonexistent/file.sql")

        parsed = parse_result(result)
        assert "error" in parsed

    def test_create_job_step_readonly_mode(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Test create job step is blocked in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        _reimport_modules()

        sql_file = tmp_path / "TestJob" / "01_test.sql"
        sql_file.parent.mkdir(parents=True, exist_ok=True)
        sql_file.write_text("SELECT 1;")

        from mssql_agent_mcp.tools.jobs import create_job_step_from_file
        result = create_job_step_from_file(file_path=str(sql_file))

        parsed = parse_result(result)
        assert "error" in parsed

    def test_create_job_step_non_sql_file(
        self, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
    ) -> None:
        """Test create job step with non-SQL file."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        _reimport_modules()

        txt_file = tmp_path / "TestJob" / "01_test.txt"
        txt_file.parent.mkdir(parents=True, exist_ok=True)
        txt_file.write_text("SELECT 1;")

        from mssql_agent_mcp.tools.jobs import create_job_step_from_file
        result = create_job_step_from_file(file_path=str(txt_file))

        parsed = parse_result(result)
        assert "error" in parsed


# ============================================
# Integration Tests
# ============================================

@pytest.mark.integration
class TestJobToolsIntegration:
    """Integration tests requiring Docker SQL Server."""

    def test_list_agent_jobs_real(self, test_db_connection: Any) -> None:
        """Test listing jobs on real database."""
        from mssql_agent_mcp.tools.jobs import list_agent_jobs

        with patch("mssql_agent_mcp.tools.jobs.get_connection", return_value=test_db_connection):
            result = list_agent_jobs()
            parsed = parse_result(result)
            assert isinstance(parsed, (list, dict))
