 -- Find reviews semantically similar to a question
 DECLARE @searchText NVARCHAR(1000) = 'Which tires last the longest and resist punctures?';
 DECLARE @searchVector VECTOR(1536);

 -- Generate an embedding for the search text
 SELECT @searchVector = AI_GENERATE_EMBEDDINGS(@searchText USE MODEL my_embedding_model);

 -- Find the 5 closest reviews by cosine distance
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

  -- Keyword search for comparison
 SELECT TOP 5
     p.Name AS ProductName,
     r.ReviewTitle,
     r.ReviewText,
     r.Rating
 FROM dbo.ProductReview r
 INNER JOIN SalesLT.Product p ON r.ProductID = p.ProductID
 WHERE r.ReviewText LIKE '%puncture%';
 GO