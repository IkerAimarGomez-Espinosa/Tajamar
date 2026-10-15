 -- Verify embedding counts
 SELECT 
     COUNT(*) AS TotalReviews,
     COUNT(ReviewVector) AS ReviewsWithEmbeddings,
     COUNT(*) - COUNT(ReviewVector) AS ReviewsMissingEmbeddings
 FROM dbo.ProductReview;
 GO

  -- Check vector metadata
 SELECT TOP 1
     r.ReviewID,
     r.ReviewTitle,
     VECTORPROPERTY(r.ReviewVector, 'Dimensions') AS VectorDimensions,
     VECTORPROPERTY(r.ReviewVector, 'BaseType') AS VectorBaseType,
     DATALENGTH(r.ReviewVector) AS VectorSizeBytes
 FROM dbo.ProductReview r
 WHERE r.ReviewVector IS NOT NULL;
 GO

  -- View a sample embedding
 SELECT TOP 1
     r.ReviewID,
     r.ReviewTitle,
     LEFT(CAST(r.ReviewVector AS NVARCHAR(MAX)), 200) AS EmbeddingPreview
 FROM dbo.ProductReview r
 WHERE r.ReviewVector IS NOT NULL;
 GO