CREATE TABLE [gold].[Dim_Product] (
    [Product_SK]     BIGINT          NOT NULL,
    [ProductCode]    VARCHAR (10)    NOT NULL,
    [ProductName]    VARCHAR (100)   NOT NULL,
    [Subcategory]    VARCHAR (50)    NOT NULL,
    [Category]       VARCHAR (50)    NOT NULL,
    [Brand]          VARCHAR (50)    NOT NULL,
    [ListPrice]      DECIMAL (10, 2) NULL,
    [RecUpdatedDate] DATETIME2 (6)   NOT NULL
);


GO

ALTER TABLE [gold].[Dim_Product]
    ADD CONSTRAINT [PK_DimProduct] PRIMARY KEY NONCLUSTERED ([Product_SK] ASC) NOT ENFORCED;


GO