CREATE VIEW gold.Dim_Order AS
SELECT DISTINCT OrderNumber FROM gold.Fact_Sales;

GO