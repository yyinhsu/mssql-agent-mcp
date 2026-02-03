"""
Tests for mssql_agent_mcp/config.py - Configuration module.
"""
import os
import sys

import pytest


def _reimport_config():
    """Force reimport of config module to pick up env var changes."""
    for mod in list(sys.modules.keys()):
        if "mssql_agent_mcp" in mod:
            del sys.modules[mod]
    from mssql_agent_mcp import config
    return config


# ============================================
# Tests for DB_CONFIG
# ============================================

@pytest.mark.unit
class TestDBConfig:
    """Tests for DB_CONFIG dictionary."""

    def test_db_config_default_server(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test default server is localhost."""
        monkeypatch.delenv("MSSQL_SERVER", raising=False)
        config = _reimport_config()
        assert config.DB_CONFIG["server"] == "localhost"

    def test_db_config_default_database(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test default database is master."""
        monkeypatch.delenv("MSSQL_DATABASE", raising=False)
        config = _reimport_config()
        assert config.DB_CONFIG["database"] == "master"

    def test_db_config_default_port(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test default port is 1433."""
        monkeypatch.delenv("MSSQL_PORT", raising=False)
        config = _reimport_config()
        assert config.DB_CONFIG["port"] == "1433"

    def test_db_config_reads_env_vars(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that DB_CONFIG reads environment variables."""
        monkeypatch.setenv("MSSQL_SERVER", "testserver")
        monkeypatch.setenv("MSSQL_DATABASE", "testdb")
        monkeypatch.setenv("MSSQL_PORT", "1434")
        config = _reimport_config()

        assert config.DB_CONFIG["server"] == "testserver"
        assert config.DB_CONFIG["database"] == "testdb"
        assert config.DB_CONFIG["port"] == "1434"


# ============================================
# Tests for READONLY_MODE
# ============================================

@pytest.mark.unit
class TestReadonlyMode:
    """Tests for READONLY_MODE configuration."""

    def test_readonly_mode_default_true(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that READONLY_MODE defaults to True."""
        monkeypatch.delenv("MSSQL_READONLY", raising=False)
        config = _reimport_config()
        assert config.READONLY_MODE is True

    def test_readonly_mode_true_string(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test READONLY_MODE with 'true' string."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        config = _reimport_config()
        assert config.READONLY_MODE is True

    def test_readonly_mode_false_string(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test READONLY_MODE with 'false' string."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        config = _reimport_config()
        assert config.READONLY_MODE is False

    def test_readonly_mode_one_string(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test READONLY_MODE with '1' string."""
        monkeypatch.setenv("MSSQL_READONLY", "1")
        config = _reimport_config()
        assert config.READONLY_MODE is True

    def test_readonly_mode_zero_string(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test READONLY_MODE with '0' string."""
        monkeypatch.setenv("MSSQL_READONLY", "0")
        config = _reimport_config()
        assert config.READONLY_MODE is False

    def test_readonly_mode_case_insensitive(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test READONLY_MODE is case insensitive."""
        monkeypatch.setenv("MSSQL_READONLY", "FALSE")
        config = _reimport_config()
        assert config.READONLY_MODE is False


# ============================================
# Tests for Granular Permission Settings
# ============================================

@pytest.mark.unit
class TestGranularPermissions:
    """Tests for granular permission configuration."""

    def test_allow_insert_default_true(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that ALLOW_INSERT defaults to True."""
        monkeypatch.delenv("MSSQL_ALLOW_INSERT", raising=False)
        config = _reimport_config()
        assert config.ALLOW_INSERT is True

    def test_allow_update_default_true(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that ALLOW_UPDATE defaults to True."""
        monkeypatch.delenv("MSSQL_ALLOW_UPDATE", raising=False)
        config = _reimport_config()
        assert config.ALLOW_UPDATE is True

    def test_allow_delete_default_true(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that ALLOW_DELETE defaults to True."""
        monkeypatch.delenv("MSSQL_ALLOW_DELETE", raising=False)
        config = _reimport_config()
        assert config.ALLOW_DELETE is True

    def test_allow_ddl_default_true(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that ALLOW_DDL defaults to True."""
        monkeypatch.delenv("MSSQL_ALLOW_DDL", raising=False)
        config = _reimport_config()
        assert config.ALLOW_DDL is True

    def test_allow_exec_default_true(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test that ALLOW_EXEC defaults to True."""
        monkeypatch.delenv("MSSQL_ALLOW_EXEC", raising=False)
        config = _reimport_config()
        assert config.ALLOW_EXEC is True

    def test_allow_insert_false(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test ALLOW_INSERT can be set to False."""
        monkeypatch.setenv("MSSQL_ALLOW_INSERT", "false")
        config = _reimport_config()
        assert config.ALLOW_INSERT is False

    def test_allow_update_false(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test ALLOW_UPDATE can be set to False."""
        monkeypatch.setenv("MSSQL_ALLOW_UPDATE", "false")
        config = _reimport_config()
        assert config.ALLOW_UPDATE is False


# ============================================
# Tests for Permission Functions
# ============================================

@pytest.mark.unit
class TestPermissionFunctions:
    """Tests for permission check functions."""

    def test_is_readonly_true(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_readonly returns True when READONLY_MODE is True."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        config = _reimport_config()
        assert config.is_readonly() is True

    def test_is_readonly_false(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_readonly returns False when READONLY_MODE is False."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        config = _reimport_config()
        assert config.is_readonly() is False

    def test_is_insert_allowed_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_insert_allowed returns False in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        monkeypatch.setenv("MSSQL_ALLOW_INSERT", "true")
        config = _reimport_config()
        assert config.is_insert_allowed() is False

    def test_is_insert_allowed_not_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_insert_allowed returns True when not readonly and allowed."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_INSERT", "true")
        config = _reimport_config()
        assert config.is_insert_allowed() is True

    def test_is_insert_allowed_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_insert_allowed returns False when disabled."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_INSERT", "false")
        config = _reimport_config()
        assert config.is_insert_allowed() is False

    def test_is_update_allowed_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_update_allowed returns False when disabled."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_UPDATE", "false")
        config = _reimport_config()
        assert config.is_update_allowed() is False

    def test_is_delete_allowed_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_delete_allowed returns False when disabled."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_DELETE", "false")
        config = _reimport_config()
        assert config.is_delete_allowed() is False

    def test_is_ddl_allowed_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_ddl_allowed returns False when disabled."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_DDL", "false")
        config = _reimport_config()
        assert config.is_ddl_allowed() is False

    def test_is_exec_allowed_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test is_exec_allowed returns False when disabled."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_EXEC", "false")
        config = _reimport_config()
        assert config.is_exec_allowed() is False


# ============================================
# Tests for get_blocked_statements
# ============================================

@pytest.mark.unit
class TestGetBlockedStatements:
    """Tests for get_blocked_statements function."""

    def test_get_blocked_statements_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test get_blocked_statements returns all statements in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        config = _reimport_config()
        blocked = config.get_blocked_statements()
        assert "INSERT" in blocked
        assert "UPDATE" in blocked
        assert "DELETE" in blocked
        assert "CREATE" in blocked
        assert "EXEC" in blocked

    def test_get_blocked_statements_all_allowed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test get_blocked_statements returns empty set when all allowed."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_INSERT", "true")
        monkeypatch.setenv("MSSQL_ALLOW_UPDATE", "true")
        monkeypatch.setenv("MSSQL_ALLOW_DELETE", "true")
        monkeypatch.setenv("MSSQL_ALLOW_DDL", "true")
        monkeypatch.setenv("MSSQL_ALLOW_EXEC", "true")
        config = _reimport_config()
        blocked = config.get_blocked_statements()
        assert len(blocked) == 0

    def test_get_blocked_statements_insert_disabled(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test get_blocked_statements includes INSERT when disabled."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_INSERT", "false")
        monkeypatch.setenv("MSSQL_ALLOW_UPDATE", "true")
        monkeypatch.setenv("MSSQL_ALLOW_DELETE", "true")
        monkeypatch.setenv("MSSQL_ALLOW_DDL", "true")
        monkeypatch.setenv("MSSQL_ALLOW_EXEC", "true")
        config = _reimport_config()
        blocked = config.get_blocked_statements()
        assert "INSERT" in blocked
        assert "MERGE" in blocked
        assert "UPDATE" not in blocked

    def test_get_blocked_statements_mixed(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test get_blocked_statements with mixed permissions."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        monkeypatch.setenv("MSSQL_ALLOW_INSERT", "true")
        monkeypatch.setenv("MSSQL_ALLOW_UPDATE", "false")
        monkeypatch.setenv("MSSQL_ALLOW_DELETE", "false")
        monkeypatch.setenv("MSSQL_ALLOW_DDL", "true")
        monkeypatch.setenv("MSSQL_ALLOW_EXEC", "true")
        config = _reimport_config()
        blocked = config.get_blocked_statements()
        assert "INSERT" not in blocked
        assert "UPDATE" in blocked
        assert "DELETE" in blocked
        assert "TRUNCATE" in blocked
        assert "CREATE" not in blocked


# ============================================
# Tests for get_permission_summary
# ============================================

@pytest.mark.unit
class TestGetPermissionSummary:
    """Tests for get_permission_summary function."""

    def test_get_permission_summary_structure(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test get_permission_summary returns expected structure."""
        monkeypatch.setenv("MSSQL_READONLY", "false")
        config = _reimport_config()
        summary = config.get_permission_summary()
        assert "readonly_mode" in summary
        assert "allow_insert" in summary
        assert "allow_update" in summary
        assert "allow_delete" in summary
        assert "allow_ddl" in summary
        assert "allow_exec" in summary
        assert "blocked_statements" in summary

    def test_get_permission_summary_readonly(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """Test get_permission_summary in readonly mode."""
        monkeypatch.setenv("MSSQL_READONLY", "true")
        config = _reimport_config()
        summary = config.get_permission_summary()
        assert summary["readonly_mode"] is True
        assert summary["allow_insert"] is False
        assert len(summary["blocked_statements"]) > 0


# ============================================
# Tests for BLOCKED_STATEMENT_TYPES
# ============================================

@pytest.mark.unit
class TestBlockedStatements:
    """Tests for BLOCKED_STATEMENT_TYPES configuration."""

    def test_blocked_statements_contains_insert(self) -> None:
        """Test that INSERT is blocked."""
        from mssql_agent_mcp.config import BLOCKED_STATEMENT_TYPES
        assert "INSERT" in BLOCKED_STATEMENT_TYPES

    def test_blocked_statements_contains_update(self) -> None:
        """Test that UPDATE is blocked."""
        from mssql_agent_mcp.config import BLOCKED_STATEMENT_TYPES
        assert "UPDATE" in BLOCKED_STATEMENT_TYPES

    def test_blocked_statements_contains_delete(self) -> None:
        """Test that DELETE is blocked."""
        from mssql_agent_mcp.config import BLOCKED_STATEMENT_TYPES
        assert "DELETE" in BLOCKED_STATEMENT_TYPES

    def test_blocked_statements_contains_drop(self) -> None:
        """Test that DROP is blocked."""
        from mssql_agent_mcp.config import BLOCKED_STATEMENT_TYPES
        assert "DROP" in BLOCKED_STATEMENT_TYPES

    def test_blocked_statements_contains_truncate(self) -> None:
        """Test that TRUNCATE is blocked."""
        from mssql_agent_mcp.config import BLOCKED_STATEMENT_TYPES
        assert "TRUNCATE" in BLOCKED_STATEMENT_TYPES

    def test_blocked_statements_is_set(self) -> None:
        """Test that BLOCKED_STATEMENT_TYPES is a set."""
        from mssql_agent_mcp.config import BLOCKED_STATEMENT_TYPES
        assert isinstance(BLOCKED_STATEMENT_TYPES, set)


# ============================================
# Tests for Config Exports
# ============================================

@pytest.mark.unit
class TestConfigExports:
    """Tests for config module exports."""

    def test_config_exports_db_config(self) -> None:
        """Test that config exports DB_CONFIG."""
        from mssql_agent_mcp import config
        assert hasattr(config, "DB_CONFIG")
        assert isinstance(config.DB_CONFIG, dict)

    def test_config_exports_readonly_mode(self) -> None:
        """Test that config exports READONLY_MODE."""
        from mssql_agent_mcp import config
        assert hasattr(config, "READONLY_MODE")
        assert isinstance(config.READONLY_MODE, bool)

    def test_config_exports_blocked_statement_types(self) -> None:
        """Test that config exports BLOCKED_STATEMENT_TYPES."""
        from mssql_agent_mcp import config
        assert hasattr(config, "BLOCKED_STATEMENT_TYPES")
        assert isinstance(config.BLOCKED_STATEMENT_TYPES, set)

    def test_db_config_has_all_required_keys(self) -> None:
        """Test that DB_CONFIG has all required keys."""
        from mssql_agent_mcp.config import DB_CONFIG
        required_keys = ["server", "database", "port"]
        for key in required_keys:
            assert key in DB_CONFIG, f"Missing key: {key}"
