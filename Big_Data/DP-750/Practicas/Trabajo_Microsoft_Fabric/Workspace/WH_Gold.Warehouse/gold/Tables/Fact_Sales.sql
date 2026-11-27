CREATE TABLE [gold].[Fact_Sales] (
    [OrderDateKey]   INT             NOT NULL,
    [ShipDateKey]    INT             NOT NULL,
    [Product_SK]     BIGINT          NOT NULL,
    [Customer_SK]    BIGINT          NOT NULL,
    [Store_SK]       BIGINT          NOT NULL,
    [OrderNumber]    VARCHAR (20)    NOT NULL,
    [OrderLine]      VARCHAR (10)    NOT NULL,
    [Quantity]       INT             NOT NULL,
    [UnitPrice]      DECIMAL (10, 2) NOT NULL,
    [GrossAmount]    DECIMAL (12, 2) NOT NULL,
    [DiscountAmount] DECIMAL (10, 2) NOT NULL,
    [NetAmount]      DECIMAL (12, 2) NOT NULL,
    [RecLoadedDate]  DATETIME2 (6)   NOT NULL
);


GO

ALTER TABLE [gold].[Fact_Sales]
    ADD CONSTRAINT [FK_Fact_Customer] FOREIGN KEY ([Customer_SK]) REFERENCES [gold].[Dim_Customer] ([Customer_SK]) NOT ENFORCED;


GO

ALTER TABLE [gold].[Fact_Sales]
    ADD CONSTRAINT [FK_Fact_OrderDate] FOREIGN KEY ([OrderDateKey]) REFERENCES [gold].[Dim_Date] ([DateKey]) NOT ENFORCED;


GO

ALTER TABLE [gold].[Fact_Sales]
    ADD CONSTRAINT [FK_Fact_Product] FOREIGN KEY ([Product_SK]) REFERENCES [gold].[Dim_Product] ([Product_SK]) NOT ENFORCED;


GO

ALTER TABLE [gold].[Fact_Sales]
    ADD CONSTRAINT [FK_Fact_Store] FOREIGN KEY ([Store_SK]) REFERENCES [gold].[Dim_Store] ([Store_SK]) NOT ENFORCED;


GO