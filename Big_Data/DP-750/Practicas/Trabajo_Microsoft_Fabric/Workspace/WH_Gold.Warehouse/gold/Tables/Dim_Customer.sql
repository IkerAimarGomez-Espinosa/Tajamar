CREATE TABLE [gold].[Dim_Customer] (
    [Customer_SK]    BIGINT        NOT NULL,
    [CustomerCode]   VARCHAR (10)  NOT NULL,
    [FullName]       VARCHAR (100) NOT NULL,
    [City]           VARCHAR (50)  NOT NULL,
    [Country]        VARCHAR (50)  NOT NULL,
    [Segment]        VARCHAR (30)  NOT NULL,
    [Email]          VARCHAR (100) NOT NULL,
    [RecStartDate]   DATE          NOT NULL,
    [RecEndDate]     DATE          NOT NULL,
    [RecIsCurrent]   BIT           NOT NULL,
    [RecUpdatedDate] DATETIME2 (6) NOT NULL
);


GO

ALTER TABLE [gold].[Dim_Customer]
    ADD CONSTRAINT [PK_DimCustomer] PRIMARY KEY NONCLUSTERED ([Customer_SK] ASC) NOT ENFORCED;


GO