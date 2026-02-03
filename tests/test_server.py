"""
Tests for mssql_agent_mcp/server.py - MCP server setup and tool registration.
"""
import subprocess
import sys
from pathlib import Path

import pytest


# ============================================
# Expected Tools List
# ============================================

EXPECTED_DATABASE_TOOLS = [
    "query",
    "execute",
    "list_tables",
    "describe_table",
    "list_databases",
    "get_table_sample",
    "get_table_indexes",
    "get_foreign_keys",
]

EXPECTED_PROCEDURE_TOOLS = [
    "list_procedures",
    "list_all_procedures",
    "get_procedure_details",
    "get_procedure_parameters",
    "export_procedures_to_files",
    "update_procedure_from_file",
]

EXPECTED_JOB_TOOLS = [
    "list_agent_jobs",
    "get_job_steps",
    "get_job_details",
    "get_job_schedules",
    "get_job_history",
    "export_enabled_jobs_to_files",
    "update_job_step_from_file",
    "create_job_step_from_file",
]


# ============================================
# Tests for Package Structure
# ============================================

@pytest.mark.unit
class TestPackageStructure:
    """Tests for package structure."""

    def test_mssql_agent_mcp_package_exists(self) -> None:
        """Test that mssql_agent_mcp package can be imported."""
        import mssql_agent_mcp
        assert mssql_agent_mcp is not None

    def test_config_module_exists(self) -> None:
        """Test that config module can be imported."""
        from mssql_agent_mcp import config
        assert config is not None

    def test_utils_module_exists(self) -> None:
        """Test that utils module can be imported."""
        from mssql_agent_mcp import utils
        assert utils is not None

    def test_tools_package_exists(self) -> None:
        """Test that tools package can be imported."""
        from mssql_agent_mcp import tools
        assert tools is not None

    def test_server_module_exists(self) -> None:
        """Test that server module can be imported."""
        from mssql_agent_mcp import server
        assert server is not None


# ============================================
# Tests for Tool Module Imports
# ============================================

@pytest.mark.unit
class TestToolModuleImports:
    """Tests that tool modules can be imported and have expected functions."""

    def test_imports_database_tools(self) -> None:
        """Test that database tools module has expected functions."""
        from mssql_agent_mcp.tools import database

        for func_name in EXPECTED_DATABASE_TOOLS:
            assert hasattr(database, func_name), f"Missing database function: {func_name}"
            assert callable(getattr(database, func_name)), f"{func_name} should be callable"

    def test_imports_procedure_tools(self) -> None:
        """Test that procedure tools module has expected functions."""
        from mssql_agent_mcp.tools import procedures

        for func_name in EXPECTED_PROCEDURE_TOOLS:
            assert hasattr(procedures, func_name), f"Missing procedure function: {func_name}"
            assert callable(getattr(procedures, func_name)), f"{func_name} should be callable"

    def test_imports_job_tools(self) -> None:
        """Test that job tools module has expected functions."""
        from mssql_agent_mcp.tools import jobs

        for func_name in EXPECTED_JOB_TOOLS:
            assert hasattr(jobs, func_name), f"Missing job function: {func_name}"
            assert callable(getattr(jobs, func_name)), f"{func_name} should be callable"


# ============================================
# Tests for FastMCP Import
# ============================================

@pytest.mark.unit
class TestFastMCPImport:
    """Tests for FastMCP availability."""

    def test_fastmcp_can_be_imported(self) -> None:
        """Test that FastMCP can be imported."""
        from fastmcp import FastMCP
        assert FastMCP is not None

    def test_fastmcp_can_create_instance(self) -> None:
        """Test that FastMCP instance can be created."""
        from fastmcp import FastMCP
        mcp = FastMCP("test-server")
        assert mcp is not None


# ============================================
# Tests for Server Module
# ============================================

@pytest.mark.unit
class TestServerModule:
    """Tests for server.py module."""

    def test_server_has_mcp_instance(self) -> None:
        """Test that server has an mcp instance."""
        from mssql_agent_mcp import server
        assert hasattr(server, "mcp")

    def test_server_has_main_function(self) -> None:
        """Test that server has a main function."""
        from mssql_agent_mcp import server
        assert hasattr(server, "main")
        assert callable(server.main)

    def test_mcp_instance_is_fastmcp(self) -> None:
        """Test that mcp instance is a FastMCP."""
        from mssql_agent_mcp.server import mcp
        from fastmcp import FastMCP
        assert isinstance(mcp, FastMCP)


# ============================================
# Tests for Package Exports
# ============================================

@pytest.mark.unit
class TestPackageExports:
    """Tests for package-level exports."""

    def test_package_exports_main(self) -> None:
        """Test that package exports main function."""
        from mssql_agent_mcp import main
        assert callable(main)

    def test_package_exports_mcp(self) -> None:
        """Test that package exports mcp instance."""
        from mssql_agent_mcp import mcp
        assert mcp is not None


# ============================================
# Tests for Syntax Validity
# ============================================

@pytest.mark.unit
class TestSyntaxValidity:
    """Tests for Python syntax validity of all modules."""

    def test_all_modules_have_valid_syntax(self) -> None:
        """Test that all modules can be imported without syntax errors."""
        # If we got here, all imports worked
        from mssql_agent_mcp import config, utils, server
        from mssql_agent_mcp.tools import database, procedures, jobs

        # All imports succeeded
        assert True


# ============================================
# Integration Tests
# ============================================

@pytest.mark.integration
class TestServerIntegration:
    """Integration tests that require the package to be properly installed."""

    def test_package_entry_point_exists(self) -> None:
        """Test that the package entry point works."""
        # This tests that the package is properly installed
        # and the entry point is registered
        from mssql_agent_mcp.server import main
        assert callable(main)
