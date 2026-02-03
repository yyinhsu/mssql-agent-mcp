"""
Pytest configuration and shared fixtures for mssql_db_mcp tests.

This file sets up proper imports and provides shared fixtures for all tests.
The package must be installed (pip install .) before running tests.
"""
import json
import os
import sys
from pathlib import Path
from typing import Any, Generator
from unittest.mock import MagicMock, patch

import pytest


# ============================================
# Pytest Hooks
# ============================================

def pytest_addoption(parser: pytest.Parser) -> None:
    """Add custom command line options."""
    parser.addoption(
        "--ignore-integration",
        action="store_true",
        default=False,
        help="Skip integration tests that require Docker SQL Server",
    )


def pytest_configure(config: pytest.Config) -> None:
    """Configure pytest markers."""
    config.addinivalue_line("markers", "unit: Unit tests (no external dependencies)")
    config.addinivalue_line("markers", "integration: Integration tests (require Docker SQL Server)")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    """Skip integration tests if --ignore-integration flag is set."""
    if config.getoption("--ignore-integration"):
        skip_integration = pytest.mark.skip(reason="--ignore-integration flag set")
        for item in items:
            if "integration" in item.keywords:
                item.add_marker(skip_integration)


# ============================================
# Environment Fixtures
# ============================================

@pytest.fixture
def env_readonly_true(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set MSSQL_READONLY to true."""
    monkeypatch.setenv("MSSQL_READONLY", "true")
    # Force reimport of config to pick up new env var
    for mod in list(sys.modules.keys()):
        if mod.startswith("mssql_agent_mcp"):
            del sys.modules[mod]


@pytest.fixture
def env_readonly_false(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set MSSQL_READONLY to false."""
    monkeypatch.setenv("MSSQL_READONLY", "false")
    for mod in list(sys.modules.keys()):
        if mod.startswith("mssql_agent_mcp"):
            del sys.modules[mod]


@pytest.fixture
def env_test_db(monkeypatch: pytest.MonkeyPatch) -> None:
    """Set environment variables for test database connection."""
    monkeypatch.setenv("MSSQL_SERVER", "localhost")
    monkeypatch.setenv("MSSQL_DATABASE", "TestDB")
    monkeypatch.setenv("MSSQL_USER", "sa")
    monkeypatch.setenv("MSSQL_PASSWORD", "TestPassword123!")
    monkeypatch.setenv("MSSQL_PORT", "1433")
    monkeypatch.setenv("MSSQL_AUTH_MODE", "sql")
    monkeypatch.setenv("MSSQL_ENCRYPT", "yes")
    monkeypatch.setenv("MSSQL_TRUST_SERVER_CERTIFICATE", "yes")
    monkeypatch.setenv("MSSQL_READONLY", "false")


# ============================================
# Mock Database Fixtures
# ============================================

class MockCursor:
    """Mock pyodbc cursor for unit tests."""

    def __init__(self, rows: list[tuple] | None = None, description: list[tuple] | None = None) -> None:
        self._rows = rows or []
        self._description = description
        self._index = 0
        self.rowcount = len(self._rows)

    @property
    def description(self) -> list[tuple] | None:
        return self._description

    @description.setter
    def description(self, value: list[tuple] | None) -> None:
        self._description = value

    def execute(self, sql: str, params: tuple | None = None) -> "MockCursor":
        return self

    def fetchall(self) -> list[tuple]:
        return self._rows

    def fetchone(self) -> tuple | None:
        if self._index < len(self._rows):
            row = self._rows[self._index]
            self._index += 1
            return row
        return None

    def close(self) -> None:
        pass


class MockConnection:
    """Mock pyodbc connection for unit tests."""

    def __init__(self, cursor: MockCursor | None = None) -> None:
        self._cursor = cursor or MockCursor()
        self._committed = False
        self._rolled_back = False
        self._closed = False

    def cursor(self) -> MockCursor:
        return self._cursor

    def commit(self) -> None:
        self._committed = True

    def rollback(self) -> None:
        self._rolled_back = True

    def close(self) -> None:
        self._closed = True

    def __enter__(self) -> "MockConnection":
        return self

    def __exit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> bool:
        if exc_type is not None:
            self.rollback()
        self.close()
        return False


@pytest.fixture
def mock_cursor() -> MockCursor:
    """Provide a basic mock cursor."""
    return MockCursor()


@pytest.fixture
def mock_connection(mock_cursor: MockCursor) -> MockConnection:
    """Provide a basic mock connection."""
    return MockConnection(mock_cursor)


# ============================================
# Temporary Directory Fixtures
# ============================================

@pytest.fixture
def temp_export_dir(tmp_path: Path) -> Path:
    """Create a temporary directory for export tests."""
    export_dir = tmp_path / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)
    return export_dir


@pytest.fixture
def sample_job_structure(tmp_path: Path) -> Path:
    """Create a sample job directory structure for testing."""
    jobs_dir = tmp_path / "agent_server_jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)

    # Create a sample job directory
    job_dir = jobs_dir / "TestJob"
    job_dir.mkdir()

    # Create sample step files
    (job_dir / "01_step_one.sql").write_text("SELECT 1;")
    (job_dir / "02_step_two.sql").write_text("SELECT 2;")
    (job_dir / "_job_info.json").write_text(json.dumps({
        "job_name": "TestJob",
        "enabled": True,
        "description": "Test job"
    }))

    return jobs_dir


@pytest.fixture
def sample_procedure_structure(tmp_path: Path) -> Path:
    """Create a sample stored procedure directory structure for testing."""
    proc_dir = tmp_path / "stored_procedures"
    proc_dir.mkdir(parents=True, exist_ok=True)

    # Create database/schema structure
    db_dir = proc_dir / "TestDB" / "dbo"
    db_dir.mkdir(parents=True)

    # Create sample procedure file
    (db_dir / "usp_GetProducts.sql").write_text("""
CREATE PROCEDURE [dbo].[usp_GetProducts]
AS
BEGIN
    SELECT ProductID, ProductName, Price
    FROM Products
END
""")

    return proc_dir


# ============================================
# Integration Test Fixtures
# ============================================

@pytest.fixture(scope="session")
def docker_compose_file() -> str:
    """Return the path to docker-compose.test.yml."""
    return str(Path(__file__).parent.parent / "docker-compose.test.yml")


@pytest.fixture(scope="session")
def test_db_connection(request: pytest.FixtureRequest) -> Generator[Any, None, None]:
    """Provide a real database connection for integration tests.

    This fixture:
    - Starts a transaction at the beginning
    - Rolls back the transaction at the end (cleanup)
    - Only available for integration tests
    """
    if request.config.getoption("--ignore-integration"):
        pytest.skip("Integration tests skipped")
        return

    try:
        import pyodbc
    except ImportError:
        pytest.skip("pyodbc not installed")
        return

    conn_str = (
        "DRIVER={ODBC Driver 18 for SQL Server};"
        "SERVER=localhost,1433;"
        "DATABASE=TestDB;"
        "UID=sa;"
        "PWD=TestPassword123!;"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )

    try:
        conn = pyodbc.connect(conn_str, autocommit=False)
    except pyodbc.Error as e:
        pytest.skip(f"Could not connect to test database: {e}")
        return

    # Begin transaction
    cursor = conn.cursor()
    cursor.execute("BEGIN TRANSACTION")

    yield conn

    # Rollback to clean up
    try:
        conn.rollback()
    except Exception:
        pass
    finally:
        conn.close()


# ============================================
# Helper Functions
# ============================================

def create_mock_cursor_with_data(
    columns: list[str],
    rows: list[tuple],
) -> MockCursor:
    """Create a mock cursor with specified columns and data."""
    description = [(col, str, None, None, None, None, None) for col in columns]
    cursor = MockCursor(rows=rows, description=description)
    return cursor


def create_mock_connection_with_data(
    columns: list[str],
    rows: list[tuple],
) -> MockConnection:
    """Create a mock connection with specified columns and data."""
    cursor = create_mock_cursor_with_data(columns, rows)
    return MockConnection(cursor)
