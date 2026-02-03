# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] - 2026-02-03

### Added
- **Granular permission controls** - Fine-grained write operation permissions beyond `MSSQL_READONLY`:
  - `MSSQL_ALLOW_INSERT` - Control INSERT/MERGE statements (default: true)
  - `MSSQL_ALLOW_UPDATE` - Control UPDATE statements (default: true)
  - `MSSQL_ALLOW_DELETE` - Control DELETE/TRUNCATE statements (default: true)
  - `MSSQL_ALLOW_DDL` - Control CREATE/ALTER/DROP/GRANT/REVOKE/DENY (default: true)
  - `MSSQL_ALLOW_EXEC` - Control EXEC/EXECUTE and job step updates (default: true)
- **Permission helper functions** in config module:
  - `is_readonly()` - Check if read-only mode is enabled
  - `is_insert_allowed()` - Check if INSERT operations are allowed
  - `is_update_allowed()` - Check if UPDATE operations are allowed
  - `is_delete_allowed()` - Check if DELETE operations are allowed
  - `is_ddl_allowed()` - Check if DDL operations are allowed
  - `is_exec_allowed()` - Check if EXEC operations are allowed
  - `get_blocked_statements()` - Get set of currently blocked statement types
  - `get_permission_summary()` - Get summary dict of all permission settings

### Changed
- `validate_query()` now uses dynamic blocked statement detection based on granular permissions
- Tools now use permission functions instead of checking `READONLY_MODE` directly

## [1.0.0] - 2026-02-03

### Added
- **Database tools**: query, execute, list_tables, describe_table, list_databases, get_table_sample, get_table_indexes, get_foreign_keys
- **Stored procedure tools**: list_procedures, list_all_procedures, get_procedure_details, get_procedure_parameters, export_procedures_to_files, update_procedure_from_file
- **SQL Server Agent job tools**: list_agent_jobs, get_job_steps, get_job_details, get_job_schedules, get_job_history, export_enabled_jobs_to_files, update_job_step_from_file, create_job_step_from_file
- **Jobs-as-code workflow** with Git-friendly file export
- **Stored procedures-as-code** with metadata preservation
- **SQL syntax validation** using SET PARSEONLY
- **Smart file naming** with auto-rename capability
- Built with **FastMCP** framework for clean, maintainable code

### Security
- **Read-only mode** (default: enabled) - Blocks INSERT, UPDATE, DELETE, DROP, CREATE, ALTER, TRUNCATE, MERGE, EXEC, GRANT, REVOKE, DENY statements by default. Set `MSSQL_READONLY=false` to enable write operations.
- **SQL query validation** using `sqlparse` to detect and block dangerous statements
- **Parameterized queries** - All database queries use parameterized queries to prevent SQL injection
- **Encryption support** - `MSSQL_ENCRYPT=yes` (default) and `MSSQL_TRUST_SERVER_CERTIFICATE` for secure cloud connections
- **Multiple authentication modes**:
  - `MSSQL_AUTH_MODE=sql` - SQL Server Authentication (username/password)
  - `MSSQL_AUTH_MODE=windows` - Windows Authentication (Integrated Security)
  - `MSSQL_AUTH_MODE=azure` - Azure AD Authentication (requires `mssql-agent-mcp[azure]`)
- **Azure AD token authentication** via `DefaultAzureCredential`
