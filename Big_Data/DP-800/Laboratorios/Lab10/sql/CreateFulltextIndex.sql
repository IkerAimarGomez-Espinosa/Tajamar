 -- Create a full-text catalog
 CREATE FULLTEXT CATALOG ProductReviewCatalog AS DEFAULT;
 GO

 -- Create a full-text index on ReviewTitle and ReviewText
 CREATE FULLTEXT INDEX ON dbo.ProductReview
 (
     ReviewTitle LANGUAGE 1033,
     ReviewText LANGUAGE 1033
 )
 KEY INDEX PK_ProductReview
 ON ProductReviewCatalog
 WITH (CHANGE_TRACKING AUTO);
 GO

  -- Check full-text index status
 SELECT 
     OBJECTPROPERTY(OBJECT_ID('dbo.ProductReview'), 'TableFullTextPopulateStatus') AS PopulateStatus,
     OBJECTPROPERTY(OBJECT_ID('dbo.ProductReview'), 'TableHasActiveFulltextIndex') AS HasActiveIndex;
 GO