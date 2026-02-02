#!/usr/bin/env python3
"""MSSQL MCP Server - Provides tools for interacting with Microsoft SQL Server databases."""

import json
import os
import struct
from typing import Any

import pyodbc
import sqlparse
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

# Security configuration
READONLY_MODE = os.getenv("MSSQL_READONLY", "true").lower() in ("true", "1", "yes")

# Database configuration from environment variables
DB_CONFIG = {
    "server": os.getenv("MSSQL_SERVER", "localhost"),
    "database": os.getenv("MSSQL_DATABASE", "master"),
    "user": os.getenv("MSSQL_USER", ""),
    "password": os.getenv("MSSQL_PASSWORD", ""),
    "port": os.getenv("MSSQL_PORT", "1433"),
    "driver": os.getenv("MSSQL_DRIVER", "ODBC Driver 18 for SQL Server"),
    "encrypt": os.getenv("MSSQL_ENCRYPT", "yes"),
    "trust_server_certificate": os.getenv("MSSQL_TRUST_SERVER_CERTIFICATE", "no"),
    "auth_mode": os.getenv("MSSQL_AUTH_MODE", "sql"),  # sql, windows, azure
}

# Blocked SQL statement types when in readonly mode
BLOCKED_STATEMENT_TYPES = {
    "INSERT",
    "UPDATE",
    "DELETE",
    "DROP",
    "CREATE",
    "ALTER",
    "TRUNCATE",
    "MERGE",
    "EXEC",
    "EXECUTE",
    "GRANT",
    "REVOKE",
    "DENY",
}


def validate_query(sql: str) -> tuple[bool, str]:
    """Validate SQL query against readonly restrictions.

    Returns:
        Tuple of (is_valid, error_message). If is_valid is True, error_message is empty.
    """
    if not READONLY_MODE:
        return True, ""

    try:
        parsed = sqlparse.parse(sql)
        for statement in parsed:
            # Get the statement type
            stmt_type = statement.get_type()
            if stmt_type and stmt_type.upper() in BLOCKED_STATEMENT_TYPES:
                return False, f"Blocked: {stmt_type} statements are not allowed in read-only mode. Set MSSQL_READONLY=false to enable write operations."

            # Also check for dangerous keywords at the start of tokens
            tokens = [t for t in statement.tokens if not t.is_whitespace]
            if tokens:
                first_token = str(tokens[0]).upper().strip()
                # Check if it starts with a blocked keyword
                for blocked in BLOCKED_STATEMENT_TYPES:
                    if first_token.startswith(blocked):
                        return False, f"Blocked: {blocked} statements are not allowed in read-only mode. Set MSSQL_READONLY=false to enable write operations."

    except Exception as e:
        # If parsing fails, be conservative and block in readonly mode
        return False, f"Query validation failed: {str(e)}. Unable to verify query safety in read-only mode."

    return True, ""


def get_azure_token() -> bytes:
    """Get Azure AD token for database authentication.

    Requires azure-identity package: pip install mssql-agent-mcp[azure]
    """
    try:
        from azure.identity import DefaultAzureCredential
    except ImportError:
        raise ImportError(
            "Azure AD authentication requires the azure-identity package. "
            "Install with: pip install mssql-agent-mcp[azure]"
        )

    credential = DefaultAzureCredential()
    token = credential.get_token("https://database.windows.net/.default")

    # Convert token to bytes format expected by pyodbc
    token_bytes = token.token.encode("utf-16-le")
    token_struct = struct.pack(f"<I{len(token_bytes)}s", len(token_bytes), token_bytes)
    return token_struct


def get_connection():
    """Create and return a database connection."""
    auth_mode = DB_CONFIG["auth_mode"].lower()

    # Build base connection string
    conn_str_parts = [
        f"DRIVER={{{DB_CONFIG['driver']}}}",
        f"SERVER={DB_CONFIG['server']},{DB_CONFIG['port']}",
        f"DATABASE={DB_CONFIG['database']}",
        f"Encrypt={DB_CONFIG['encrypt']}",
        f"TrustServerCertificate={DB_CONFIG['trust_server_certificate']}",
    ]

    if auth_mode == "windows":
        # Windows Authentication (Integrated Security)
        conn_str_parts.append("Trusted_Connection=yes")
        conn_str = ";".join(conn_str_parts)
        return pyodbc.connect(conn_str)

    elif auth_mode == "azure":
        # Azure AD Authentication
        conn_str = ";".join(conn_str_parts)
        token_struct = get_azure_token()
        return pyodbc.connect(conn_str, attrs_before={1256: token_struct})

    else:
        # SQL Server Authentication (default)
        conn_str_parts.extend([
            f"UID={DB_CONFIG['user']}",
            f"PWD={DB_CONFIG['password']}",
        ])
        conn_str = ";".join(conn_str_parts)
        return pyodbc.connect(conn_str)


def rows_to_dicts(cursor) -> list[dict]:
    """Convert pyodbc cursor results to list of dictionaries."""
    columns = [column[0] for column in cursor.description] if cursor.description else []
    return [dict(zip(columns, row)) for row in cursor.fetchall()]


def row_to_dict(cursor) -> dict | None:
    """Convert single pyodbc cursor result to dictionary."""
    if not cursor.description:
        return None
    columns = [column[0] for column in cursor.description]
    row = cursor.fetchone()
    return dict(zip(columns, row)) if row else None


def format_result(data: Any) -> str:
    """Format query results as JSON string."""
    return json.dumps(data, indent=2, default=str)


# Tool implementations
def execute_query(sql: str) -> str:
    """Execute a SQL query and return results."""
    # Validate query in readonly mode
    is_valid, error_msg = validate_query(sql)
    if not is_valid:
        return format_result({"error": error_msg})

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        if cursor.description:
            rows = rows_to_dicts(cursor)
            return format_result(rows) if rows else "Query executed successfully. No rows returned."
        return "Query executed successfully. No rows returned."
    finally:
        conn.close()


def execute_statement(sql: str) -> str:
    """Execute a SQL statement and return affected rows count."""
    # Block in readonly mode
    if READONLY_MODE:
        return format_result({
            "error": "Write operations are disabled in read-only mode. Set MSSQL_READONLY=false to enable write operations."
        })

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql)
        conn.commit()
        return f"Statement executed successfully. Rows affected: {cursor.rowcount}"
    finally:
        conn.close()


def list_tables(schema: str | None = None) -> str:
    """List all tables in the current database."""
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if schema:
            query = """
                SELECT
                    TABLE_SCHEMA as [schema],
                    TABLE_NAME as [table],
                    TABLE_TYPE as [type]
                FROM INFORMATION_SCHEMA.TABLES
                WHERE TABLE_SCHEMA = ?
                ORDER BY TABLE_SCHEMA, TABLE_NAME
            """
            cursor.execute(query, (schema,))
        else:
            query = """
                SELECT
                    TABLE_SCHEMA as [schema],
                    TABLE_NAME as [table],
                    TABLE_TYPE as [type]
                FROM INFORMATION_SCHEMA.TABLES
                ORDER BY TABLE_SCHEMA, TABLE_NAME
            """
            cursor.execute(query)
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def describe_table(table: str, schema: str = "dbo") -> str:
    """Get the schema/structure of a specific table."""
    query = """
        SELECT
            c.COLUMN_NAME as [column],
            c.DATA_TYPE as [type],
            c.CHARACTER_MAXIMUM_LENGTH as [max_length],
            c.NUMERIC_PRECISION as [precision],
            c.NUMERIC_SCALE as [scale],
            c.IS_NULLABLE as [nullable],
            c.COLUMN_DEFAULT as [default],
            CASE WHEN pk.COLUMN_NAME IS NOT NULL THEN 'YES' ELSE 'NO' END as [primary_key]
        FROM INFORMATION_SCHEMA.COLUMNS c
        LEFT JOIN (
            SELECT ku.TABLE_SCHEMA, ku.TABLE_NAME, ku.COLUMN_NAME
            FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc
            JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE ku
                ON tc.CONSTRAINT_NAME = ku.CONSTRAINT_NAME
            WHERE tc.CONSTRAINT_TYPE = 'PRIMARY KEY'
        ) pk ON c.TABLE_SCHEMA = pk.TABLE_SCHEMA
            AND c.TABLE_NAME = pk.TABLE_NAME
            AND c.COLUMN_NAME = pk.COLUMN_NAME
        WHERE c.TABLE_NAME = ? AND c.TABLE_SCHEMA = ?
        ORDER BY c.ORDINAL_POSITION
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (table, schema))
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def list_databases() -> str:
    """List all databases on the SQL Server instance."""
    query = """
        SELECT
            name as [database],
            state_desc as [state],
            recovery_model_desc as [recovery_model],
            create_date as [created]
        FROM sys.databases
        ORDER BY name
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query)
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def get_table_sample(table: str, schema: str = "dbo", limit: int = 10) -> str:
    """Get a sample of rows from a table."""
    # Sanitize inputs to prevent SQL injection
    safe_schema = "".join(c for c in schema if c.isalnum() or c == "_")
    safe_table = "".join(c for c in table if c.isalnum() or c == "_")
    safe_limit = min(max(1, int(limit)), 1000)

    query = f"SELECT TOP {safe_limit} * FROM [{safe_schema}].[{safe_table}]"
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query)
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def get_table_indexes(table: str, schema: str = "dbo") -> str:
    """Get indexes defined on a table."""
    query = """
        SELECT
            i.name as [index_name],
            i.type_desc as [index_type],
            i.is_unique as [is_unique],
            i.is_primary_key as [is_primary_key],
            STRING_AGG(c.name, ', ') WITHIN GROUP (ORDER BY ic.key_ordinal) as [columns]
        FROM sys.indexes i
        JOIN sys.index_columns ic ON i.object_id = ic.object_id AND i.index_id = ic.index_id
        JOIN sys.columns c ON ic.object_id = c.object_id AND ic.column_id = c.column_id
        JOIN sys.tables t ON i.object_id = t.object_id
        JOIN sys.schemas s ON t.schema_id = s.schema_id
        WHERE t.name = ? AND s.name = ?
        GROUP BY i.name, i.type_desc, i.is_unique, i.is_primary_key
        ORDER BY i.name
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (table, schema))
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def get_foreign_keys(table: str, schema: str = "dbo") -> str:
    """Get foreign key relationships for a table."""
    query = """
        SELECT
            fk.name as [constraint_name],
            OBJECT_SCHEMA_NAME(fk.parent_object_id) as [from_schema],
            OBJECT_NAME(fk.parent_object_id) as [from_table],
            COL_NAME(fkc.parent_object_id, fkc.parent_column_id) as [from_column],
            OBJECT_SCHEMA_NAME(fk.referenced_object_id) as [to_schema],
            OBJECT_NAME(fk.referenced_object_id) as [to_table],
            COL_NAME(fkc.referenced_object_id, fkc.referenced_column_id) as [to_column]
        FROM sys.foreign_keys fk
        JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
        JOIN sys.tables t ON fk.parent_object_id = t.object_id
        JOIN sys.schemas s ON t.schema_id = s.schema_id
        WHERE t.name = ? AND s.name = ?
        ORDER BY fk.name
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (table, schema))
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def list_procedures(schema: str | None = None, include_definition: bool = False) -> str:
    """List all stored procedures in the current database."""
    if include_definition:
        base_query = """
            SELECT
                SCHEMA_NAME(p.schema_id) as [schema],
                p.name as [procedure_name],
                p.create_date,
                p.modify_date,
                CASE p.is_auto_executed WHEN 1 THEN 'Yes' ELSE 'No' END as [auto_execute],
                CASE
                    WHEN m.definition IS NULL THEN 'Encrypted'
                    ELSE 'Visible'
                END as [definition_status],
                m.definition as [definition]
            FROM sys.procedures p
            LEFT JOIN sys.sql_modules m ON p.object_id = m.object_id
        """
    else:
        base_query = """
            SELECT
                SCHEMA_NAME(p.schema_id) as [schema],
                p.name as [procedure_name],
                p.create_date,
                p.modify_date,
                CASE p.is_auto_executed WHEN 1 THEN 'Yes' ELSE 'No' END as [auto_execute],
                CASE
                    WHEN m.definition IS NULL THEN 'Encrypted'
                    ELSE 'Visible'
                END as [definition_status]
            FROM sys.procedures p
            LEFT JOIN sys.sql_modules m ON p.object_id = m.object_id
        """

    conn = get_connection()
    try:
        cursor = conn.cursor()
        if schema:
            query = base_query + " WHERE SCHEMA_NAME(p.schema_id) = ? ORDER BY [schema], [procedure_name]"
            cursor.execute(query, (schema,))
        else:
            query = base_query + " ORDER BY [schema], [procedure_name]"
            cursor.execute(query)
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def list_all_procedures(include_definition: bool = False, database_filter: str | None = None) -> str:
    """List all stored procedures across all databases on the SQL Server instance."""
    # First, get all user databases
    db_query = """
        SELECT name
        FROM sys.databases
        WHERE state_desc = 'ONLINE'
          AND name NOT IN ('master', 'tempdb', 'model', 'msdb')
        ORDER BY name
    """

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(db_query)
        databases = [row[0] for row in cursor.fetchall()]
    finally:
        conn.close()

    if database_filter:
        databases = [db for db in databases if database_filter.lower() in db.lower()]

    all_procedures = []

    for db_name in databases:
        try:
            # Sanitize database name for safe use in query
            safe_db_name = "".join(c for c in db_name if c.isalnum() or c in "_-")
            if include_definition:
                query = f"""
                    SELECT
                        '{safe_db_name}' as [database],
                        SCHEMA_NAME(p.schema_id) as [schema],
                        p.name as [procedure_name],
                        p.create_date,
                        p.modify_date,
                        CASE p.is_auto_executed WHEN 1 THEN 'Yes' ELSE 'No' END as [auto_execute],
                        CASE
                            WHEN m.definition IS NULL THEN 'Encrypted'
                            ELSE 'Visible'
                        END as [definition_status],
                        m.definition as [definition]
                    FROM [{safe_db_name}].sys.procedures p
                    LEFT JOIN [{safe_db_name}].sys.sql_modules m ON p.object_id = m.object_id
                    ORDER BY SCHEMA_NAME(p.schema_id), p.name
                """
            else:
                query = f"""
                    SELECT
                        '{safe_db_name}' as [database],
                        SCHEMA_NAME(p.schema_id) as [schema],
                        p.name as [procedure_name],
                        p.create_date,
                        p.modify_date,
                        CASE p.is_auto_executed WHEN 1 THEN 'Yes' ELSE 'No' END as [auto_execute],
                        CASE
                            WHEN m.definition IS NULL THEN 'Encrypted'
                            ELSE 'Visible'
                        END as [definition_status]
                    FROM [{safe_db_name}].sys.procedures p
                    LEFT JOIN [{safe_db_name}].sys.sql_modules m ON p.object_id = m.object_id
                    ORDER BY SCHEMA_NAME(p.schema_id), p.name
                """

            conn = get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute(query)
                procedures = rows_to_dicts(cursor)
                all_procedures.extend(procedures)
            finally:
                conn.close()
        except Exception as e:
            # Skip databases we can't access
            all_procedures.append({"database": db_name, "error": f"Cannot access database: {str(e)}"})

    return format_result(all_procedures)


def get_procedure_details(procedure: str, schema: str = "dbo") -> str:
    """Get detailed information about a specific stored procedure including its definition."""
    query = """
        SELECT
            SCHEMA_NAME(p.schema_id) as [schema],
            p.name as [procedure_name],
            p.create_date,
            p.modify_date,
            p.type_desc as [type],
            CASE p.is_auto_executed WHEN 1 THEN 'Yes' ELSE 'No' END as [auto_execute],
            m.definition as [definition],
            m.uses_ansi_nulls,
            m.uses_quoted_identifier,
            m.is_schema_bound
        FROM sys.procedures p
        LEFT JOIN sys.sql_modules m ON p.object_id = m.object_id
        WHERE p.name = ? AND SCHEMA_NAME(p.schema_id) = ?
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (procedure, schema))
        result = row_to_dict(cursor)
        if result:
            return format_result(result)
        return format_result({"error": f"Procedure '{schema}.{procedure}' not found"})
    finally:
        conn.close()


def get_procedure_parameters(procedure: str, schema: str = "dbo") -> str:
    """Get parameters for a specific stored procedure."""
    query = """
        SELECT
            par.name as [parameter_name],
            TYPE_NAME(par.user_type_id) as [data_type],
            par.max_length,
            par.precision,
            par.scale,
            CASE par.is_output WHEN 1 THEN 'Yes' ELSE 'No' END as [is_output],
            CASE par.has_default_value WHEN 1 THEN 'Yes' ELSE 'No' END as [has_default],
            par.default_value
        FROM sys.procedures p
        JOIN sys.parameters par ON p.object_id = par.object_id
        JOIN sys.schemas s ON p.schema_id = s.schema_id
        WHERE p.name = ? AND s.name = ?
        ORDER BY par.parameter_id
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (procedure, schema))
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def export_procedures_to_files(output_dir: str, databases: list[str] | None = None) -> str:
    """Export all stored procedures from specified databases to SQL files.

    Creates a directory structure:
    {output_dir}/{database_name}/{schema_name}/{procedure_name}.sql

    Args:
        output_dir: The root output directory path
        databases: List of database names to export. If None, exports from all user databases.

    Returns:
        JSON result with export summary
    """
    import re
    from pathlib import Path

    # Helper function to sanitize filenames
    def sanitize_filename(name: str) -> str:
        sanitized = re.sub(r'[<>:"/\\|?*]', "_", name)
        sanitized = re.sub(r"[\s]+", "_", sanitized)
        sanitized = sanitized.strip("_ ")
        return sanitized

    # Get list of databases to export
    if databases:
        db_list = databases
    else:
        # Get all user databases
        db_query = """
            SELECT name
            FROM sys.databases
            WHERE state_desc = 'ONLINE'
              AND name NOT IN ('master', 'tempdb', 'model', 'msdb')
            ORDER BY name
        """
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(db_query)
            db_list = [row[0] for row in cursor.fetchall()]
        finally:
            conn.close()

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    export_summary = {"output_directory": str(output_path), "databases": []}

    for db_name in db_list:
        db_summary = {"database": db_name, "schemas": [], "total_procedures": 0, "errors": []}

        try:
            # Sanitize database name for safe use in query
            safe_db_name = "".join(c for c in db_name if c.isalnum() or c in "_-")
            # Query to get all procedures with definitions from this database
            query = f"""
                SELECT
                    s.name as [schema_name],
                    p.name as [procedure_name],
                    p.create_date,
                    p.modify_date,
                    m.definition
                FROM [{safe_db_name}].sys.procedures p
                JOIN [{safe_db_name}].sys.schemas s ON p.schema_id = s.schema_id
                LEFT JOIN [{safe_db_name}].sys.sql_modules m ON p.object_id = m.object_id
                ORDER BY s.name, p.name
            """

            conn = get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute(query)
                procedures = rows_to_dicts(cursor)
            finally:
                conn.close()

            if not procedures:
                db_summary["errors"].append("No procedures found")
                export_summary["databases"].append(db_summary)
                continue

            # Create database directory
            db_dir = output_path / sanitize_filename(db_name)
            db_dir.mkdir(parents=True, exist_ok=True)

            # Group procedures by schema
            schemas = {}
            for proc in procedures:
                schema_name = proc["schema_name"] or "dbo"
                if schema_name not in schemas:
                    schemas[schema_name] = []
                schemas[schema_name].append(proc)

            for schema_name, procs in schemas.items():
                schema_summary = {"schema": schema_name, "procedures": []}

                # Create schema directory
                schema_dir = db_dir / sanitize_filename(schema_name)
                schema_dir.mkdir(parents=True, exist_ok=True)

                for proc in procs:
                    proc_name = proc["procedure_name"]
                    definition = proc["definition"]

                    if definition is None:
                        # Procedure is encrypted
                        file_content = f"""-- Database: {db_name}
-- Schema: {schema_name}
-- Procedure: {proc_name}
-- Created: {proc["create_date"]}
-- Modified: {proc["modify_date"]}
-- ============================================
-- WARNING: This procedure is encrypted and cannot be exported.
"""
                        schema_summary["procedures"].append({"name": proc_name, "status": "encrypted"})
                    else:
                        file_content = f"""-- Database: {db_name}
-- Schema: {schema_name}
-- Procedure: {proc_name}
-- Created: {proc["create_date"]}
-- Modified: {proc["modify_date"]}
-- ============================================

{definition}
"""
                        schema_summary["procedures"].append({"name": proc_name, "status": "exported"})

                    # Write the SQL file
                    file_path = schema_dir / f"{sanitize_filename(proc_name)}.sql"
                    file_path.write_text(file_content, encoding="utf-8")
                    db_summary["total_procedures"] += 1

                db_summary["schemas"].append(schema_summary)

        except Exception as e:
            db_summary["errors"].append(f"Error accessing database: {str(e)}")

        export_summary["databases"].append(db_summary)

    # Calculate totals
    export_summary["total_databases"] = len(export_summary["databases"])
    export_summary["total_procedures"] = sum(db["total_procedures"] for db in export_summary["databases"])

    return format_result(export_summary)


def update_procedure_from_file(file_path: str) -> str:
    """Update a stored procedure from an edited SQL file.

    Parses the file path to extract database, schema, and procedure name.
    Expected directory structure: {root}/{database}/{schema}/{procedure}.sql

    The file should contain either:
    1. A CREATE PROCEDURE statement (will be converted to ALTER)
    2. An ALTER PROCEDURE statement (used as-is)
    3. Raw procedure body with header comments containing metadata

    Args:
        file_path: Path to the SQL file

    Returns:
        JSON result with update status
    """
    import re
    from pathlib import Path

    file_path_obj = Path(file_path)

    # Validate file exists
    if not file_path_obj.exists():
        return format_result({"success": False, "error": f"File not found: {file_path}"})

    if file_path_obj.suffix.lower() != ".sql":
        return format_result({"success": False, "error": f"File must be a .sql file: {file_path}"})

    # Extract database, schema, procedure from path
    # Expected: {root}/{database}/{schema}/{procedure}.sql
    procedure_name = file_path_obj.stem
    schema_name = file_path_obj.parent.name
    database_name = file_path_obj.parent.parent.name

    # Read file content
    file_content = file_path_obj.read_text(encoding="utf-8")

    # Try to extract metadata from header comments if present
    header_db_match = re.search(r"--\s*Database:\s*(.+)", file_content)
    header_schema_match = re.search(r"--\s*Schema:\s*(.+)", file_content)
    header_proc_match = re.search(r"--\s*Procedure:\s*(.+)", file_content)

    if header_db_match:
        database_name = header_db_match.group(1).strip()
    if header_schema_match:
        schema_name = header_schema_match.group(1).strip()
    if header_proc_match:
        procedure_name = header_proc_match.group(1).strip()

    # Skip the header comments to get the actual SQL
    lines = file_content.split("\n")
    sql_start_index = 0
    header_end_marker = "-- ============================================"

    for i, line in enumerate(lines):
        if line.strip() == header_end_marker:
            sql_start_index = i + 1
            break

    sql_content = "\n".join(lines[sql_start_index:]).strip()

    if not sql_content:
        return format_result(
            {"success": False, "error": "SQL file is empty (no procedure definition found after header)"}
        )

    # Check if file contains encrypted warning
    if "This procedure is encrypted" in file_content:
        return format_result({"success": False, "error": "Cannot update an encrypted procedure"})

    # Determine if we have CREATE or ALTER PROCEDURE
    # Convert CREATE to ALTER for updating
    sql_upper = sql_content.upper().strip()

    if (
        sql_upper.startswith("CREATE PROCEDURE")
        or sql_upper.startswith("CREATE   PROCEDURE")
        or sql_upper.startswith("CREATE\nPROCEDURE")
        or sql_upper.startswith("CREATE PROC ")
        or sql_upper.startswith("CREATE   PROC ")
    ):
        # Replace CREATE with ALTER
        sql_content = re.sub(r"^CREATE(\s+)PROC(EDURE)?", r"ALTER\1PROC\2", sql_content, count=1, flags=re.IGNORECASE)
    elif not (sql_upper.startswith("ALTER PROCEDURE") or sql_upper.startswith("ALTER PROC")):
        return format_result(
            {
                "success": False,
                "error": "SQL file must contain a CREATE PROCEDURE or ALTER PROCEDURE statement",
                "sql_preview": sql_content[:300] + ("..." if len(sql_content) > 300 else ""),
            }
        )

    # Verify procedure exists in database
    # Sanitize database name for safe use in query
    safe_db_name = "".join(c for c in database_name if c.isalnum() or c in "_-")
    verify_query = f"""
        SELECT p.name, s.name as schema_name
        FROM [{safe_db_name}].sys.procedures p
        JOIN [{safe_db_name}].sys.schemas s ON p.schema_id = s.schema_id
        WHERE p.name = ? AND s.name = ?
    """

    try:
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(verify_query, (procedure_name, schema_name))
            proc_info = row_to_dict(cursor)
        finally:
            conn.close()

        if not proc_info:
            return format_result(
                {
                    "success": False,
                    "error": f"Procedure not found: [{database_name}].[{schema_name}].[{procedure_name}]",
                    "suggestion": "Check that the database, schema, and procedure names are correct",
                }
            )

    except Exception as e:
        return format_result({"success": False, "error": f"Error verifying procedure: {str(e)}"})

    # Check readonly mode before executing write operation
    if READONLY_MODE:
        return format_result({
            "success": False,
            "error": "Write operations are disabled in read-only mode. Set MSSQL_READONLY=false to enable write operations."
        })

    # Execute the ALTER PROCEDURE statement
    try:
        conn = get_connection()
        try:
            cursor = conn.cursor()
            # Switch to the target database
            cursor.execute(f"USE [{safe_db_name}]")
            # Execute the ALTER statement
            cursor.execute(sql_content)
            conn.commit()
        finally:
            conn.close()

        return format_result(
            {
                "success": True,
                "message": "Successfully updated procedure",
                "database": database_name,
                "schema": schema_name,
                "procedure": procedure_name,
                "sql_preview": sql_content[:200] + ("..." if len(sql_content) > 200 else ""),
            }
        )

    except Exception as e:
        return format_result(
            {
                "success": False,
                "error": f"Failed to update procedure: {str(e)}",
                "database": database_name,
                "schema": schema_name,
                "procedure": procedure_name,
                "sql_preview": sql_content[:300] + ("..." if len(sql_content) > 300 else ""),
            }
        )


# SQL Server Agent Job functions
def list_agent_jobs() -> str:
    """List all SQL Server Agent jobs with their basic info."""
    query = """
        SELECT
            j.job_id,
            j.name as job_name,
            j.enabled,
            j.description,
            j.date_created,
            j.date_modified,
            c.name as category,
            SUSER_SNAME(j.owner_sid) as owner,
            CASE
                WHEN ja.run_requested_date IS NOT NULL AND ja.stop_execution_date IS NULL THEN 'Running'
                ELSE 'Idle'
            END as current_status
        FROM msdb.dbo.sysjobs j
        LEFT JOIN msdb.dbo.syscategories c ON j.category_id = c.category_id
        LEFT JOIN msdb.dbo.sysjobactivity ja ON j.job_id = ja.job_id
            AND ja.session_id = (SELECT MAX(session_id) FROM msdb.dbo.sysjobactivity)
        ORDER BY j.name
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query)
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def get_job_steps(job_name: str) -> str:
    """Get all steps for a specific SQL Server Agent job."""
    query = """
        SELECT
            js.step_id,
            js.step_name,
            js.subsystem,
            js.command,
            js.database_name,
            js.on_success_action,
            CASE js.on_success_action
                WHEN 1 THEN 'Quit with success'
                WHEN 2 THEN 'Quit with failure'
                WHEN 3 THEN 'Go to next step'
                WHEN 4 THEN 'Go to step ' + CAST(js.on_success_step_id AS VARCHAR)
            END as on_success_action_desc,
            js.on_fail_action,
            CASE js.on_fail_action
                WHEN 1 THEN 'Quit with success'
                WHEN 2 THEN 'Quit with failure'
                WHEN 3 THEN 'Go to next step'
                WHEN 4 THEN 'Go to step ' + CAST(js.on_fail_step_id AS VARCHAR)
            END as on_fail_action_desc,
            js.retry_attempts,
            js.retry_interval
        FROM msdb.dbo.sysjobsteps js
        JOIN msdb.dbo.sysjobs j ON js.job_id = j.job_id
        WHERE j.name = ?
        ORDER BY js.step_id
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (job_name,))
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def get_job_details(job_name: str) -> str:
    """Get detailed settings and status of a specific SQL Server Agent job."""
    query = """
        SELECT
            j.job_id,
            j.name as job_name,
            j.enabled,
            j.description,
            j.start_step_id,
            j.date_created,
            j.date_modified,
            c.name as category,
            SUSER_SNAME(j.owner_sid) as owner,
            j.notify_level_eventlog,
            j.notify_level_email,
            j.notify_level_page,
            j.delete_level,
            -- Schedule info
            (
                SELECT COUNT(*)
                FROM msdb.dbo.sysjobschedules jsc
                WHERE jsc.job_id = j.job_id
            ) as schedule_count,
            -- Last run info
            (
                SELECT TOP 1
                    CASE jh.run_status
                        WHEN 0 THEN 'Failed'
                        WHEN 1 THEN 'Succeeded'
                        WHEN 2 THEN 'Retry'
                        WHEN 3 THEN 'Canceled'
                        WHEN 4 THEN 'In Progress'
                    END
                FROM msdb.dbo.sysjobhistory jh
                WHERE jh.job_id = j.job_id AND jh.step_id = 0
                ORDER BY jh.run_date DESC, jh.run_time DESC
            ) as last_run_status,
            (
                SELECT TOP 1
                    CONVERT(DATETIME,
                        STUFF(STUFF(CAST(jh.run_date AS VARCHAR), 5, 0, '-'), 8, 0, '-') + ' ' +
                        STUFF(STUFF(RIGHT('000000' + CAST(jh.run_time AS VARCHAR), 6), 3, 0, ':'), 6, 0, ':')
                    )
                FROM msdb.dbo.sysjobhistory jh
                WHERE jh.job_id = j.job_id AND jh.step_id = 0
                ORDER BY jh.run_date DESC, jh.run_time DESC
            ) as last_run_datetime,
            (
                SELECT TOP 1 jh.run_duration
                FROM msdb.dbo.sysjobhistory jh
                WHERE jh.job_id = j.job_id AND jh.step_id = 0
                ORDER BY jh.run_date DESC, jh.run_time DESC
            ) as last_run_duration_seconds
        FROM msdb.dbo.sysjobs j
        LEFT JOIN msdb.dbo.syscategories c ON j.category_id = c.category_id
        WHERE j.name = ?
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (job_name,))
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def get_job_schedules(job_name: str) -> str:
    """Get schedules for a specific SQL Server Agent job."""
    query = """
        SELECT
            s.schedule_id,
            s.name as schedule_name,
            s.enabled,
            CASE s.freq_type
                WHEN 1 THEN 'Once'
                WHEN 4 THEN 'Daily'
                WHEN 8 THEN 'Weekly'
                WHEN 16 THEN 'Monthly'
                WHEN 32 THEN 'Monthly relative'
                WHEN 64 THEN 'When SQL Server Agent starts'
                WHEN 128 THEN 'When computer is idle'
            END as frequency_type,
            s.freq_interval,
            s.freq_subday_type,
            s.freq_subday_interval,
            s.freq_relative_interval,
            s.freq_recurrence_factor,
            CONVERT(TIME,
                STUFF(STUFF(RIGHT('000000' + CAST(s.active_start_time AS VARCHAR), 6), 3, 0, ':'), 6, 0, ':')
            ) as active_start_time,
            CONVERT(TIME,
                STUFF(STUFF(RIGHT('000000' + CAST(s.active_end_time AS VARCHAR), 6), 3, 0, ':'), 6, 0, ':')
            ) as active_end_time,
            s.date_created,
            s.date_modified
        FROM msdb.dbo.sysschedules s
        JOIN msdb.dbo.sysjobschedules js ON s.schedule_id = js.schedule_id
        JOIN msdb.dbo.sysjobs j ON js.job_id = j.job_id
        WHERE j.name = ?
        ORDER BY s.name
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (job_name,))
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def get_job_history(job_name: str, limit: int = 50) -> str:
    """Get execution history for a specific SQL Server Agent job."""
    safe_limit = min(max(1, int(limit)), 500)
    query = f"""
        SELECT TOP {safe_limit}
            jh.step_id,
            jh.step_name,
            CASE jh.run_status
                WHEN 0 THEN 'Failed'
                WHEN 1 THEN 'Succeeded'
                WHEN 2 THEN 'Retry'
                WHEN 3 THEN 'Canceled'
                WHEN 4 THEN 'In Progress'
            END as run_status,
            CONVERT(DATETIME,
                STUFF(STUFF(CAST(jh.run_date AS VARCHAR), 5, 0, '-'), 8, 0, '-') + ' ' +
                STUFF(STUFF(RIGHT('000000' + CAST(jh.run_time AS VARCHAR), 6), 3, 0, ':'), 6, 0, ':')
            ) as run_datetime,
            jh.run_duration,
            jh.message
        FROM msdb.dbo.sysjobhistory jh
        JOIN msdb.dbo.sysjobs j ON jh.job_id = j.job_id
        WHERE j.name = ?
        ORDER BY jh.run_date DESC, jh.run_time DESC, jh.step_id
    """
    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(query, (job_name,))
        return format_result(rows_to_dicts(cursor))
    finally:
        conn.close()


def extract_procedure_calls(sql_command: str) -> list[dict]:
    """Extract stored procedure names from EXEC/EXECUTE statements in SQL command.

    Returns a list of dicts with 'database', 'schema', 'procedure' keys.
    """
    import re

    procedures = []

    # Pattern to match EXEC/EXECUTE statements with various formats:
    # EXEC procedure_name
    # EXEC schema.procedure_name
    # EXEC database.schema.procedure_name
    # EXECUTE [database].[schema].[procedure_name]
    # exec @return = procedure_name
    # Captures the full procedure reference (including dots)
    pattern = r"""(?i)
        (?:exec|execute)\s+
        (?:@\w+\s*=\s*)?                           # Optional return variable
        ([\[\]\w]+(?:\.[\[\]\w]+)*)                # Capture full proc reference (db.schema.proc or schema.proc or proc)
        (?=\s|$|;|\(|--)                           # Lookahead for end of procedure name
    """

    matches = re.findall(pattern, sql_command, re.VERBOSE)

    for match in matches:
        # Remove brackets and split by dot
        full_name = match.replace("[", "").replace("]", "")
        parts = full_name.split(".")

        if len(parts) == 3:
            # database.schema.procedure
            procedures.append({"database": parts[0], "schema": parts[1], "procedure": parts[2]})
        elif len(parts) == 2:
            # schema.procedure
            procedures.append({"database": None, "schema": parts[0], "procedure": parts[1]})
        elif len(parts) == 1:
            # Just procedure name
            procedures.append({"database": None, "schema": None, "procedure": parts[0]})

    return procedures


def get_procedure_definition(database: str, schema: str, procedure: str) -> str | None:
    """Get the definition of a stored procedure from the database.

    Args:
        database: Database name (or None for current database)
        schema: Schema name (or None for dbo)
        procedure: Procedure name

    Returns:
        The procedure definition or None if not found
    """
    schema = schema or "dbo"

    # Build the query based on whether we have a database name
    # Use cross-database query with sys.sql_modules
    conn = get_connection()
    try:
        cursor = conn.cursor()
        if database:
            # Sanitize database name for safe use in query
            db_safe = "".join(c for c in database if c.isalnum() or c in "_-")
            query = f"""
                SELECT m.definition
                FROM [{db_safe}].sys.sql_modules m
                JOIN [{db_safe}].sys.objects o ON m.object_id = o.object_id
                JOIN [{db_safe}].sys.schemas s ON o.schema_id = s.schema_id
                WHERE o.name = ? AND s.name = ? AND o.type = 'P'
            """
            cursor.execute(query, (procedure, schema))
        else:
            query = """
                SELECT m.definition
                FROM sys.sql_modules m
                JOIN sys.objects o ON m.object_id = o.object_id
                JOIN sys.schemas s ON o.schema_id = s.schema_id
                WHERE o.name = ? AND s.name = ? AND o.type = 'P'
            """
            cursor.execute(query, (procedure, schema))

        result = row_to_dict(cursor)
        if result and result.get("definition"):
            return result["definition"]
    except Exception:
        # Log error for debugging but don't fail
        pass
    finally:
        conn.close()

    return None


def get_procedure_definitions_for_command(sql_command: str, default_database: str = None) -> str:
    """Get all stored procedure definitions referenced in a SQL command.

    Returns a formatted string with all procedure definitions as comments.
    """
    procedures = extract_procedure_calls(sql_command)

    if not procedures:
        return ""

    definitions = []
    seen = set()  # Avoid duplicates

    for proc in procedures:
        db = proc["database"] or default_database
        schema = proc["schema"]
        name = proc["procedure"]

        # Create a unique key
        key = f"{db or ''}.{schema or 'dbo'}.{name}"
        if key in seen:
            continue
        seen.add(key)

        definition = get_procedure_definition(db, schema, name)

        if definition:
            full_name = f"{db + '.' if db else ''}{schema + '.' if schema else 'dbo.'}{name}"
            definitions.append(f"""
/*
================================================================================
Stored Procedure: {full_name}
================================================================================
{definition}
*/
""")

    return "\n".join(definitions)


def export_enabled_jobs_to_files(output_dir: str) -> str:
    """Export all enabled (non-deprecated) SQL Server Agent jobs and their steps to SQL files.

    Creates a directory structure where each job has its own folder, and each step
    is saved as a SQL file named {step_id}_{step_name}.sql
    Also creates a job_info.json file with job metadata (schedule, description, status, etc.)
    """
    import re
    from pathlib import Path

    # Query to get all enabled jobs with their steps
    steps_query = """
        SELECT
            j.job_id,
            j.name AS job_name,
            j.description AS job_description,
            js.step_id,
            js.step_name,
            js.subsystem,
            js.command,
            js.database_name
        FROM msdb.dbo.sysjobs j
        INNER JOIN msdb.dbo.sysjobsteps js ON j.job_id = js.job_id
        WHERE j.enabled = 1
        ORDER BY j.name, js.step_id
    """

    # Query to get job details including schedule information
    jobs_info_query = """
        SELECT
            j.job_id,
            j.name AS job_name,
            j.enabled,
            j.description,
            j.start_step_id,
            j.date_created,
            j.date_modified,
            c.name AS category,
            SUSER_SNAME(j.owner_sid) AS owner,
            j.notify_level_eventlog,
            j.notify_level_email,
            j.notify_level_page,
            j.delete_level
        FROM msdb.dbo.sysjobs j
        LEFT JOIN msdb.dbo.syscategories c ON j.category_id = c.category_id
        WHERE j.enabled = 1
        ORDER BY j.name
    """

    # Query to get schedule information for all enabled jobs
    schedules_query = """
        SELECT
            j.name AS job_name,
            s.schedule_id,
            s.name AS schedule_name,
            s.enabled AS schedule_enabled,
            CASE s.freq_type
                WHEN 1 THEN 'Once'
                WHEN 4 THEN 'Daily'
                WHEN 8 THEN 'Weekly'
                WHEN 16 THEN 'Monthly'
                WHEN 32 THEN 'Monthly relative'
                WHEN 64 THEN 'When SQL Server Agent starts'
                WHEN 128 THEN 'When computer is idle'
            END AS frequency_type,
            s.freq_type AS freq_type_code,
            s.freq_interval,
            CASE s.freq_subday_type
                WHEN 1 THEN 'At the specified time'
                WHEN 2 THEN 'Seconds'
                WHEN 4 THEN 'Minutes'
                WHEN 8 THEN 'Hours'
            END AS subday_type,
            s.freq_subday_type AS freq_subday_type_code,
            s.freq_subday_interval,
            s.freq_relative_interval,
            s.freq_recurrence_factor,
            s.active_start_date,
            s.active_end_date,
            s.active_start_time,
            s.active_end_time,
            s.date_created AS schedule_created,
            s.date_modified AS schedule_modified
        FROM msdb.dbo.sysschedules s
        JOIN msdb.dbo.sysjobschedules js ON s.schedule_id = js.schedule_id
        JOIN msdb.dbo.sysjobs j ON js.job_id = j.job_id
        WHERE j.enabled = 1
        ORDER BY j.name, s.name
    """

    conn = get_connection()
    try:
        cursor = conn.cursor()
        # Get steps
        cursor.execute(steps_query)
        steps_rows = rows_to_dicts(cursor)

        # Get job info
        cursor.execute(jobs_info_query)
        jobs_info_rows = rows_to_dicts(cursor)

        # Get schedules
        cursor.execute(schedules_query)
        schedules_rows = rows_to_dicts(cursor)
    finally:
        conn.close()

    if not steps_rows:
        return "No enabled jobs found in the database."

    # Build jobs info dictionary
    jobs_info = {}
    for row in jobs_info_rows:
        job_name = row["job_name"]
        jobs_info[job_name] = {
            "job_id": str(row["job_id"]),
            "job_name": job_name,
            "enabled": bool(row["enabled"]),
            "description": row["description"] or "",
            "start_step_id": row["start_step_id"],
            "date_created": str(row["date_created"]) if row["date_created"] else None,
            "date_modified": str(row["date_modified"]) if row["date_modified"] else None,
            "category": row["category"] or "",
            "owner": row["owner"] or "",
            "notify_level_eventlog": row["notify_level_eventlog"],
            "notify_level_email": row["notify_level_email"],
            "notify_level_page": row["notify_level_page"],
            "delete_level": row["delete_level"],
            "schedules": [],
        }

    # Add schedules to jobs
    for row in schedules_rows:
        job_name = row["job_name"]
        if job_name in jobs_info:
            schedule = {
                "schedule_id": row["schedule_id"],
                "schedule_name": row["schedule_name"] or "",
                "enabled": bool(row["schedule_enabled"]),
                "frequency_type": row["frequency_type"] or "",
                "freq_type_code": row["freq_type_code"],
                "freq_interval": row["freq_interval"],
                "subday_type": row["subday_type"] or "",
                "freq_subday_type_code": row["freq_subday_type_code"],
                "freq_subday_interval": row["freq_subday_interval"],
                "freq_relative_interval": row["freq_relative_interval"],
                "freq_recurrence_factor": row["freq_recurrence_factor"],
                "active_start_date": row["active_start_date"],
                "active_end_date": row["active_end_date"],
                "active_start_time": row["active_start_time"],
                "active_end_time": row["active_end_time"],
                "schedule_created": str(row["schedule_created"]) if row["schedule_created"] else None,
                "schedule_modified": str(row["schedule_modified"]) if row["schedule_modified"] else None,
            }
            jobs_info[job_name]["schedules"].append(schedule)

    # Create the output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    # Helper function to sanitize filenames
    def sanitize_filename(name: str) -> str:
        # Replace invalid characters with underscores
        sanitized = re.sub(r'[<>:"/\\|?*]', "_", name)
        # Replace multiple spaces/underscores with single underscore
        sanitized = re.sub(r"[\s_]+", "_", sanitized)
        # Remove leading/trailing underscores and spaces
        sanitized = sanitized.strip("_ ")
        return sanitized

    jobs_created = []
    current_job = None
    job_dir = None

    for row in steps_rows:
        job_name = row["job_name"]

        # Create new job directory if we're on a new job
        if current_job != job_name:
            current_job = job_name
            sanitized_job_name = sanitize_filename(job_name)
            job_dir = output_path / sanitized_job_name
            job_dir.mkdir(parents=True, exist_ok=True)
            jobs_created.append({"job_name": job_name, "directory": str(job_dir), "steps": []})

            # Create job_info.json file
            if job_name in jobs_info:
                job_info_file = job_dir / "job_info.json"
                job_info_content = json.dumps(jobs_info[job_name], indent=2, default=str)
                job_info_file.write_text(job_info_content, encoding="utf-8")

        # Create the step file
        step_id = row["step_id"]
        step_name = row["step_name"]
        command = row["command"] or ""
        database_name = row["database_name"] or ""
        subsystem = row["subsystem"] or ""

        # Format step_id with leading zero (e.g., 01, 02, ..., 10, 11)
        step_id_str = f"{step_id:02d}"
        sanitized_step_name = sanitize_filename(step_name)
        filename = f"{step_id_str}_{sanitized_step_name}.sql"

        # Get stored procedure definitions if the command contains EXEC statements
        procedure_definitions = ""
        if subsystem == "TSQL" and command:
            procedure_definitions = get_procedure_definitions_for_command(command, database_name)

        # Create the SQL file content with metadata header
        file_content = f"""-- Job: {job_name}
-- Step ID: {step_id}
-- Step Name: {step_name}
-- Subsystem: {subsystem}
-- Database: {database_name}
-- ============================================

{command}
{procedure_definitions}"""

        file_path = job_dir / filename
        file_path.write_text(file_content, encoding="utf-8")

        jobs_created[-1]["steps"].append({"step_id": step_id, "step_name": step_name, "filename": filename})

    # Create a summary
    summary = {
        "output_directory": str(output_path),
        "total_jobs": len(jobs_created),
        "total_steps": sum(len(job["steps"]) for job in jobs_created),
        "jobs": jobs_created,
    }

    return format_result(summary)


def update_job_step_from_file(file_path: str) -> str:
    """Update a SQL Server Agent job step from an edited SQL file.

    Parses the file path to extract job name and step ID, reads the SQL content,
    validates it, and updates the job step in MSSQL server.

    Args:
        file_path: Path to the SQL file (e.g., /path/to/agent_server_jobs/Job_Name/01_step_name.sql)

    Returns:
        JSON result with update status
    """
    import re
    from pathlib import Path

    file_path_obj = Path(file_path)

    # Validate file exists
    if not file_path_obj.exists():
        return format_result({"success": False, "error": f"File not found: {file_path}"})

    if file_path_obj.suffix.lower() != ".sql":
        return format_result({"success": False, "error": f"File must be a .sql file: {file_path}"})

    # Extract job name from parent directory
    job_dir_name = file_path_obj.parent.name

    # Extract step_id from filename (e.g., "02_update_spos_APJ.sql" -> 2)
    filename = file_path_obj.stem  # "02_update_spos_APJ"
    match = re.match(r"^(\d+)_", filename)
    if not match:
        return format_result(
            {
                "success": False,
                "error": "Invalid filename format. Expected format: {step_id}_{step_name}.sql (e.g., 02_update_spos.sql)",
            }
        )

    step_id = int(match.group(1))

    # Read the SQL file content
    file_content = file_path_obj.read_text(encoding="utf-8")

    # Extract the actual SQL command (skip the metadata header)
    # The header format is:
    # -- Job: ...
    # -- Step ID: ...
    # -- Step Name: ...
    # -- Subsystem: ...
    # -- Database: ...
    # -- ============================================
    #
    # {actual SQL command}

    lines = file_content.split("\n")
    sql_start_index = 0
    header_end_marker = "-- ============================================"

    for i, line in enumerate(lines):
        if line.strip() == header_end_marker:
            sql_start_index = i + 1
            break

    # Get the SQL command (everything after the header, trimmed)
    sql_command = "\n".join(lines[sql_start_index:]).strip()

    if not sql_command:
        return format_result({"success": False, "error": "SQL file is empty (no command found after header)"})

    # Find the actual job name in the database (handle sanitized directory names)
    # First, try to find job by looking at job_info.json in the same directory
    job_info_file = file_path_obj.parent / "job_info.json"
    actual_job_name = None

    if job_info_file.exists():
        try:
            job_info = json.loads(job_info_file.read_text(encoding="utf-8"))
            actual_job_name = job_info.get("job_name")
        except (json.JSONDecodeError, KeyError):
            pass

    if not actual_job_name:
        # Fall back to using directory name (may not match if job name was sanitized)
        actual_job_name = job_dir_name.replace("_", " ")  # Try basic unsanitization

    # Verify the job and step exist in the database
    verify_query = """
        SELECT
            j.job_id,
            j.name as job_name,
            js.step_id,
            js.step_name,
            js.subsystem,
            js.database_name
        FROM msdb.dbo.sysjobs j
        INNER JOIN msdb.dbo.sysjobsteps js ON j.job_id = js.job_id
        WHERE j.name = ? AND js.step_id = ?
    """

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(verify_query, (actual_job_name, step_id))
        step_info = row_to_dict(cursor)
    finally:
        conn.close()

    if not step_info:
        return format_result(
            {"success": False, "error": f"Job step not found: job_name='{actual_job_name}', step_id={step_id}"}
        )

    # Validate SQL syntax by attempting to parse it (basic check)
    validation_result = validate_sql_syntax(sql_command)
    if not validation_result["valid"]:
        return format_result(
            {
                "success": False,
                "error": f"SQL validation failed: {validation_result['error']}",
                "sql_preview": sql_command[:500] + ("..." if len(sql_command) > 500 else ""),
            }
        )

    # Check readonly mode before executing write operation
    if READONLY_MODE:
        return format_result({
            "success": False,
            "error": "Write operations are disabled in read-only mode. Set MSSQL_READONLY=false to enable write operations."
        })

    # Update the job step using sp_update_jobstep
    update_query = """
        EXEC msdb.dbo.sp_update_jobstep
            @job_name = ?,
            @step_id = ?,
            @command = ?
    """

    try:
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(update_query, (actual_job_name, step_id, sql_command))
            conn.commit()
        finally:
            conn.close()

        return format_result(
            {
                "success": True,
                "message": "Successfully updated job step",
                "job_name": actual_job_name,
                "step_id": step_id,
                "step_name": step_info["step_name"],
                "sql_preview": sql_command[:200] + ("..." if len(sql_command) > 200 else ""),
            }
        )

    except Exception as e:
        return format_result(
            {
                "success": False,
                "error": f"Failed to update job step: {str(e)}",
                "job_name": actual_job_name,
                "step_id": step_id,
            }
        )


def validate_sql_syntax(sql: str) -> dict:
    """Validate SQL syntax using SET PARSEONLY.

    This performs a basic syntax check without executing the SQL.
    """
    # Basic validation - check for obviously problematic patterns
    sql_stripped = sql.strip()

    if not sql_stripped:
        return {"valid": False, "error": "SQL command is empty"}

    # Check for unbalanced quotes (basic check)
    single_quotes = sql_stripped.count("'") - sql_stripped.count("\\'") - sql_stripped.count("''") * 2
    if single_quotes % 2 != 0:
        return {"valid": False, "error": "Unbalanced single quotes detected"}

    # Try to validate using SET PARSEONLY (parses without executing)
    try:
        conn = get_connection()
        try:
            cursor = conn.cursor()
            # SET PARSEONLY ON makes SQL Server only parse the query without executing
            cursor.execute("SET PARSEONLY ON")
            try:
                cursor.execute(sql)
            except Exception as parse_error:
                return {"valid": False, "error": f"SQL syntax error: {str(parse_error)}"}
            finally:
                cursor.execute("SET PARSEONLY OFF")
        finally:
            conn.close()

        return {"valid": True, "error": None}

    except Exception as e:
        # If we can't validate, assume it's valid and let the update handle errors
        return {"valid": True, "error": None, "warning": f"Could not validate: {str(e)}"}


def get_existing_step_ids_from_folder(job_dir) -> list[int]:
    """Scan job folder for existing SQL files and extract their step_ids.

    Args:
        job_dir: Path object pointing to the job directory
    """
    import re

    step_ids = []
    for sql_file in job_dir.glob("*.sql"):
        match = re.match(r"^(\d+)_", sql_file.stem)
        if match:
            step_ids.append(int(match.group(1)))

    return sorted(step_ids)


def get_next_available_step_id(job_dir, job_name: str = None) -> int:
    """Determine the next available step_id by checking both folder and database.

    Args:
        job_dir: Path object pointing to the job directory
        job_name: Optional job name to check database for existing steps
    """

    # Get step_ids from folder
    folder_step_ids = get_existing_step_ids_from_folder(job_dir)

    # Get step_ids from database if job_name provided
    db_step_ids = []
    if job_name:
        try:
            query = """
                SELECT step_id
                FROM msdb.dbo.sysjobsteps js
                JOIN msdb.dbo.sysjobs j ON js.job_id = j.job_id
                WHERE j.name = ?
                ORDER BY step_id
            """
            conn = get_connection()
            try:
                cursor = conn.cursor()
                cursor.execute(query, (job_name,))
                db_step_ids = [row[0] for row in cursor.fetchall()]
            finally:
                conn.close()
        except Exception:
            pass

    # Combine all step_ids
    all_step_ids = set(folder_step_ids) | set(db_step_ids)

    if not all_step_ids:
        return 1

    return max(all_step_ids) + 1


def create_job_step_from_file(file_path: str, database_name: str = None, auto_rename: bool = True) -> str:
    """Create a new SQL Server Agent job step from a SQL file.

    This function:
    1. Validates and auto-renames files with incorrect format ({step_id}_{step_name}.sql)
    2. Automatically determines the next available step_id from existing files
    3. Validates SQL syntax and suggests corrections if needed
    4. Creates a new step in the SQL Server Agent job

    Args:
        file_path: Path to the SQL file (e.g., /path/to/agent_server_jobs/Job_Name/03_new_step.sql)
        database_name: Optional database name for the step (defaults to 'master')
        auto_rename: If True, automatically rename files with incorrect format

    Returns:
        JSON result with creation status
    """
    import re
    import shutil
    from pathlib import Path

    file_path_obj = Path(file_path)

    # Validate file exists
    if not file_path_obj.exists():
        return format_result({"success": False, "error": f"File not found: {file_path}"})

    job_dir = file_path_obj.parent

    # Find the actual job name from job_info.json first (needed for step_id calculation)
    job_info_file = job_dir / "job_info.json"
    actual_job_name = None

    if job_info_file.exists():
        try:
            job_info = json.loads(job_info_file.read_text(encoding="utf-8"))
            actual_job_name = job_info.get("job_name")
        except (json.JSONDecodeError, KeyError):
            pass

    if not actual_job_name:
        return format_result(
            {
                "success": False,
                "error": f"Could not find job_info.json in {job_dir}. Cannot determine the actual job name.",
                "suggestion": {
                    "action": "create_job_info",
                    "message": "Please ensure job_info.json exists in the job directory with the 'job_name' field",
                },
            }
        )

    # Check file extension - if not .sql, rename it
    if file_path_obj.suffix.lower() != ".sql":
        if auto_rename:
            new_name = file_path_obj.stem + ".sql"
            new_path = job_dir / new_name
            shutil.move(str(file_path_obj), str(new_path))
            file_path_obj = new_path
        else:
            return format_result(
                {
                    "success": False,
                    "error": "File must have .sql extension",
                    "suggestion": {
                        "action": "rename_file",
                        "current_name": file_path_obj.name,
                        "suggested_name": file_path_obj.stem + ".sql",
                    },
                }
            )

    # Extract and validate filename format
    filename = file_path_obj.stem  # e.g., "03_new_step"
    match = re.match(r"^(\d+)_(.+)$", filename)

    if not match:
        # Filename doesn't match format - need to rename
        # Extract step name from filename
        # Remove any leading numbers and clean up
        step_name = re.sub(r"^\d+[\s_-]*", "", filename).strip()
        if not step_name:
            step_name = filename

        # Sanitize step name for filename
        step_name_sanitized = re.sub(r'[<>:"/\\|?*]+', "_", step_name)
        step_name_sanitized = re.sub(r"[\s]+", "_", step_name_sanitized)
        step_name_sanitized = step_name_sanitized.strip("_")

        if not step_name_sanitized:
            step_name_sanitized = "new_step"

        # Get existing step_ids from folder
        existing_step_ids = get_existing_step_ids_from_folder(job_dir)

        # Determine next available step_id
        next_step_id = get_next_available_step_id(job_dir, actual_job_name)

        # Create new filename
        new_filename = f"{next_step_id:02d}_{step_name_sanitized}.sql"
        new_path = job_dir / new_filename

        # Check if new path already exists
        if new_path.exists() and new_path != file_path_obj:
            # Find another available step_id
            while new_path.exists():
                next_step_id += 1
                new_filename = f"{next_step_id:02d}_{step_name_sanitized}.sql"
                new_path = job_dir / new_filename

        if auto_rename:
            # Rename the file
            shutil.move(str(file_path_obj), str(new_path))
            file_path_obj = new_path
            filename = file_path_obj.stem

            # Re-match after rename
            match = re.match(r"^(\d+)_(.+)$", filename)
        else:
            return format_result(
                {
                    "success": False,
                    "error": "Invalid filename format. Expected: {step_id}_{step_name}.sql",
                    "current_file": str(file_path_obj),
                    "existing_steps_in_folder": existing_step_ids,
                    "suggestion": {
                        "action": "rename_file",
                        "current_name": file_path_obj.name,
                        "suggested_name": new_filename,
                        "suggested_step_id": next_step_id,
                        "detected_step_name": step_name_sanitized,
                        "message": f"Rename to: {new_filename}",
                    },
                }
            )

    step_id = int(match.group(1))
    step_name_from_file = match.group(2).replace("_", " ")  # Convert underscores back to spaces

    # Verify the job exists in the database
    verify_job_query = "SELECT job_id, name FROM msdb.dbo.sysjobs WHERE name = ?"

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(verify_job_query, (actual_job_name,))
        job_info_db = row_to_dict(cursor)
    finally:
        conn.close()

    if not job_info_db:
        return format_result({"success": False, "error": f"Job not found in database: '{actual_job_name}'"})

    # Check if step_id already exists in database
    check_step_query = """
        SELECT step_id, step_name
        FROM msdb.dbo.sysjobsteps js
        JOIN msdb.dbo.sysjobs j ON js.job_id = j.job_id
        WHERE j.name = ? AND js.step_id = ?
    """

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(check_step_query, (actual_job_name, step_id))
        existing_step = row_to_dict(cursor)
    finally:
        conn.close()

    if existing_step:
        # Step already exists - suggest using update or different step_id
        next_available = get_next_available_step_id(job_dir, actual_job_name)
        return format_result(
            {
                "success": False,
                "error": f"Step ID {step_id} already exists in job '{actual_job_name}'",
                "existing_step": {"step_id": existing_step["step_id"], "step_name": existing_step["step_name"]},
                "suggestion": {
                    "action": "use_different_step_id_or_update",
                    "next_available_step_id": next_available,
                    "message": f"Use step_id {next_available} instead, or use 'update_job_step_from_file' to modify the existing step",
                },
            }
        )

    # Read the SQL file content
    file_content = file_path_obj.read_text(encoding="utf-8")

    # Check if file has metadata header
    lines = file_content.split("\n")
    sql_start_index = 0
    header_end_marker = "-- ============================================"

    for i, line in enumerate(lines):
        if line.strip() == header_end_marker:
            sql_start_index = i + 1
            break

    # Get the SQL command
    sql_command = "\n".join(lines[sql_start_index:]).strip() if sql_start_index > 0 else file_content.strip()

    if not sql_command:
        return format_result(
            {
                "success": False,
                "error": "SQL file is empty or contains no valid SQL command",
                "suggestion": {"action": "add_sql_content", "message": "Please add SQL commands to the file"},
            }
        )

    # Validate SQL syntax
    validation_result = validate_sql_syntax(sql_command)
    if not validation_result["valid"]:
        return format_result(
            {
                "success": False,
                "error": f"SQL validation failed: {validation_result['error']}",
                "sql_preview": sql_command[:500] + ("..." if len(sql_command) > 500 else ""),
                "suggestion": {
                    "action": "fix_sql_syntax",
                    "message": "Please fix the SQL syntax errors in the file",
                    "error_details": validation_result["error"],
                },
            }
        )

    # Determine database name
    db_name = database_name or "master"

    # Get the current max step_id to determine on_success_action
    max_step_query = """
        SELECT MAX(step_id) as max_step_id
        FROM msdb.dbo.sysjobsteps js
        JOIN msdb.dbo.sysjobs j ON js.job_id = j.job_id
        WHERE j.name = ?
    """

    conn = get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(max_step_query, (actual_job_name,))
        max_step_result = row_to_dict(cursor)  # noqa: F841 - kept for future use
    finally:
        conn.close()

    # Determine on_success_action
    # 1 = Quit with success, 3 = Go to next step
    # If this is the last step, quit with success; otherwise, go to next step
    on_success_action = 1  # Default: Quit with success (for last step)
    on_fail_action = 2  # Quit with failure

    # Check readonly mode before executing write operation
    if READONLY_MODE:
        return format_result({
            "success": False,
            "error": "Write operations are disabled in read-only mode. Set MSSQL_READONLY=false to enable write operations."
        })

    # Create the job step using sp_add_jobstep
    create_step_query = """
        EXEC msdb.dbo.sp_add_jobstep
            @job_name = ?,
            @step_id = ?,
            @step_name = ?,
            @subsystem = N'TSQL',
            @command = ?,
            @database_name = ?,
            @on_success_action = ?,
            @on_fail_action = ?,
            @retry_attempts = 0,
            @retry_interval = 0
    """

    try:
        conn = get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                create_step_query,
                (
                    actual_job_name,
                    step_id,
                    step_name_from_file,
                    sql_command,
                    db_name,
                    on_success_action,
                    on_fail_action,
                ),
            )
            conn.commit()
        finally:
            conn.close()

        # Update the file with proper header
        updated_content = f"""-- Job: {actual_job_name}
-- Step ID: {step_id}
-- Step Name: {step_name_from_file}
-- Subsystem: TSQL
-- Database: {db_name}
-- ============================================

{sql_command}
"""
        file_path_obj.write_text(updated_content, encoding="utf-8")

        return format_result(
            {
                "success": True,
                "message": "Successfully created new job step",
                "job_name": actual_job_name,
                "step_id": step_id,
                "step_name": step_name_from_file,
                "database_name": db_name,
                "sql_preview": sql_command[:200] + ("..." if len(sql_command) > 200 else ""),
                "note": "File has been updated with proper metadata header",
            }
        )

    except Exception as e:
        return format_result(
            {
                "success": False,
                "error": f"Failed to create job step: {str(e)}",
                "job_name": actual_job_name,
                "step_id": step_id,
            }
        )


# Define available tools
TOOLS = [
    Tool(
        name="query",
        description="Execute a SQL query and return results. Use for SELECT statements.",
        inputSchema={
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "The SQL query to execute",
                }
            },
            "required": ["sql"],
        },
    ),
    Tool(
        name="execute",
        description="Execute a SQL statement (INSERT, UPDATE, DELETE, CREATE, etc.) and return affected rows count.",
        inputSchema={
            "type": "object",
            "properties": {
                "sql": {
                    "type": "string",
                    "description": "The SQL statement to execute",
                }
            },
            "required": ["sql"],
        },
    ),
    Tool(
        name="list_tables",
        description="List all tables in the current database",
        inputSchema={
            "type": "object",
            "properties": {
                "schema": {
                    "type": "string",
                    "description": "Schema name to filter tables (optional, defaults to all schemas)",
                }
            },
        },
    ),
    Tool(
        name="describe_table",
        description="Get the schema/structure of a specific table including columns, data types, and constraints",
        inputSchema={
            "type": "object",
            "properties": {
                "table": {
                    "type": "string",
                    "description": "The table name to describe",
                },
                "schema": {
                    "type": "string",
                    "description": "The schema name (optional, defaults to 'dbo')",
                },
            },
            "required": ["table"],
        },
    ),
    Tool(
        name="list_databases",
        description="List all databases on the SQL Server instance",
        inputSchema={
            "type": "object",
            "properties": {},
        },
    ),
    Tool(
        name="get_table_sample",
        description="Get a sample of rows from a table",
        inputSchema={
            "type": "object",
            "properties": {
                "table": {
                    "type": "string",
                    "description": "The table name",
                },
                "schema": {
                    "type": "string",
                    "description": "The schema name (optional, defaults to 'dbo')",
                },
                "limit": {
                    "type": "number",
                    "description": "Number of rows to return (optional, defaults to 10)",
                },
            },
            "required": ["table"],
        },
    ),
    Tool(
        name="get_table_indexes",
        description="Get indexes defined on a table",
        inputSchema={
            "type": "object",
            "properties": {
                "table": {
                    "type": "string",
                    "description": "The table name",
                },
                "schema": {
                    "type": "string",
                    "description": "The schema name (optional, defaults to 'dbo')",
                },
            },
            "required": ["table"],
        },
    ),
    Tool(
        name="get_foreign_keys",
        description="Get foreign key relationships for a table",
        inputSchema={
            "type": "object",
            "properties": {
                "table": {
                    "type": "string",
                    "description": "The table name",
                },
                "schema": {
                    "type": "string",
                    "description": "The schema name (optional, defaults to 'dbo')",
                },
            },
            "required": ["table"],
        },
    ),
    Tool(
        name="list_procedures",
        description="List all stored procedures in the current database. Optionally include the full procedure definition (CREATE PROCEDURE code).",
        inputSchema={
            "type": "object",
            "properties": {
                "schema": {
                    "type": "string",
                    "description": "Schema name to filter procedures (optional, defaults to all schemas)",
                },
                "include_definition": {
                    "type": "boolean",
                    "description": "If true, include the full procedure definition/source code (optional, defaults to false)",
                },
            },
        },
    ),
    Tool(
        name="list_all_procedures",
        description="List all stored procedures across ALL databases on the SQL Server instance. Excludes system databases (master, tempdb, model, msdb).",
        inputSchema={
            "type": "object",
            "properties": {
                "include_definition": {
                    "type": "boolean",
                    "description": "If true, include the full procedure definition/source code (optional, defaults to false)",
                },
                "database_filter": {
                    "type": "string",
                    "description": "Filter databases by name (partial match, case-insensitive). E.g., 'material' to get procedures from materialdb.",
                },
            },
        },
    ),
    Tool(
        name="get_procedure_details",
        description="Get detailed information about a specific stored procedure including its definition",
        inputSchema={
            "type": "object",
            "properties": {
                "procedure": {
                    "type": "string",
                    "description": "The stored procedure name",
                },
                "schema": {
                    "type": "string",
                    "description": "The schema name (optional, defaults to 'dbo')",
                },
            },
            "required": ["procedure"],
        },
    ),
    Tool(
        name="get_procedure_parameters",
        description="Get parameters for a specific stored procedure",
        inputSchema={
            "type": "object",
            "properties": {
                "procedure": {
                    "type": "string",
                    "description": "The stored procedure name",
                },
                "schema": {
                    "type": "string",
                    "description": "The schema name (optional, defaults to 'dbo')",
                },
            },
            "required": ["procedure"],
        },
    ),
    Tool(
        name="export_procedures_to_files",
        description="Export all stored procedures from specified databases to SQL files. Creates directory structure: {output_dir}/{database}/{schema}/{procedure}.sql",
        inputSchema={
            "type": "object",
            "properties": {
                "output_dir": {
                    "type": "string",
                    "description": "The root output directory path where database folders will be created",
                },
                "databases": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of database names to export (optional, defaults to all user databases)",
                },
            },
            "required": ["output_dir"],
        },
    ),
    Tool(
        name="update_procedure_from_file",
        description="Update a stored procedure from an edited SQL file. Parses the file path ({root}/{database}/{schema}/{procedure}.sql) to determine which procedure to update. Automatically converts CREATE PROCEDURE to ALTER PROCEDURE.",
        inputSchema={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "The absolute path to the SQL file (e.g., /path/to/procedures/materialdb/dbo/usp_get_facility_info_data.sql)",
                }
            },
            "required": ["file_path"],
        },
    ),
    # SQL Server Agent Job tools
    Tool(
        name="list_agent_jobs",
        description="List all SQL Server Agent jobs with their basic info, status, and category",
        inputSchema={
            "type": "object",
            "properties": {},
        },
    ),
    Tool(
        name="get_job_steps",
        description="Get all steps for a specific SQL Server Agent job, including commands and flow control",
        inputSchema={
            "type": "object",
            "properties": {
                "job_name": {
                    "type": "string",
                    "description": "The name of the SQL Server Agent job",
                }
            },
            "required": ["job_name"],
        },
    ),
    Tool(
        name="get_job_details",
        description="Get detailed settings and status of a specific SQL Server Agent job, including last run info",
        inputSchema={
            "type": "object",
            "properties": {
                "job_name": {
                    "type": "string",
                    "description": "The name of the SQL Server Agent job",
                }
            },
            "required": ["job_name"],
        },
    ),
    Tool(
        name="get_job_schedules",
        description="Get schedules for a specific SQL Server Agent job",
        inputSchema={
            "type": "object",
            "properties": {
                "job_name": {
                    "type": "string",
                    "description": "The name of the SQL Server Agent job",
                }
            },
            "required": ["job_name"],
        },
    ),
    Tool(
        name="get_job_history",
        description="Get execution history for a specific SQL Server Agent job",
        inputSchema={
            "type": "object",
            "properties": {
                "job_name": {
                    "type": "string",
                    "description": "The name of the SQL Server Agent job",
                },
                "limit": {
                    "type": "number",
                    "description": "Number of history records to return (optional, defaults to 50, max 500)",
                },
            },
            "required": ["job_name"],
        },
    ),
    Tool(
        name="export_enabled_jobs_to_files",
        description="Export all enabled (non-deprecated) SQL Server Agent jobs and their steps to SQL files. Creates a directory for each job and saves each step as {step_id}_{step_name}.sql (e.g., 01_truncate_tables.sql)",
        inputSchema={
            "type": "object",
            "properties": {
                "output_dir": {
                    "type": "string",
                    "description": "The output directory path where job folders and SQL files will be created",
                }
            },
            "required": ["output_dir"],
        },
    ),
    Tool(
        name="update_job_step_from_file",
        description="Update a SQL Server Agent job step from an edited SQL file. Parses the file path to extract job name and step ID, validates the SQL syntax, and updates the step in MSSQL server. The file should be in format {step_id}_{step_name}.sql inside a job directory.",
        inputSchema={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "The absolute path to the SQL file (e.g., /path/to/agent_server_jobs/Job_Name/02_step_name.sql)",
                }
            },
            "required": ["file_path"],
        },
    ),
    Tool(
        name="create_job_step_from_file",
        description="Create a new SQL Server Agent job step from a SQL file. Automatically renames files with incorrect format to {step_id}_{step_name}.sql, determines the next available step_id from existing files in the folder, validates SQL syntax, and creates the step in MSSQL server.",
        inputSchema={
            "type": "object",
            "properties": {
                "file_path": {
                    "type": "string",
                    "description": "The absolute path to the new SQL file (e.g., /path/to/agent_server_jobs/Job_Name/my_new_step.sql)",
                },
                "database_name": {
                    "type": "string",
                    "description": "The database name for the step to run against (optional, defaults to 'master')",
                },
                "auto_rename": {
                    "type": "boolean",
                    "description": "If true, automatically rename files with incorrect format (default: true)",
                },
            },
            "required": ["file_path"],
        },
    ),
]


# Create and configure the MCP server
server = Server("mssql-mcp-server")


@server.list_tools()
async def list_tools() -> list[Tool]:
    """Return the list of available tools."""
    return TOOLS


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool execution requests."""
    try:
        if name == "query":
            result = execute_query(arguments["sql"])
        elif name == "execute":
            result = execute_statement(arguments["sql"])
        elif name == "list_tables":
            result = list_tables(arguments.get("schema"))
        elif name == "describe_table":
            result = describe_table(
                arguments["table"],
                arguments.get("schema", "dbo"),
            )
        elif name == "list_databases":
            result = list_databases()
        elif name == "get_table_sample":
            result = get_table_sample(
                arguments["table"],
                arguments.get("schema", "dbo"),
                arguments.get("limit", 10),
            )
        elif name == "get_table_indexes":
            result = get_table_indexes(
                arguments["table"],
                arguments.get("schema", "dbo"),
            )
        elif name == "get_foreign_keys":
            result = get_foreign_keys(
                arguments["table"],
                arguments.get("schema", "dbo"),
            )
        elif name == "list_procedures":
            result = list_procedures(
                arguments.get("schema"),
                arguments.get("include_definition", False),
            )
        elif name == "list_all_procedures":
            result = list_all_procedures(
                arguments.get("include_definition", False),
                arguments.get("database_filter"),
            )
        elif name == "get_procedure_details":
            result = get_procedure_details(
                arguments["procedure"],
                arguments.get("schema", "dbo"),
            )
        elif name == "get_procedure_parameters":
            result = get_procedure_parameters(
                arguments["procedure"],
                arguments.get("schema", "dbo"),
            )
        elif name == "export_procedures_to_files":
            result = export_procedures_to_files(
                arguments["output_dir"],
                arguments.get("databases"),
            )
        elif name == "update_procedure_from_file":
            result = update_procedure_from_file(arguments["file_path"])
        # SQL Server Agent Job tools
        elif name == "list_agent_jobs":
            result = list_agent_jobs()
        elif name == "get_job_steps":
            result = get_job_steps(arguments["job_name"])
        elif name == "get_job_details":
            result = get_job_details(arguments["job_name"])
        elif name == "get_job_schedules":
            result = get_job_schedules(arguments["job_name"])
        elif name == "get_job_history":
            result = get_job_history(
                arguments["job_name"],
                arguments.get("limit", 50),
            )
        elif name == "export_enabled_jobs_to_files":
            result = export_enabled_jobs_to_files(arguments["output_dir"])
        elif name == "update_job_step_from_file":
            result = update_job_step_from_file(arguments["file_path"])
        elif name == "create_job_step_from_file":
            result = create_job_step_from_file(
                arguments["file_path"], arguments.get("database_name"), arguments.get("auto_rename", True)
            )
        else:
            raise ValueError(f"Unknown tool: {name}")

        return [TextContent(type="text", text=result)]

    except Exception as e:
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def main():
    """Run the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
