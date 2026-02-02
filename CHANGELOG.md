# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-02-02

### Added
- Initial release
- Database tools: query, execute, list_tables, describe_table, list_databases, get_table_sample, get_table_indexes, get_foreign_keys
- Stored procedure tools: list_procedures, list_all_procedures, get_procedure_details, get_procedure_parameters, export_procedures_to_files, update_procedure_from_file
- SQL Server Agent job tools: list_agent_jobs, get_job_steps, get_job_details, get_job_schedules, get_job_history, export_enabled_jobs_to_files, update_job_step_from_file, create_job_step_from_file
- Jobs-as-code workflow with Git-friendly file export
- Stored procedures-as-code with metadata preservation
- SQL syntax validation using SET PARSEONLY
- Smart file naming with auto-rename capability
