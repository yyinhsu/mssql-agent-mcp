"""
Test suite for mssql_db_mcp - MCP server for Microsoft SQL Server.

This package contains comprehensive tests for:
- Configuration (config.py)
- Utility functions (utils.py)
- Database tools (tools/database.py)
- Stored procedure tools (tools/procedures.py)
- SQL Server Agent job tools (tools/jobs.py)
- MCP server setup (server.py)

Run tests with:
    # All tests (unit only, skip integration)
    pytest --ignore-integration

    # All tests including integration (requires Docker)
    docker-compose -f docker-compose.test.yml up -d
    pytest

    # With coverage report
    pytest --cov=src --cov-report=html
"""
