SELECT CASE WHEN gold IS NULL OR gold='' THEN 'unsupported' ELSE 'answerable' END AS cohort,
       count(*) AS questions, count(*) FILTER (WHERE declined) AS refusals,
       count(*) FILTER (WHERE NOT declined AND (gold IS NULL OR gold <> candidate)) AS wrong_citations
FROM decisions GROUP BY 1 ORDER BY 1;
