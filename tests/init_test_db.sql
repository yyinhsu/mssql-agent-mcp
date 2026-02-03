-- ============================================
-- Test Database Initialization Script
-- For mssql_db_mcp integration tests
-- ============================================

USE master;
GO

-- Create test database if not exists
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'TestDB')
BEGIN
    CREATE DATABASE TestDB;
END
GO

USE TestDB;
GO

-- ============================================
-- Create sample tables
-- ============================================

-- Products table
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Products]') AND type in (N'U'))
BEGIN
    CREATE TABLE dbo.Products (
        ProductID INT IDENTITY(1,1) PRIMARY KEY,
        ProductName NVARCHAR(100) NOT NULL,
        Category NVARCHAR(50),
        Price DECIMAL(10, 2) NOT NULL,
        StockQuantity INT DEFAULT 0,
        CreatedAt DATETIME2 DEFAULT GETDATE(),
        UpdatedAt DATETIME2 DEFAULT GETDATE()
    );

    -- Create index on Products
    CREATE NONCLUSTERED INDEX IX_Products_Category ON dbo.Products(Category);
    CREATE NONCLUSTERED INDEX IX_Products_Price ON dbo.Products(Price);
END
GO

-- Orders table
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Orders]') AND type in (N'U'))
BEGIN
    CREATE TABLE dbo.Orders (
        OrderID INT IDENTITY(1,1) PRIMARY KEY,
        ProductID INT NOT NULL,
        Quantity INT NOT NULL,
        TotalAmount DECIMAL(10, 2) NOT NULL,
        OrderDate DATETIME2 DEFAULT GETDATE(),
        Status NVARCHAR(20) DEFAULT 'Pending',
        CONSTRAINT FK_Orders_Products FOREIGN KEY (ProductID) REFERENCES dbo.Products(ProductID)
    );

    -- Create index on Orders
    CREATE NONCLUSTERED INDEX IX_Orders_ProductID ON dbo.Orders(ProductID);
    CREATE NONCLUSTERED INDEX IX_Orders_OrderDate ON dbo.Orders(OrderDate);
END
GO

-- Customers table (for additional FK testing)
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Customers]') AND type in (N'U'))
BEGIN
    CREATE TABLE dbo.Customers (
        CustomerID INT IDENTITY(1,1) PRIMARY KEY,
        CustomerName NVARCHAR(100) NOT NULL,
        Email NVARCHAR(255),
        Phone NVARCHAR(20),
        CreatedAt DATETIME2 DEFAULT GETDATE()
    );
END
GO

-- ============================================
-- Insert sample data
-- ============================================

-- Insert sample products
IF NOT EXISTS (SELECT 1 FROM dbo.Products)
BEGIN
    INSERT INTO dbo.Products (ProductName, Category, Price, StockQuantity) VALUES
    ('Laptop Pro 15', 'Electronics', 1299.99, 50),
    ('Wireless Mouse', 'Electronics', 29.99, 200),
    ('Office Chair', 'Furniture', 249.99, 30),
    ('Standing Desk', 'Furniture', 599.99, 15),
    ('USB-C Hub', 'Electronics', 49.99, 100),
    ('Monitor 27"', 'Electronics', 399.99, 45),
    ('Keyboard Mechanical', 'Electronics', 129.99, 75),
    ('Desk Lamp', 'Furniture', 39.99, 60),
    ('Webcam HD', 'Electronics', 79.99, 90),
    ('Notebook Set', 'Office Supplies', 12.99, 500);
END
GO

-- Insert sample orders
IF NOT EXISTS (SELECT 1 FROM dbo.Orders)
BEGIN
    INSERT INTO dbo.Orders (ProductID, Quantity, TotalAmount, Status) VALUES
    (1, 2, 2599.98, 'Completed'),
    (2, 5, 149.95, 'Completed'),
    (3, 1, 249.99, 'Pending'),
    (4, 1, 599.99, 'Processing'),
    (5, 3, 149.97, 'Completed');
END
GO

-- Insert sample customers
IF NOT EXISTS (SELECT 1 FROM dbo.Customers)
BEGIN
    INSERT INTO dbo.Customers (CustomerName, Email, Phone) VALUES
    ('John Doe', 'john.doe@example.com', '555-0101'),
    ('Jane Smith', 'jane.smith@example.com', '555-0102'),
    ('Bob Johnson', 'bob.johnson@example.com', '555-0103');
END
GO

-- ============================================
-- Create stored procedures
-- ============================================

-- Procedure to get products
IF EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[usp_GetProducts]') AND type in (N'P'))
    DROP PROCEDURE dbo.usp_GetProducts;
GO

CREATE PROCEDURE dbo.usp_GetProducts
    @Category NVARCHAR(50) = NULL,
    @MinPrice DECIMAL(10, 2) = NULL,
    @MaxPrice DECIMAL(10, 2) = NULL
AS
BEGIN
    SET NOCOUNT ON;

    SELECT
        ProductID,
        ProductName,
        Category,
        Price,
        StockQuantity,
        CreatedAt,
        UpdatedAt
    FROM dbo.Products
    WHERE (@Category IS NULL OR Category = @Category)
      AND (@MinPrice IS NULL OR Price >= @MinPrice)
      AND (@MaxPrice IS NULL OR Price <= @MaxPrice)
    ORDER BY ProductName;
END
GO

-- Procedure to insert an order
IF EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[usp_InsertOrder]') AND type in (N'P'))
    DROP PROCEDURE dbo.usp_InsertOrder;
GO

CREATE PROCEDURE dbo.usp_InsertOrder
    @ProductID INT,
    @Quantity INT,
    @OrderID INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @Price DECIMAL(10, 2);
    DECLARE @TotalAmount DECIMAL(10, 2);

    -- Get product price
    SELECT @Price = Price FROM dbo.Products WHERE ProductID = @ProductID;

    IF @Price IS NULL
    BEGIN
        RAISERROR('Product not found', 16, 1);
        RETURN;
    END

    SET @TotalAmount = @Price * @Quantity;

    INSERT INTO dbo.Orders (ProductID, Quantity, TotalAmount, Status)
    VALUES (@ProductID, @Quantity, @TotalAmount, 'Pending');

    SET @OrderID = SCOPE_IDENTITY();

    -- Update stock
    UPDATE dbo.Products
    SET StockQuantity = StockQuantity - @Quantity,
        UpdatedAt = GETDATE()
    WHERE ProductID = @ProductID;
END
GO

-- Procedure to get order summary
IF EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[usp_GetOrderSummary]') AND type in (N'P'))
    DROP PROCEDURE dbo.usp_GetOrderSummary;
GO

CREATE PROCEDURE dbo.usp_GetOrderSummary
AS
BEGIN
    SET NOCOUNT ON;

    SELECT
        p.Category,
        COUNT(o.OrderID) AS TotalOrders,
        SUM(o.TotalAmount) AS TotalRevenue,
        AVG(o.TotalAmount) AS AvgOrderValue
    FROM dbo.Orders o
    INNER JOIN dbo.Products p ON o.ProductID = p.ProductID
    GROUP BY p.Category
    ORDER BY TotalRevenue DESC;
END
GO

-- ============================================
-- Create SQL Server Agent Job (requires Agent service)
-- ============================================

USE msdb;
GO

-- Check if SQL Server Agent is available
IF EXISTS (SELECT 1 FROM sys.configurations WHERE name = 'Agent XPs' AND value_in_use = 1)
BEGIN
    -- Delete existing test job if exists
    IF EXISTS (SELECT job_id FROM msdb.dbo.sysjobs WHERE name = N'TestJob')
    BEGIN
        EXEC msdb.dbo.sp_delete_job @job_name = N'TestJob', @delete_unused_schedule = 1;
    END

    -- Create the test job
    DECLARE @jobId BINARY(16);
    EXEC msdb.dbo.sp_add_job
        @job_name = N'TestJob',
        @enabled = 1,
        @description = N'Test job for integration testing',
        @category_name = N'[Uncategorized (Local)]',
        @owner_login_name = N'sa',
        @job_id = @jobId OUTPUT;

    -- Add job step 1: Truncate staging table
    EXEC msdb.dbo.sp_add_jobstep
        @job_id = @jobId,
        @step_name = N'Step 1 - Log Start',
        @step_id = 1,
        @subsystem = N'TSQL',
        @command = N'PRINT ''Job started at '' + CONVERT(VARCHAR, GETDATE(), 120);',
        @database_name = N'TestDB',
        @on_success_action = 3,  -- Go to next step
        @on_fail_action = 2;     -- Quit with failure

    -- Add job step 2: Process data
    EXEC msdb.dbo.sp_add_jobstep
        @job_id = @jobId,
        @step_name = N'Step 2 - Process Data',
        @step_id = 2,
        @subsystem = N'TSQL',
        @command = N'SELECT COUNT(*) AS ProductCount FROM dbo.Products;
SELECT COUNT(*) AS OrderCount FROM dbo.Orders;',
        @database_name = N'TestDB',
        @on_success_action = 3,
        @on_fail_action = 2;

    -- Add job step 3: Log completion
    EXEC msdb.dbo.sp_add_jobstep
        @job_id = @jobId,
        @step_name = N'Step 3 - Log Complete',
        @step_id = 3,
        @subsystem = N'TSQL',
        @command = N'PRINT ''Job completed successfully at '' + CONVERT(VARCHAR, GETDATE(), 120);',
        @database_name = N'TestDB',
        @on_success_action = 1,  -- Quit with success
        @on_fail_action = 2;

    -- Set job start step
    EXEC msdb.dbo.sp_update_job
        @job_id = @jobId,
        @start_step_id = 1;

    -- Add job schedule (daily at midnight)
    EXEC msdb.dbo.sp_add_jobschedule
        @job_id = @jobId,
        @name = N'TestJob_Daily',
        @enabled = 1,
        @freq_type = 4,           -- Daily
        @freq_interval = 1,
        @freq_subday_type = 1,    -- At the specified time
        @active_start_time = 0;   -- Midnight

    -- Add job to local server
    EXEC msdb.dbo.sp_add_jobserver
        @job_id = @jobId,
        @server_name = N'(local)';

    PRINT 'TestJob created successfully';
END
ELSE
BEGIN
    PRINT 'SQL Server Agent is not enabled. Skipping job creation.';
END
GO

USE TestDB;
GO

PRINT 'Test database initialization complete!';
GO
