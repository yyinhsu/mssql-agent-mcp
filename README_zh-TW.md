# MSSQL Agent MCP

[![PyPI version](https://badge.fury.io/py/mssql-agent-mcp.svg)](https://badge.fury.io/py/mssql-agent-mcp)
[![Python](https://img.shields.io/pypi/pyversions/mssql-agent-mcp.svg)](https://pypi.org/project/mssql-agent-mcp/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

一個 Model Context Protocol (MCP) 伺服器，提供與 Microsoft SQL Server 資料庫互動及管理 SQL Server Agent 作業的工具。
不只有基本的資料庫查詢功能，還支援將預存程序和 SQL Server Agent 作業以程式碼方式管理，使用者能夠輕鬆地匯出、編輯和更新這些物件，也能將它們納入版本控制系統。

## 功能特色

此 MCP 伺服器提供以下工具：

### 資料庫工具

| 工具 | 說明 |
|------|------|
| `query` | 執行 SELECT 查詢並回傳結果 |
| `execute` | 執行 INSERT、UPDATE、DELETE、CREATE 等語句 |
| `list_tables` | 列出資料庫中所有資料表 |
| `describe_table` | 取得資料表結構，包含欄位、型別和約束條件 |
| `list_databases` | 列出伺服器上所有資料庫 |
| `get_table_sample` | 取得資料表的範例資料列 |
| `get_table_indexes` | 取得資料表上定義的索引 |
| `get_foreign_keys` | 取得外鍵關聯 |

### 預存程序工具

| 工具 | 說明 |
|------|------|
| `list_procedures` | 列出目前資料庫中所有預存程序（可選擇包含定義） |
| `list_all_procedures` | 列出伺服器上所有資料庫的預存程序 |
| `get_procedure_details` | 取得預存程序的詳細資訊，包含完整定義 |
| `get_procedure_parameters` | 取得特定預存程序的參數 |
| `export_procedures_to_files` | 匯出預存程序至 SQL 檔案，目錄結構：`{db}/{schema}/{procedure}.sql` |
| `update_procedure_from_file` | 從編輯過的 SQL 檔案更新預存程序 |

### SQL Server Agent 作業工具

| 工具 | 說明 |
|------|------|
| `list_agent_jobs` | 列出所有 SQL Server Agent 作業及其狀態和類別 |
| `get_job_steps` | 取得特定作業的所有步驟，包含命令和流程控制 |
| `get_job_details` | 取得作業的詳細設定和最後執行資訊 |
| `get_job_schedules` | 取得作業的排程設定 |
| `get_job_history` | 取得作業的執行歷史記錄 |
| `export_enabled_jobs_to_files` | 匯出所有啟用的作業和步驟至 SQL 檔案 |
| `update_job_step_from_file` | 從編輯過的 SQL 檔案更新現有作業步驟 |
| `create_job_step_from_file` | 從 SQL 檔案建立新的作業步驟（自動重新命名格式不正確的檔案） |


## 🌟 與眾不同之處

市面上有許多 MSSQL MCP 伺服器，但本專案提供其他工具**沒有的獨特功能**：

| 功能 | 說明 | 重要性 |
|------|------|--------|
| **SQL Server Agent 作業管理** | 完整的 Agent 作業、步驟和排程 CRUD 操作 | 大多數 MCP 伺服器只處理資料庫查詢，本工具讓您管理整個自動化基礎架構 |
| **作業即程式碼工作流程** | 匯出啟用的作業至檔案、本機編輯、推送變更回伺服器 | 為您的 SQL Agent 作業啟用 Git 版本控制 - 追蹤變更、審查 PR、輕鬆回滾 |
| **預存程序即程式碼** | 匯出/匯入預存程序並保留中繼資料 | 以適當的目錄結構像管理應用程式程式碼一樣管理預存程序 |
| **智慧檔案命名** | 自動重新命名檔案為 `{step_id}_{step_name}.sql` 格式 | 建立新作業步驟時防止衝突並維持一致性 |
| **語法驗證** | 在套用變更前使用 `SET PARSEONLY` 檢查 | 在錯誤破壞生產環境作業之前先行捕捉 SQL 錯誤 |
| **中繼資料標頭** | 在檔案註解中保留作業/程序的中繼資料 | 永遠不會遺失建立或修改時間等上下文資訊 |
| **使用 FastMCP 建構** | 現代化、基於裝飾器的工具定義 | 更簡潔的程式碼、自動 schema 產生、更好的可維護性 |

### 與其他 MSSQL MCP 伺服器的比較

| 功能 | 本伺服器 | 其他伺服器 |
|------|:--------:|:----------:|
| 基本查詢 (SELECT, INSERT, UPDATE) | ✅ | ✅ |
| 結構描述檢查 | ✅ | ✅ |
| SQL Server Agent 作業列表 | ✅ | ❌ |
| 作業步驟管理 | ✅ | ❌ |
| 作業排程檢視 | ✅ | ❌ |
| 匯出作業至檔案 | ✅ | ❌ |
| 從檔案更新作業 | ✅ | ❌ |
| 預存程序匯出/匯入 | ✅ | ❌ |
| 語法預先驗證 | ✅ | ❌ |
| FastMCP 框架 | ✅ | ❌ |


## 預存程序管理

此 MCP 伺服器提供完整的工作流程，將預存程序以程式碼方式管理：

### 1. 匯出預存程序至檔案

將指定資料庫的所有預存程序匯出至目錄結構：

```
使用 export_procedures_to_files，設定 output_dir: "/path/to/procedures"
可選擇指定 databases: ["materialdb", "salesdb"]
```

這會建立以下結構：
```
procedures/
├── materialdb/
│   ├── dbo/
│   │   ├── usp_get_facility_info_data.sql
│   │   ├── usp_update_inventory.sql
│   │   └── usp_process_orders.sql
│   └── reporting/
│       └── usp_generate_report.sql
├── salesdb/
│   └── dbo/
│       └── usp_calculate_totals.sql
└── ...
```

**SQL 檔案** 包含：
- 中繼資料標頭（資料庫、結構描述、程序名稱、建立/修改日期）
- 完整的程序定義（CREATE PROCEDURE 語句）

### 2. 編輯並更新預存程序

編輯 SQL 檔案後，將變更推送至 SQL Server：

```
使用 update_procedure_from_file，設定 file_path: "/path/to/procedures/materialdb/dbo/usp_get_facility_info_data.sql"
```

此工具會：
1. 解析檔案路徑以擷取資料庫、結構描述和程序名稱
2. 若存在標頭註解，也會讀取其中的中繼資料
3. 自動將 `CREATE PROCEDURE` 轉換為 `ALTER PROCEDURE`
4. 在更新前驗證程序是否存在
5. 執行 ALTER 語句以更新程序

### 預存程序檔案範例

```sql
-- Database: materialdb
-- Schema: dbo
-- Procedure: usp_get_facility_info_data
-- Created: 2026-01-05 10:30:00
-- Modified: 2026-01-26 14:22:00
-- ============================================

CREATE PROCEDURE [dbo].[usp_get_facility_info_data]
AS
BEGIN
    -- 您的程序邏輯
    SELECT * FROM facility_info
END
```

## SQL Server Agent 作業管理

此 MCP 伺服器提供完整的工作流程，將 SQL Server Agent 作業以程式碼方式管理：

### 1. 匯出作業至檔案

將所有啟用（非棄用）的作業匯出至目錄結構：

```
使用 export_enabled_jobs_to_files，設定 output_dir: "/path/to/agent_server_jobs"
```

這會建立以下結構：
```
agent_server_jobs/
├── Job_Name_1/
│   ├── job_info.json          # 作業中繼資料（排程、說明等）
│   ├── 01_first_step.sql      # 步驟 1 的 SQL 命令
│   ├── 02_second_step.sql     # 步驟 2 的 SQL 命令
│   └── 03_third_step.sql      # 步驟 3 的 SQL 命令
├── Job_Name_2/
│   ├── job_info.json
│   ├── 01_step_one.sql
│   └── 02_step_two.sql
└── ...
```

**job_info.json** 包含：
- 作業 ID、名稱和說明
- 啟用狀態和類別
- 擁有者和通知設定
- 排程設定（頻率、間隔、啟用時間）
- 建立和修改日期

**SQL 檔案** 包含：
- 中繼資料標頭，含作業名稱、步驟 ID、步驟名稱、子系統和資料庫
- 實際的 SQL 命令

### 2. 編輯現有作業步驟

編輯 SQL 檔案後，將變更推送至 SQL Server：

```
使用 update_job_step_from_file，設定 file_path: "/path/to/agent_server_jobs/Job_Name/02_step_name.sql"
```

此工具會：
1. 解析檔案路徑以擷取作業名稱和步驟 ID
2. 讀取 SQL 內容（略過中繼資料標頭）
3. 使用 `SET PARSEONLY` 驗證 SQL 語法
4. 使用 `sp_update_jobstep` 更新 SQL Server 中的作業步驟

### 3. 建立新作業步驟

透過在作業目錄中新增 SQL 檔案來建立新步驟：

```
使用 create_job_step_from_file，設定 file_path: "/path/to/agent_server_jobs/Job_Name/my_new_step.sql"
```

此工具會自動：
1. **驗證/重新命名檔案** - 如果檔案名稱不符合 `{step_id}_{step_name}.sql` 格式，它會：
   - 掃描資料夾中現有的 SQL 檔案以找出已使用的步驟 ID
   - 查詢資料庫中現有的步驟 ID
   - 決定下一個可用的步驟 ID
   - 重新命名檔案（例如 `my_new_step.sql` → `03_my_new_step.sql`）

2. **驗證 SQL 語法** - 在建立步驟前檢查語法錯誤

3. **建立步驟** - 使用 `sp_add_jobstep` 在 SQL Server 中建立步驟

4. **更新檔案** - 為 SQL 檔案新增適當的中繼資料標頭

**參數：**
- `file_path`（必要）：SQL 檔案的路徑
- `database_name`（選用）：步驟執行的目標資料庫（預設為 'master'）
- `auto_rename`（選用）：自動重新命名格式不正確的檔案（預設為 true）

### 檔案命名格式

SQL 檔案必須遵循以下命名規則：
```
{step_id}_{step_name}.sql
```

範例：
- `01_truncate_tables.sql`
- `02_load_data.sql`
- `03_update_statistics.sql`
- `10_cleanup.sql`

step_id 決定作業中的執行順序。

## 前置需求

### ODBC 驅動程式安裝

此套件需要 Microsoft ODBC Driver for SQL Server。根據您的作業系統安裝：

**macOS:**
```bash
brew install unixodbc
brew tap microsoft/mssql-release https://github.com/Microsoft/homebrew-mssql-release
brew install msodbcsql18 mssql-tools18
```

**Ubuntu/Debian:**
```bash
curl https://packages.microsoft.com/keys/microsoft.asc | sudo apt-key add -
curl https://packages.microsoft.com/config/ubuntu/$(lsb_release -rs)/prod.list | sudo tee /etc/apt/sources.list.d/mssql-release.list
sudo apt-get update
sudo ACCEPT_EULA=Y apt-get install -y msodbcsql18 mssql-tools18
```

**Windows:**
從 [Microsoft ODBC Driver for SQL Server](https://docs.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server) 下載並安裝

## 套件需求

### Python 版本

- **需求**：Python **>=3.10**

### 核心相依套件

| 套件 | 版本 | 用途 |
|------|------|------|
| `fastmcp` | >=2.0.0 | 高階 MCP 框架，自動產生 JSON schema |
| `pyodbc` | >=5.0.0 | SQL Server 的 ODBC 資料庫連接 |
| `sqlparse` | >=0.5.0 | SQL 解析與格式化 |

> **備註**：此專案使用 [FastMCP](https://github.com/jlowin/fastmcp) 以獲得更簡潔、更易維護的程式碼。FastMCP 從 Python 型別提示自動產生 JSON schema，並提供裝飾器風格的工具定義。

### 選用相依套件

#### Azure 整合 (`[azure]`)
| 套件 | 版本 | 用途 |
|------|------|------|
| `azure-identity` | >=1.15.0 | Azure Active Directory 驗證 |

#### 開發用 (`[dev]`)
| 套件 | 版本 | 用途 |
|------|------|------|
| `ruff` | >=0.4.0 | 程式碼檢查與格式化 |

### 建置系統

- 使用 **hatchling** 作為建置後端

## 安裝

此套件已發布於 [PyPI](https://pypi.org/project/mssql-agent-mcp/)。

### 使用 pip（推薦）

```bash
pip install mssql-agent-mcp
```

### 包含 Azure AD 驗證支援

```bash
pip install mssql-agent-mcp[azure]
```

### 使用 uvx（無需安裝）

```bash
uvx mssql-agent-mcp
```

### 開發安裝

```bash
git clone https://github.com/yyinhsu/mssql-agent-mcp.git
cd mssql-agent-mcp
pip install -e .
```

## 安全設定

### 唯讀模式（預設）

預設情況下，**寫入操作已停用** 以確保安全。伺服器以唯讀模式執行，以防止意外的資料修改。

```env
# 預設：啟用唯讀模式（適合探索資料）
MSSQL_READONLY=true
```

**要啟用寫入操作**（`execute`、`update_procedure_from_file`、`create_job_step_from_file` 等工具需要）：

```env
# 啟用寫入操作（請謹慎使用）
MSSQL_READONLY=false
```

### 細粒度權限控制

當 `MSSQL_READONLY=false` 時，您可以使用以下環境變數進一步控制允許的操作：

| 變數 | 預設值 | 控制範圍 |
|------|--------|----------|
| `MSSQL_ALLOW_INSERT` | `true` | INSERT、MERGE 語句 |
| `MSSQL_ALLOW_UPDATE` | `true` | UPDATE 語句 |
| `MSSQL_ALLOW_DELETE` | `true` | DELETE、TRUNCATE 語句 |
| `MSSQL_ALLOW_DDL` | `true` | CREATE、ALTER、DROP、GRANT、REVOKE、DENY |
| `MSSQL_ALLOW_EXEC` | `true` | EXEC、EXECUTE（也控制作業步驟更新） |

**範例：僅允許 SELECT 和 INSERT：**
```env
MSSQL_READONLY=false
MSSQL_ALLOW_INSERT=true
MSSQL_ALLOW_UPDATE=false
MSSQL_ALLOW_DELETE=false
MSSQL_ALLOW_DDL=false
MSSQL_ALLOW_EXEC=false
```

**範例：允許資料修改但阻止結構變更：**
```env
MSSQL_READONLY=false
MSSQL_ALLOW_INSERT=true
MSSQL_ALLOW_UPDATE=true
MSSQL_ALLOW_DELETE=true
MSSQL_ALLOW_DDL=false
MSSQL_ALLOW_EXEC=false
```

> **注意**：這些細粒度設定僅在 `MSSQL_READONLY=false` 時生效。當 `MSSQL_READONLY=true` 時，無論其他設定為何，所有寫入操作都會被封鎖。

### 環境變數

| 變數 | 預設值 | 說明 |
|------|--------|------|
| `MSSQL_SERVER` | `localhost` | SQL Server 主機名稱或 IP |
| `MSSQL_DATABASE` | `master` | 預設資料庫 |
| `MSSQL_USER` | *（空）* | SQL Server 使用者名稱（用於 SQL 驗證） |
| `MSSQL_PASSWORD` | *（空）* | SQL Server 密碼（用於 SQL 驗證） |
| `MSSQL_PORT` | `1433` | SQL Server 連接埠 |
| `MSSQL_DRIVER` | `ODBC Driver 18 for SQL Server` | ODBC 驅動程式名稱 |
| `MSSQL_ENCRYPT` | `yes` | 連線加密（`yes`/`no`） |
| `MSSQL_TRUST_SERVER_CERTIFICATE` | `no` | 信任自簽憑證（`yes`/`no`） |
| `MSSQL_AUTH_MODE` | `sql` | 驗證模式：`sql`、`windows` 或 `azure` |
| `MSSQL_READONLY` | `true` | 封鎖所有寫入操作（`true`/`false`） |
| `MSSQL_ALLOW_INSERT` | `true` | 允許 INSERT/MERGE（非唯讀時） |
| `MSSQL_ALLOW_UPDATE` | `true` | 允許 UPDATE（非唯讀時） |
| `MSSQL_ALLOW_DELETE` | `true` | 允許 DELETE/TRUNCATE（非唯讀時） |
| `MSSQL_ALLOW_DDL` | `true` | 允許 DDL 操作（非唯讀時） |
| `MSSQL_ALLOW_EXEC` | `true` | 允許 EXEC/EXECUTE（非唯讀時） | |

### 驗證模式

**SQL Server 驗證（預設）：**
```env
MSSQL_AUTH_MODE=sql
MSSQL_USER=your_username
MSSQL_PASSWORD=your_password
```

**Windows 驗證（整合式安全性）：**
```env
MSSQL_AUTH_MODE=windows
# 不需要使用者名稱/密碼 - 使用目前的 Windows 認證
```

**Azure AD 驗證：**
```bash
# 安裝包含 Azure 支援
pip install mssql-agent-mcp[azure]
```
```env
MSSQL_AUTH_MODE=azure
# 使用 DefaultAzureCredential - 支援受控識別、Azure CLI 等
```

### 雲端連線（Azure SQL）

對於 Azure SQL Database，需要加密連線：

```env
MSSQL_SERVER=your-server.database.windows.net
MSSQL_ENCRYPT=yes
MSSQL_TRUST_SERVER_CERTIFICATE=no
```

## 設定

設定您的資料庫連線：

```env
MSSQL_SERVER=localhost
MSSQL_DATABASE=your_database
MSSQL_USER=your_username
MSSQL_PASSWORD=your_password
MSSQL_PORT=1433
MSSQL_READONLY=false  # 如需寫入操作請啟用
```

## 在 Claude Desktop 中使用

新增至您的 Claude Desktop 設定檔：

**macOS**: `~/Library/Application Support/Claude/claude_desktop_config.json`
**Windows**: `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "mssql": {
      "command": "mssql-agent-mcp",
      "env": {
        "MSSQL_SERVER": "localhost",
        "MSSQL_DATABASE": "your_database",
        "MSSQL_USER": "your_username",
        "MSSQL_PASSWORD": "your_password"
      }
    }
  }
}
```

或使用 uvx（無需安裝）：

```json
{
  "mcpServers": {
    "mssql": {
      "command": "uvx",
      "args": ["mssql-agent-mcp"],
      "env": {
        "MSSQL_SERVER": "localhost",
        "MSSQL_DATABASE": "your_database",
        "MSSQL_USER": "your_username",
        "MSSQL_PASSWORD": "your_password"
      }
    }
  }
}
```

## 在 VS Code 中使用

新增至您的 VS Code MCP 設定（`.vscode/mcp.json`）：

```json
{
  "servers": {
    "mssql": {
      "command": "mssql-agent-mcp",
      "env": {
        "MSSQL_SERVER": "localhost",
        "MSSQL_DATABASE": "your_database",
        "MSSQL_USER": "your_username",
        "MSSQL_PASSWORD": "your_password"
      }
    }
  }
}
```

或使用 uvx：

```json
{
  "servers": {
    "mssql": {
      "command": "uvx",
      "args": ["mssql-agent-mcp"],
      "env": {
        "MSSQL_SERVER": "localhost",
        "MSSQL_DATABASE": "your_database",
        "MSSQL_USER": "your_username",
        "MSSQL_PASSWORD": "your_password"
      }
    }
  }
}
```

## 工具使用範例

### 資料庫操作

#### 查詢資料
```
使用 query 工具：SELECT TOP 10 * FROM Customers
```

#### 列出資料表
```
使用 list_tables 工具查看資料庫中所有資料表
```

#### 描述資料表結構
```
使用 describe_table 工具，設定 table: "Customers" 以查看其結構
```

#### 執行語句
```
使用 execute 工具：INSERT INTO Customers (Name) VALUES ('John Doe')
```

### 預存程序操作

#### 列出目前資料庫中的所有預存程序
```
使用 list_procedures 查看所有預存程序
可選擇設定 include_definition: true 以包含完整程序碼
```

#### 列出所有資料庫的預存程序
```
使用 list_all_procedures 查看所有資料庫的預存程序
可選擇設定 database_filter: "material" 來過濾資料庫名稱
```

#### 匯出預存程序至檔案
```
使用 export_procedures_to_files，設定 output_dir: "/home/user/procedures"
可選擇指定 databases: ["materialdb", "salesdb"]
```

#### 編輯後更新預存程序
```
使用 update_procedure_from_file，設定 file_path: "/home/user/procedures/materialdb/dbo/usp_get_data.sql"
```

### SQL Server Agent 作業操作

#### 列出所有 Agent 作業
```
使用 list_agent_jobs 查看所有作業及其狀態
```

#### 匯出作業至檔案
```
使用 export_enabled_jobs_to_files，設定 output_dir: "/home/user/agent_jobs"
```

#### 編輯後更新現有步驟
```
使用 update_job_step_from_file，設定 file_path: "/home/user/agent_jobs/Daily_Backup/02_backup_database.sql"
```

#### 建立新步驟（檔案將自動重新命名）
```
# 建立檔案：/home/user/agent_jobs/Daily_Backup/new_cleanup_step.sql
# 內容為：DELETE FROM TempTable WHERE CreatedDate < DATEADD(day, -7, GETDATE())

使用 create_job_step_from_file，設定 file_path: "/home/user/agent_jobs/Daily_Backup/new_cleanup_step.sql"

# 結果：檔案重新命名為 "03_new_cleanup_step.sql" 並在 SQL Server 中建立步驟
```

## 開發

```bash
# 以開發模式安裝
pip install -e .

# 直接執行伺服器
python -m mssql_mcp.server
```

## 系統需求

- Python 3.10+
- Microsoft SQL Server（任何支援的版本）

## 授權

MIT
