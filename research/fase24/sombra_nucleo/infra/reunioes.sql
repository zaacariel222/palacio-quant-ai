COPY (SELECT payload FROM audit WHERE event = 'meeting' AND created_at >= '2026-12-18' ORDER BY id) TO STDOUT WITH (FORMAT csv, HEADER);
