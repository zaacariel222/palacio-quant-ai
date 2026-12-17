COPY (SELECT id, event, created_at, prev, hash, payload FROM audit WHERE created_at >= '2026-12-16' ORDER BY id) TO STDOUT WITH (FORMAT csv);
