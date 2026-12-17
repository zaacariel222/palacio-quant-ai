COPY (SELECT day, coalesce(sum(cost_usd), 0), count(*) FROM ai_calls WHERE day >= '2026-12-01' GROUP BY day ORDER BY day) TO STDOUT WITH (FORMAT csv);
