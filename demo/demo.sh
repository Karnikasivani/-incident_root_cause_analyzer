#!/usr/bin/env bash
# =============================================================================
# End-to-End Demo: AI-Powered Incident Root Cause Analyzer
# Walks through the full incident lifecycle across all 3 Java services
# and the Python AI (LangGraph) engine.
#
# Prerequisites:
#   - All services running (docker-compose up OR local)
#   - jq installed (brew install jq / apt install jq)
#
# Usage:  bash demo/demo.sh
# =============================================================================

set -e

INGESTION_URL="http://localhost:8081/api/v1"
ORCHESTRATOR_URL="http://localhost:8082/api/v1"
REPORT_URL="http://localhost:8083/api/v1"
AI_ENGINE_URL="http://localhost:8000"

GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
NC='\033[0m'

header() { echo -e "\n${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"; echo -e "${BLUE}  $1${NC}"; echo -e "${BLUE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"; }
step()   { echo -e "\n${GREEN}▶ $1${NC}"; }
info()   { echo -e "${YELLOW}  $1${NC}"; }

# ─────────────────────────────────────────────────────────────────────────────
header "STEP 1 — Health Checks"
# ─────────────────────────────────────────────────────────────────────────────
step "Checking AI Engine health"
curl -sf "$AI_ENGINE_URL/health" | jq .

step "Checking Ingestion Service health"
curl -sf "$INGESTION_URL/../actuator/health" | jq .

step "Checking Orchestrator Service health"
curl -sf "$ORCHESTRATOR_URL/../actuator/health" | jq .

step "Checking Report Service health"
curl -sf "$REPORT_URL/../actuator/health" | jq .

# ─────────────────────────────────────────────────────────────────────────────
header "STEP 2 — Ingest Incident (Ingestion Service :8081)"
# ─────────────────────────────────────────────────────────────────────────────
step "POST /api/v1/incidents — submitting a production incident"

INGEST_RESPONSE=$(curl -sf -X POST "$INGESTION_URL/incidents" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Payment Service Outage - DB Connection Exhaustion",
    "description": "Payment service started returning 500 errors at 10:00 UTC. Multiple DB connection timeout errors observed. Order checkout failure rate hit 95%. Circuit breaker opened on api-gateway for payment-service.",
    "rawLogs": "[{\"service\":\"payment-service\",\"level\":\"ERROR\",\"message\":\"DB connection timeout\"}]",
    "rawMetrics": "[{\"service\":\"postgres-db\",\"metric\":\"db_active_connections\",\"value\":100}]",
    "rawAlerts": "[{\"alert_id\":\"ALT-001\",\"severity\":\"CRITICAL\",\"title\":\"DB Connection Pool Exhausted\"}]"
  }')

echo "$INGEST_RESPONSE" | jq .
INCIDENT_ID=$(echo "$INGEST_RESPONSE" | jq -r '.incidentId')
info "Incident ID: $INCIDENT_ID"

# ─────────────────────────────────────────────────────────────────────────────
header "STEP 3 — Trigger AI Analysis (Orchestrator Service :8082)"
# ─────────────────────────────────────────────────────────────────────────────
step "POST /api/v1/analysis/start — running LangGraph multi-agent RCA"
info "This runs: log_analyzer → metric_correlator → anomaly_detector → root_cause_reasoner"
info "Graph pauses at human_checkpoint (HITL). Grab a coffee, this takes ~30-60s..."

ANALYSIS_RESPONSE=$(curl -sf -X POST "$ORCHESTRATOR_URL/analysis/start" \
  -H "Content-Type: application/json" \
  -d "{
    \"incidentId\": \"$INCIDENT_ID\",
    \"description\": \"Payment service started returning 500 errors at 10:00 UTC. Multiple DB connection timeout errors. Circuit breaker opened.\",
    \"useHitl\": true
  }")

echo "$ANALYSIS_RESPONSE" | jq .
JOB_ID=$(echo "$ANALYSIS_RESPONSE" | jq -r '.jobId')
JOB_STATUS=$(echo "$ANALYSIS_RESPONSE" | jq -r '.status')
info "Job ID: $JOB_ID"
info "Status: $JOB_STATUS"

# ─────────────────────────────────────────────────────────────────────────────
header "STEP 4 — Review AI Root Cause (Human-in-the-Loop Checkpoint)"
# ─────────────────────────────────────────────────────────────────────────────
step "GET /api/v1/analysis/jobs/$JOB_ID — reading root cause for review"

JOB_DETAILS=$(curl -sf "$ORCHESTRATOR_URL/analysis/jobs/$JOB_ID")
echo "$JOB_DETAILS" | jq '{status, rootCause}'

ROOT_CAUSE=$(echo "$JOB_DETAILS" | jq -r '.rootCause // "pending"')
info "Root Cause identified: $ROOT_CAUSE"

step "POST /api/v1/analysis/jobs/$JOB_ID/review — analyst APPROVES root cause"
info "Analyst decision: approved=true (no feedback needed)"

REVIEW_RESPONSE=$(curl -sf -X POST "$ORCHESTRATOR_URL/analysis/jobs/$JOB_ID/review" \
  -H "Content-Type: application/json" \
  -d '{"approved": true, "feedback": ""}')

echo "$REVIEW_RESPONSE" | jq .
FINAL_STATUS=$(echo "$REVIEW_RESPONSE" | jq -r '.status')
info "Final Status: $FINAL_STATUS"

# ─────────────────────────────────────────────────────────────────────────────
header "STEP 5 — Read Full Analysis Results"
# ─────────────────────────────────────────────────────────────────────────────
step "GET /api/v1/analysis/jobs/$JOB_ID — reading complete analysis"

FULL_RESULT=$(curl -sf "$ORCHESTRATOR_URL/analysis/jobs/$JOB_ID")
echo "$FULL_RESULT" | jq '{
  status,
  rootCause,
  incidentSummary,
  recommendedActions,
  logAnalysis: (.logAnalysis | .[:200] + "..."),
  metricAnalysis: (.metricAnalysis | .[:200] + "...")
}'

# ─────────────────────────────────────────────────────────────────────────────
header "STEP 6 — Save Finalized Report (Report Service :8083)"
# ─────────────────────────────────────────────────────────────────────────────
step "POST /api/v1/reports — persisting finalized incident report"

SUMMARY=$(echo "$FULL_RESULT" | jq -r '.incidentSummary // "AI-generated summary not available"')
ROOT_CAUSE=$(echo "$FULL_RESULT" | jq -r '.rootCause // "See log analysis"')
ACTIONS=$(echo "$FULL_RESULT" | jq -c '.recommendedActions // []')

REPORT_RESPONSE=$(curl -sf -X POST "$REPORT_URL/reports" \
  -H "Content-Type: application/json" \
  -d "{
    \"incidentId\": \"$INCIDENT_ID\",
    \"title\": \"Payment Service Outage - DB Connection Exhaustion\",
    \"severity\": \"CRITICAL\",
    \"rootCause\": $(echo "$ROOT_CAUSE" | jq -Rs .),
    \"summary\": $(echo "$SUMMARY" | jq -Rs .),
    \"recommendedActions\": $ACTIONS,
    \"affectedServices\": [\"payment-service\", \"postgres-db\", \"api-gateway\", \"order-service\"],
    \"causalChain\": [
      \"PostgreSQL table bloat triggered autovacuum\",
      \"Autovacuum caused lock contention on transactions table\",
      \"Query latency spiked from 120ms to 28000ms\",
      \"Connection pool exhausted (100/100 connections)\",
      \"Payment service DB timeouts -> 92% error rate\",
      \"API gateway circuit breaker opened\",
      \"Order checkout failures cascaded\"
    ],
    \"analystApprovedBy\": \"analyst@company.com\"
  }")

echo "$REPORT_RESPONSE" | jq .
REPORT_ID=$(echo "$REPORT_RESPONSE" | jq -r '.id')
info "Report ID: $REPORT_ID"

# ─────────────────────────────────────────────────────────────────────────────
header "STEP 7 — Retrieve Final Report"
# ─────────────────────────────────────────────────────────────────────────────
step "GET /api/v1/reports/$REPORT_ID"
curl -sf "$REPORT_URL/reports/$REPORT_ID" | jq '{id, incidentId, title, severity, rootCause, summary}'

step "GET /api/v1/reports/$REPORT_ID/actions — recommended actions"
curl -sf "$REPORT_URL/reports/$REPORT_ID/actions" | jq .

# ─────────────────────────────────────────────────────────────────────────────
header "STEP 8 — Bonus: SSE Streaming Demo"
# ─────────────────────────────────────────────────────────────────────────────
step "GET $AI_ENGINE_URL/incident/stream-demo/stream — agent-by-agent SSE stream"
info "Streaming a fresh analysis (HITL disabled). Press Ctrl+C after ~60s."
info "Each 'data:' line = one agent completing."
echo ""

curl -N --no-buffer \
  "$AI_ENGINE_URL/incident/stream-demo/stream?description=Database+connection+pool+exhausted+causing+payment+failures" \
  2>/dev/null | head -20 || true

# ─────────────────────────────────────────────────────────────────────────────
header "Demo Complete!"
# ─────────────────────────────────────────────────────────────────────────────
echo ""
echo "  Swagger UIs:"
echo "    Ingestion:    http://localhost:8081/swagger-ui.html"
echo "    Orchestrator: http://localhost:8082/swagger-ui.html"
echo "    Reports:      http://localhost:8083/swagger-ui.html"
echo "    AI Engine:    http://localhost:8000/docs"
echo ""
echo "  Services ran:"
echo "    1. Ingested incident → ID: $INCIDENT_ID"
echo "    2. LangGraph RCA → Job ID: $JOB_ID"
echo "    3. Human approved root cause"
echo "    4. Saved report → ID: $REPORT_ID"
echo ""
