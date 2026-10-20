 DECLARE @searchText NVARCHAR(1000) = 'durable tires that resist punctures on rough terrain';
 DECLARE @searchVector VECTOR(1536);
 DECLARE @topN INT = 50;
 DECLARE @rrfK INT = 60;

 -- Generate embedding for the search phrase
 SELECT @searchVector = AI_GENERATE_EMBEDDINGS(@searchText USE MODEL my_embedding_model);

 -- Run hybrid search with RRF
 WITH keyword_search AS (
     SELECT TOP(@topN)
         r.ReviewID,
         RANK() OVER (ORDER BY ft.[RANK] DESC) AS keyword_rank
     FROM dbo.ProductReview r
     INNER JOIN FREETEXTTABLE(dbo.ProductReview, (ReviewTitle, ReviewText), @searchText) AS ft
         ON r.ReviewID = ft.[KEY]
 ),
 vector_search AS (
     SELECT TOP(@topN)
         ReviewID,
         RANK() OVER (ORDER BY distance) AS vector_rank
     FROM (
         SELECT 
             r.ReviewID,
             vs.distance
         FROM VECTOR_SEARCH(
             TABLE = dbo.ProductReview AS r,
             COLUMN = ReviewVector,
             SIMILAR_TO = @searchVector,
             METRIC = 'cosine'
         ) AS vs
     ) AS similar_reviews
 ),
 combined AS (
     SELECT
         COALESCE(ks.ReviewID, vs.ReviewID) AS ReviewID,
         ks.keyword_rank,
         vs.vector_rank,
         COALESCE(1.0 / (@rrfK + ks.keyword_rank), 0.0) +
         COALESCE(1.0 / (@rrfK + vs.vector_rank), 0.0) AS rrf_score
     FROM keyword_search ks
     FULL OUTER JOIN vector_search vs ON ks.ReviewID = vs.ReviewID
 )
 SELECT TOP 10
     p.Name AS ProductName,
     r.ReviewTitle,
     r.ReviewText,
     r.Rating,
     c.keyword_rank,
     c.vector_rank,
     c.rrf_score
 FROM combined c
 INNER JOIN dbo.ProductReview r ON c.ReviewID = r.ReviewID
 INNER JOIN SalesLT.Product p ON r.ProductID = p.ProductID
 ORDER BY c.rrf_score DESC;
 GO