CREATE TABLE [gold].[Dim_Date] (
    [DateKey]     INT          NOT NULL,
    [FullDate]    DATE         NOT NULL,
    [Year]        SMALLINT     NOT NULL,
    [Quarter]     SMALLINT     NOT NULL,
    [QuarterName] VARCHAR (2)  NOT NULL,
    [Month]       SMALLINT     NOT NULL,
    [MonthName]   VARCHAR (20) NOT NULL,
    [YearMonth]   VARCHAR (7)  NOT NULL,
    [Day]         SMALLINT     NOT NULL,
    [DayOfWeek]   SMALLINT     NOT NULL,
    [DayName]     VARCHAR (20) NOT NULL,
    [IsWeekend]   BIT          NOT NULL
);


GO

ALTER TABLE [gold].[Dim_Date]
    ADD CONSTRAINT [PK_DimDate] PRIMARY KEY NONCLUSTERED ([DateKey] ASC) NOT ENFORCED;


GO