# Database Incident Runbook

## DB Connection Pool Exhaustion

### Symptoms
- `MAX_CONN_REACHED` error code in postgres logs
- Active connections metric at 100% of max_connections
- Downstream services reporting connection timeouts

### Immediate Actions
1. Check `pg_stat_activity` for long-running / idle-in-transaction sessions
2. Kill idle connections: `SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE state = 'idle in transaction' AND query_start < now() - interval '5 minutes';`
3. Increase `max_connections` temporarily (requires restart) or tune `pgbouncer` pool size
4. Scale read replicas if read traffic is high

### Root Cause Patterns
- Missing index causing full table scans → high CPU + lock contention
- Table bloat causing autovacuum lock storms
- Connection leak in application code (missing connection.close())
- Sudden traffic spike without connection pooler

## Slow Query / Table Bloat

### Symptoms
- Query latency > 5000ms
- Table bloat ratio > 70%
- Autovacuum running continuously

### Immediate Actions
1. Run `VACUUM ANALYZE <table>` manually
2. Identify blocking queries: `SELECT * FROM pg_blocking_pids(<pid>);`
3. Add missing index if full table scan detected in EXPLAIN plan
4. Consider `pg_repack` for online table reorganization

## Circuit Breaker Open

### Symptoms
- `CIRCUIT_OPEN` error code in gateway logs
- Downstream service health check failing

### Immediate Actions
1. Check downstream service health endpoint
2. Review error logs for root cause
3. After fixing root cause, reset circuit breaker manually or wait for half-open timeout
