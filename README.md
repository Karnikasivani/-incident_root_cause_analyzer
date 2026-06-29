# AI-Powered Incident Root Cause Analyzer

An agentic AI platform that rapidly identifies, analyzes, and summarizes production incidents using LangGraph multi-agent workflows, LangChain RAG, and Java Spring Boot microservices.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Client / Postman                         │
└────────────┬───────────────────┬───────────────────┬────────────┘
             │                   │                   │
             ▼                   ▼                   ▼
  ┌──────────────────┐ ┌──────────────────┐ ┌──────────────────┐
  │  Ingestion Svc   │ │  Orchestrator    │ │  Report Svc      │
  │  :8081           │ │  Svc  :8082      │ │  :8083           │
  │  Spring Boot     │ │  Spring Boot     │ │  Spring Boot     │
  │  POST /incidents │ │  POST /analysis  │ │  POST /reports   │
  └──────────────────┘ └────────┬─────────┘ └──────────────────┘
                                │ WebClient (HTTP)
                                ▼
              ┌─────────────────────────────────────┐
              │     Python AI Engine  :8000          │
              │     FastAPI + LangGraph              │
              │                                      │
              │  log_analyzer                        │
              │      │                               │
              │  metric_correlator                   │
              │      │                               │
              │  anomaly_detector                    │
              │      │                               │
              │  root_cause_reasoner                 │
              │      │                               │
              │  [HUMAN CHECKPOINT ── HITL]          │
              │      │                               │
              │  summary_writer                      │
              │      │                               │
              │  ChromaDB (logs+metrics+alerts+       │
              │            runbooks)                 │
              └─────────────────────────────────────┘
```

## Modules

| Module | Location | Description |
|--------|----------|-------------|
| **Data Layer** | `data/` | Synthetic logs, metrics, alerts, runbooks |
| **AI Engine** | `python-ai-layer/` | LangGraph agents, LangChain tools, RAG, FastAPI |
| **Ingestion Service** | `java-backend/incident-ingestion-service/` | Receive & store incidents `:8081` |
| **Orchestrator Service** | `java-backend/analysis-orchestrator-service/` | Trigger AI, manage HITL `:8082` |
| **Report Service** | `java-backend/incident-report-service/` | Store & serve final reports `:8083` |

## Framework Requirements Met

| Requirement | Implementation |
|-------------|----------------|
| LangGraph multi-agent graph | 5-agent graph with conditional edges and HITL interrupt |
| LangChain tools | `log_search`, `metric_query`, `alert_lookup`, `runbook_search` |
| RAG with vector store | ChromaDB + OpenAI embeddings; logs/metrics/alerts/runbooks indexed |
| Structured output parsing | Pydantic `IncidentReport` model; JSON output parser in summary_writer |
| Java Spring Boot microservices | 3 services, H2 JPA, REST APIs, Swagger/OpenAPI |
| Human-in-the-loop checkpoint | LangGraph `interrupt_before` + `/resume` endpoint |
| SSE streaming | `GET /incident/{id}/stream` — one event per agent |

---

## Quick Start

### Option A — Docker Compose (recommended)

```bash
# 1. Set your OpenAI key
cp python-ai-layer/.env.example python-ai-layer/.env
echo "OPENAI_API_KEY=sk-..." >> python-ai-layer/.env

# 2. Start all services
docker-compose up --build

# 3. Run the end-to-end demo
bash demo/demo.sh
```

### Option B — Local (without Docker)

**Python AI Engine:**
```bash
cd python-ai-layer
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # add OPENAI_API_KEY
python -m rag.ingest   # build ChromaDB vector store
python run.py          # starts FastAPI on :8000
```

**Java Services (each in separate terminal):**
```bash
cd java-backend/incident-ingestion-service
mvn spring-boot:run    # :8081

cd java-backend/analysis-orchestrator-service
mvn spring-boot:run    # :8082

cd java-backend/incident-report-service
mvn spring-boot:run    # :8083
```

---

## API Reference

### Incident Ingestion Service `:8081`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/incidents` | Ingest new incident with raw logs/metrics/alerts |
| `GET`  | `/api/v1/incidents/{id}` | Get incident by ID |
| `GET`  | `/api/v1/incidents` | List all incidents |

**Swagger:** http://localhost:8081/swagger-ui.html

### Analysis Orchestrator Service `:8082`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/analysis/start` | Start LangGraph RCA pipeline |
| `GET`  | `/api/v1/analysis/jobs/{id}` | Poll job status + partial results |
| `GET`  | `/api/v1/analysis/incidents/{id}/job` | Get job by incident ID |
| `POST` | `/api/v1/analysis/jobs/{id}/review` | Analyst approve/reject root cause (HITL) |

**Swagger:** http://localhost:8082/swagger-ui.html

### Incident Report Service `:8083`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/v1/reports` | Create finalized incident report |
| `GET`  | `/api/v1/reports/{id}` | Get report |
| `GET`  | `/api/v1/reports/incident/{id}` | Get report by incident ID |
| `GET`  | `/api/v1/reports?severity=CRITICAL` | Filter by severity |
| `GET`  | `/api/v1/reports/{id}/actions` | Get recommended actions |

**Swagger:** http://localhost:8083/swagger-ui.html

### Python AI Engine `:8000`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/analyze` | Start analysis (called by orchestrator) |
| `GET`  | `/incident/{id}` | Get analysis state |
| `POST` | `/incident/{id}/resume` | Resume after HITL checkpoint |
| `GET`  | `/incident/{id}/stream` | SSE stream — real-time agent updates |
| `GET`  | `/health` | Health check |

**Swagger:** http://localhost:8000/docs

---

## LangGraph Agent Flow

```
START
  │
  ▼
log_analyzer          Uses: log_search tool
  │                   Output: error timeline, affected services, error codes
  ▼
metric_correlator     Uses: metric_query tool
  │                   Output: metric anomalies correlated to log timeline
  ▼
anomaly_detector      Uses: alert_lookup tool
  │                   Output: blast radius, cascading failure chain
  ▼
root_cause_reasoner   Uses: all prior agent outputs (no tools — pure reasoning)
  │                   Output: ROOT CAUSE + CAUSAL CHAIN + EVIDENCE + CONFIDENCE
  ▼
[HUMAN CHECKPOINT]    Analyst reviews root_cause via GET /incident/{id}
  │                   Resumes via POST /incident/{id}/resume
  │
  ├─ approved=false + feedback ──▶ root_cause_reasoner (re-runs with feedback)
  │
  └─ approved=true ──▶ summary_writer
                          Uses: runbook_search (RAG)
                          Output: structured JSON IncidentReport
                          │
                          ▼
                         END
```

## Demo

```bash
bash demo/demo.sh
```

Or import `demo/postman_collection.json` into Postman and run in order.

### Scenario: Payment Service Outage

The synthetic dataset models a real cascade failure:

1. PostgreSQL `transactions` table reaches 85% bloat ratio
2. Autovacuum triggers → aggressive locks on table
3. Query latency spikes: **120ms → 28,000ms**
4. DB connection pool exhausted: **100/100 active connections**
5. `payment-service` error rate hits **92%**
6. `api-gateway` circuit breaker opens after 10 failures
7. `order-service` checkout success rate drops to **5%**

The agents reason through this cascade and identify the **actual root cause** (table bloat / autovacuum) rather than the surface symptom (connection exhaustion).

---

## Bonus Features Implemented

- **Human-in-the-loop checkpoint** — analyst can approve or reject with feedback before summary is generated
- **SSE streaming** — `GET /incident/{id}/stream` pushes one Server-Sent Event per agent
- **Multi-agent collaboration** — 5 agents with defined handoffs via LangGraph state
- **RAG-grounded remediation** — `runbook_search` retrieves relevant runbook sections
- **Structured output** — `summary_writer` produces validated JSON `IncidentReport`
