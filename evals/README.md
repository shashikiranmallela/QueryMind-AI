# Text-to-SQL evaluation plan

Create a manually reviewed benchmark of at least 50 questions. Include simple aggregations,
filters, joins, date grouping, nested queries, ambiguous requests and questions that should
be refused. Record expected SQL or canonical results.

Track execution accuracy, SQL validity, schema grounding, unsafe-query rejection,
repair success, latency and token/cost per query. Do not put an accuracy claim on a resume
until the benchmark has been run and its results documented.
