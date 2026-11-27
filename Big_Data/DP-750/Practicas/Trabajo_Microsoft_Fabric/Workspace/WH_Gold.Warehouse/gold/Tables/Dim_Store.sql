CREATE TABLE [gold].[Dim_Store] (
    [Store_SK]       BIGINT        NOT NULL,
    [StoreCode]      VARCHAR (10)  NOT NULL,
    [StoreName]      VARCHAR (100) NOT NULL,
    [City]           VARCHAR (50)  NOT NULL,
    [Region]         VARCHAR (50)  NOT NULL,
    [Channel]        VARCHAR (20)  NOT NULL,
    [RecUpdatedDate] DATETIME2 (6) NOT NULL
);


GO

ALTER TABLE [gold].[Dim_Store]
    ADD CONSTRAINT [PK_DimStore] PRIMARY KEY NONCLUSTERED ([Store_SK] ASC) NOT ENFORCED;


GO