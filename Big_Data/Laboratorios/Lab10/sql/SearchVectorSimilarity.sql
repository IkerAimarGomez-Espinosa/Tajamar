 -- Exact vector search using VECTOR_DISTANCE
 DECLARE @searchText NVARCHAR(1000) = 'comfortable seat for long distance touring';
 DECLARE @searchVector VECTOR(1536);

 SELECT @searchVector = AI_GENERATE_EMBEDDINGS(@searchText USE MODEL my_embedding_model);

 SELECT TOP 5
     p.Name AS ProductName,
     r.ReviewTitle,
     r.ReviewText,
     r.Rating,
     VECTOR_DISTANCE('cosine', @searchVector, r.ReviewVector) AS Distance
 FROM dbo.ProductReview r
 INNER JOIN SalesLT.Product p ON r.ProductID = p.ProductID
 ORDER BY Distance;
 GO

  -- Approximate vector search using VECTOR_SEARCH with DiskANN index
 DECLARE @searchText NVARCHAR(1000) = 'something to keep me visible when riding at night';
 DECLARE @searchVector VECTOR(1536);

 SELECT @searchVector = AI_GENERATE_EMBEDDINGS(@searchText USE MODEL my_embedding_model);

 SELECT
     p.Name AS ProductName,
     r.ReviewTitle,
     r.ReviewText,
     r.Rating,
     pc.Name AS Category,
     vs.distance AS Distance
 FROM VECTOR_SEARCH(
     TABLE = dbo.ProductReview AS r,
     COLUMN = ReviewVector,
     SIMILAR_TO = @searchVector,
     METRIC = 'cosine'
 ) AS vs
 INNER JOIN SalesLT.Product p 
     ON r.ProductID = p.ProductID
 INNER JOIN SalesLT.ProductCategory pc 
     ON p.ProductCategoryID = pc.ProductCategoryID
 ORDER BY vs.distance;
 GO

  -- Inspect vector metadata
 SELECT TOP 1
     VECTORPROPERTY(ReviewVector, 'Dimensions') AS VectorDimensions,
     VECTORPROPERTY(ReviewVector, 'BaseType') AS VectorBaseType
 FROM dbo.ProductReview
 WHERE ReviewVector IS NOT NULL;
 GO